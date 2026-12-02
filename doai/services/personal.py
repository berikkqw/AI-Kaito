"""Explicit personal memory and a local daily agenda, usable without an AI provider.

The store never infers facts, reads messages, or contacts a service. Provider
context is still governed by Config.share_personal_context in the prompt layer.
"""
from datetime import datetime
import re
from threading import RLock

from .. import database


_DAY = {"бүгінгі жоспар", "бүгін не істеуім керек", "бүгінгі жоспарым", "план на сегодня",
        "что у меня сегодня", "мой план на сегодня", "today's plan", "my plan today", "what's my plan today"}
_MEMORY = {"жадымды көрсет", "жадты көрсет", "мен туралы не білесің", "покажи память",
           "что ты помнишь обо мне", "show my memory", "what do you remember about me"}
_REMEMBER = re.compile(r"^(?:есте сақта|есіңде сақта|запомни|remember)(?:\s*[:,]\s*|\s+)(.+)$", re.I | re.S)
_FORGET = re.compile(r"^(?:жадтан өшір|жадтан ұмыт|забудь|удали из памяти|forget)(?:\s*[:,]\s*|\s+)(.+)$", re.I | re.S)
_TASK = re.compile(r"^(?:тапсырма қос|добавь задачу|add task)(?:\s*[:,]\s*|\s+)(.+)$", re.I | re.S)


def wording(language, kk, ru, en):
    return {"kk": kk, "ru": ru, "en": en}.get(language, kk)


def _local_time(value):
    try:
        return datetime.fromisoformat(value).astimezone() if value else None
    except (ValueError, TypeError):
        return None


def _date_label(value):
    date = _local_time(value)
    return date.strftime("%d.%m %H:%M") if date else ""


def day_items(tasks, reminders, at=None):
    """Include today's and overdue work, with unscheduled tasks following it."""
    at = (at or datetime.now().astimezone()).astimezone()
    items = []
    for task in tasks:
        due = _local_time(task.get("deadline"))
        if task.get("status") == "done" or due and due.date() > at.date():
            continue
        items.append({**task, "kind": "task", "dueLabel": _date_label(task.get("deadline")),
                      "overdue": bool(due and due < at)})
    for reminder in reminders:
        due = _local_time(reminder.get("due_at"))
        # Task reminders repeat the same task already shown above.
        if reminder.get("delivered_at") or reminder.get("task_id") or not due or due.date() > at.date():
            continue
        items.append({**reminder, "title": reminder["text"], "kind": "reminder",
                      "dueLabel": _date_label(reminder.get("due_at")), "overdue": due < at})
    items.sort(key=lambda item: (not item["overdue"],
                                item.get("deadline") or item.get("due_at") or "9999",
                                item.get("created_at", "")))
    return items


def daily_summary(language="kk", tasks=None, reminders=None, at=None):
    items = day_items(database.list_tasks() if tasks is None else tasks,
                      database.list_reminders() if reminders is None else reminders, at)
    if not items:
        return wording(language, "Бүгінге ашық тапсырма не еске салғыш жоқ.",
                       "На сегодня нет открытых задач или напоминаний.",
                       "No open tasks or reminders for today.")
    rows = []
    for item in items[:5]:
        title = re.sub(r"\s+", " ", item["title"]).strip()[:160]
        due = _local_time(item.get("deadline") or item.get("due_at"))
        suffix = ""
        if item["overdue"]:
            suffix = wording(language, " — мерзімі өтті", " — срок прошёл", " — overdue")
        elif due:
            suffix = " — " + due.strftime("%H:%M")
        rows.append(title + suffix)
    answer = wording(language, "Бүгінгі жоспарыңыз: ", "Ваш план на сегодня: ", "Your plan for today: ") + "; ".join(rows) + "."
    if len(items) > 5:
        answer += wording(language, f" Тағы {len(items)-5} тармақ панельде.",
                          f" Ещё {len(items)-5} в панели.", f" {len(items)-5} more in the panel.")
    return answer


class PersonalStore:
    def __init__(self):
        self._lock = RLock()
        self.snapshot = {}
        self.refresh()

    def refresh(self):
        with self._lock:
            return self._refresh()

    def _refresh(self):
        memories = database.list_memory()
        tasks = database.list_tasks()
        reminders = database.list_reminders()
        self.snapshot = {
            "memory": memories,
            "tasks": [{**item, "dueLabel": _date_label(item.get("deadline"))} for item in tasks],
            "reminders": [{**item, "dueLabel": _date_label(item.get("due_at"))} for item in reminders],
            "today": day_items(tasks, reminders),
        }
        return self.snapshot

    def action(self, action, args):
        with self._lock:
            return self._action(action, args)

    def _action(self, action, args):
        if not isinstance(args, dict):
            raise ValueError("invalid_personal_action")
        identifier = str(args.get("id", ""))
        title, text = str(args.get("title", "")).strip(), str(args.get("text", "")).strip()
        if action == "memory_save":
            if not title or not text or len(title) > 200 or len(text) > 10000:
                raise ValueError("invalid_memory")
            result = (database.update_memory(identifier, title, text) if identifier
                      else database.remember_fact(title, text))
        elif action == "memory_delete":
            result = database.forget_fact(identifier)
        elif action == "task_save":
            values = dict(title=title, description=text, deadline=str(args.get("deadline", "")))
            # The compact editor does not expose all planner metadata. Preserve
            # those values when editing a task created through an agent tool.
            values.update({key: str(args[key]) for key in ("priority", "duration", "category") if key in args})
            result = database.update_task(identifier, **values) if identifier else database.create_task(**values)
        elif action == "task_toggle":
            result = database.update_task(identifier, status="done" if args.get("done", True) else "todo")
        elif action == "task_delete":
            result = database.delete_task(identifier)
        elif action == "reminder_save":
            due = str(args.get("due_at", ""))
            if not _local_time(due) or _local_time(due) <= datetime.now().astimezone():
                raise ValueError("reminder_future_required")
            result = database.create_reminder(text or title, due)
        elif action == "reminder_delete":
            result = database.delete_reminder(identifier)
        elif action == "refresh":
            result = True
        else:
            raise ValueError("invalid_personal_action")
        self.refresh()
        return result

    @staticmethod
    def matches(text):
        """Recognize a local command without reading or changing the database."""
        text = str(text).strip()
        plain = text.casefold().rstrip(".!? ")
        return plain in _DAY or plain in _MEMORY or any(pattern.match(text) for pattern in (_REMEMBER, _FORGET, _TASK))

    def command(self, text, language="kk"):
        """Only anchored, explicit instructions bypass the model. No fuzzy writes."""
        text = str(text).strip()
        plain = text.casefold().rstrip(".!? ")
        if plain in _DAY:
            self.refresh()
            return daily_summary(language, self.snapshot["tasks"], self.snapshot["reminders"])
        if plain in _MEMORY:
            self.refresh()
            if not self.snapshot["memory"]:
                return wording(language, "Жеке жадыңыз әзірге бос.", "Личная память пока пуста.", "Your personal memory is empty.")
            return "\n".join(f"{item['title']}: {item['text']}" for item in self.snapshot["memory"][:10])
        remember = _REMEMBER.match(text)
        if remember:
            value = remember.group(1).strip()
            label, separator, body = value.partition(":")
            if not separator or len(label) > 100:
                label, body = value[:80], value
            self.action("memory_save", {"title": label, "text": body})
            return wording(language, "Жеке жадқа сақтадым.", "Сохранил в личную память.", "Saved to your personal memory.")
        forget = _FORGET.match(text)
        if forget:
            label = forget.group(1).strip().strip('"«»').rstrip(".")
            self.refresh()
            matches = [item for item in self.snapshot["memory"] if item["title"].casefold() == label.casefold()]
            if len(matches) == 1:
                self.action("memory_delete", {"id": matches[0]["id"]})
                return wording(language, "Жадтан өшірдім.", "Удалил из памяти.", "Removed from your memory.")
            return wording(language, "Ондай жазба табылмады. Жад панелінен нақты атауын таңдаңыз.",
                           "Такая запись не найдена. Выберите точное название в панели памяти.",
                           "I couldn't find that entry. Select its exact title in the memory panel.")
        task = _TASK.match(text)
        if task:
            self.action("task_save", {"title": task.group(1).strip()})
            return wording(language, "Жоспарға қостым.", "Добавил в план.", "Added to your plan.")
        return None


def daily_review(language='kk'):
    done=database.completed_today();pending=[row for row in database.list_tasks() if row['status']!='done']
    title=wording(language,'Күндік қорытынды','Итоги дня','Daily review')
    completed=wording(language,'Бүгін аяқталған','Завершено сегодня','Completed today')
    remaining=wording(language,'Қалған тапсырмалар','Оставшиеся задачи','Remaining tasks')
    return (f"{title}\n{completed}: {len(done)}\n"+'\n'.join('✓ '+r['title'] for r in done[:12])
            +f"\n{remaining}: {len(pending)}\n"+'\n'.join('• '+r['title'] for r in pending[:12])
            +'\n'+wording(language,'Тек қолданбада белгіленген тапсырмалар есептеледі.','Учитываются только задачи, отмеченные в приложении.','Only tasks tracked in the app are included.'))
