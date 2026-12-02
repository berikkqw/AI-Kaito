"""Local assistant data. Each operation owns its SQLite connection (worker safe)."""
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
import json
import sqlite3
from uuid import uuid4

from .config import data_dir


def now() -> datetime:
    return datetime.now(timezone.utc)


def timestamp(value: str) -> str:
    # A naive user deadline means local time, never silently UTC.
    return datetime.fromisoformat(value).astimezone(timezone.utc).isoformat()


@contextmanager
def connect():
    db = sqlite3.connect(data_dir() / "assistant.sqlite3", timeout=10)
    db.row_factory = sqlite3.Row
    try:
        db.executescript("""
            CREATE TABLE IF NOT EXISTS tasks (
                id TEXT PRIMARY KEY, title TEXT NOT NULL, description TEXT NOT NULL,
                priority TEXT NOT NULL, deadline TEXT, duration INTEGER NOT NULL,
                status TEXT NOT NULL, category TEXT NOT NULL, created_at TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS task_events (task_id TEXT NOT NULL, title TEXT NOT NULL, status TEXT NOT NULL, happened_at TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS memory (
                id TEXT PRIMARY KEY, title TEXT NOT NULL UNIQUE, text TEXT NOT NULL,
                created_at TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS reminders (
                id TEXT PRIMARY KEY, task_id TEXT, text TEXT NOT NULL,
                due_at TEXT NOT NULL, delivered_at TEXT);
            CREATE INDEX IF NOT EXISTS reminder_due ON reminders(delivered_at, due_at);
            CREATE TABLE IF NOT EXISTS conversations (
                id INTEGER PRIMARY KEY AUTOINCREMENT, message TEXT NOT NULL,
                answer TEXT NOT NULL, created_at TEXT NOT NULL);
        """)
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def task_values(title, description, priority, deadline, duration, status, category):
    if not title.strip() or len(title) > 200 or priority not in {"low", "normal", "high"} or status not in {"todo", "doing", "done"}:
        raise ValueError("invalid_task")
    minutes = int(duration)
    if not 0 <= minutes <= 10080:
        raise ValueError("invalid_duration")
    return title.strip(), description[:10000], priority, timestamp(deadline) if deadline else None, minutes, status, category[:200]


def create_task(title: str, description: str = "", priority: str = "normal", deadline: str = "", duration: str = "30", category: str = "") -> dict:
    values = task_values(title, description, priority, deadline, duration, "todo", category)
    identifier = str(uuid4())
    with connect() as db:
        db.execute("INSERT INTO tasks VALUES (?,?,?,?,?,?,?,?,?)", (identifier, *values, now().isoformat()))
        schedule_deadline(db, identifier, values[0], values[3], "todo")
        return dict(db.execute("SELECT * FROM tasks WHERE id=?", (identifier,)).fetchone())


def schedule_deadline(db, identifier, title, deadline, status):
    db.execute("DELETE FROM reminders WHERE task_id=? AND delivered_at IS NULL", (identifier,))
    if deadline and status != "done":
        # Once, one hour before the deadline; overdue reminders appear at next launch.
        due = (datetime.fromisoformat(deadline) - timedelta(hours=1)).isoformat()
        db.execute("INSERT INTO reminders VALUES (?,?,?,?,NULL)", (str(uuid4()), identifier, title, due))


def update_task(id: str, **changes) -> dict:
    with connect() as db:
        row = db.execute("SELECT * FROM tasks WHERE id=?", (id,)).fetchone()
        if row is None:
            raise ValueError("task_not_found")
        item = dict(row)
        allowed = {"title", "description", "priority", "deadline", "duration", "status", "category"}
        if set(changes) - allowed:
            raise ValueError("invalid_task")
        item.update(changes)
        values = task_values(*(item[key] for key in ("title", "description", "priority", "deadline", "duration", "status", "category")))
        db.execute("UPDATE tasks SET title=?,description=?,priority=?,deadline=?,duration=?,status=?,category=? WHERE id=?", (*values, id))
        if item["status"] != row["status"]:
            db.execute("INSERT INTO task_events VALUES (?,?,?,?)", (id, values[0], item["status"], now().isoformat()))
        if any(item[key] != row[key] for key in ("title", "deadline", "status")):
            schedule_deadline(db, id, values[0], values[3], values[5])
        return dict(db.execute("SELECT * FROM tasks WHERE id=?", (id,)).fetchone())


def list_tasks(status: str = "all") -> list[dict]:
    if status not in {"all", "todo", "doing", "done"}:
        raise ValueError("invalid_status")
    with connect() as db:
        return [dict(row) for row in db.execute("""SELECT * FROM tasks WHERE (?='all' OR status=?)
            ORDER BY status='done', CASE priority WHEN 'high' THEN 0 WHEN 'normal' THEN 1 ELSE 2 END,
            deadline IS NULL, deadline, created_at""", (status, status))]


def delete_task(id: str) -> dict:
    with connect() as db:
        db.execute("DELETE FROM reminders WHERE task_id=?", (id,))
        db.execute("DELETE FROM task_events WHERE task_id=?", (id,))
        count = db.execute("DELETE FROM tasks WHERE id=?", (id,)).rowcount
        return {"deleted": bool(count)}


def remember_fact(title: str, text: str) -> dict:
    if not title.strip() or not text.strip():
        raise ValueError("invalid_memory")
    with connect() as db:
        db.execute("""INSERT INTO memory VALUES (?,?,?,?) ON CONFLICT(title)
            DO UPDATE SET text=excluded.text,created_at=excluded.created_at""",
            (str(uuid4()), title.strip()[:200], text[:10000], now().isoformat()))
        return {"saved": True, "title": title}


def list_memory() -> list[dict]:
    with connect() as db:
        return [dict(row) for row in db.execute("SELECT * FROM memory ORDER BY created_at DESC")]


def update_memory(id: str, title: str, text: str) -> dict:
    """Edit the selected fact in place; a duplicate label must not erase another fact."""
    title, text = title.strip(), text.strip()
    if not title or not text or len(title) > 200 or len(text) > 10000:
        raise ValueError("invalid_memory")
    with connect() as db:
        if not db.execute("SELECT 1 FROM memory WHERE id=?", (id,)).fetchone():
            raise ValueError("memory_not_found")
        try:
            db.execute("UPDATE memory SET title=?,text=?,created_at=? WHERE id=?",
                       (title, text, now().isoformat(), id))
        except sqlite3.IntegrityError as error:
            raise ValueError("memory_title_exists") from error
    return {"saved": True, "id": id, "title": title}


def forget_fact(id: str) -> dict:
    with connect() as db:
        return {"deleted": bool(db.execute("DELETE FROM memory WHERE id=?", (id,)).rowcount)}


def create_reminder(text: str, due_at: str) -> dict:
    if not text.strip() or len(text) > 2000:
        raise ValueError("invalid_reminder")
    text = text.strip()
    due = timestamp(due_at)
    identifier = str(uuid4())
    with connect() as db:
        db.execute("INSERT INTO reminders VALUES (?,NULL,?,?,NULL)", (identifier, text[:2000], due))
    return {"id": identifier, "text": text, "due_at": due}


def list_reminders() -> list[dict]:
    with connect() as db:
        return [dict(row) for row in db.execute("SELECT * FROM reminders ORDER BY due_at DESC LIMIT 200")]


def due_reminders() -> list[dict]:
    with connect() as db:
        return [dict(row) for row in db.execute("SELECT * FROM reminders WHERE delivered_at IS NULL AND due_at<=? ORDER BY due_at LIMIT 10", (now().isoformat(),))]


def mark_delivered(ids: list[str]) -> None:
    with connect() as db:
        db.executemany("UPDATE reminders SET delivered_at=? WHERE id=?", [(now().isoformat(), id) for id in ids])


def delete_reminder(id: str) -> dict:
    with connect() as db:
        return {"deleted": bool(db.execute("DELETE FROM reminders WHERE id=?", (id,)).rowcount)}


def save_exchange(message: str, answer: str) -> None:
    with connect() as db:
        db.execute("INSERT INTO conversations(message,answer,created_at) VALUES (?,?,?)", (message[:20000], answer[:20000], now().isoformat()))
        db.execute("DELETE FROM conversations WHERE id NOT IN (SELECT id FROM conversations ORDER BY id DESC LIMIT 100)")


def history() -> list[dict]:
    with connect() as db:
        return [dict(row) for row in db.execute("SELECT * FROM conversations ORDER BY id")]


def clear_history() -> None:
    with connect() as db:
        db.execute("DELETE FROM conversations")


def context(include_history: bool = False) -> str:
    payload = {"saved_facts": list_memory(), "tasks": list_tasks()[:50]}
    if include_history:
        payload["recent_conversation"] = history()[-6:]
    return json.dumps(payload, ensure_ascii=False, default=str)[:30000]


def completed_today():
    today=now().astimezone().date()
    with connect() as db:
        rows=db.execute("SELECT e.* FROM task_events e JOIN tasks t ON t.id=e.task_id WHERE e.status='done' AND t.status='done' ORDER BY happened_at DESC LIMIT 2000").fetchall()
    seen=set();result=[]
    for row in rows:
        if row['task_id'] not in seen and datetime.fromisoformat(row['happened_at']).astimezone().date()==today:
            seen.add(row['task_id']);result.append(dict(row))
    return result
