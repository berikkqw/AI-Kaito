import json
import os
import uuid
import threading
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .config import data_dir

_LOCK = threading.RLock()


def _secure_write(path: Path, contents: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(".tmp")
    temporary.write_text(contents, encoding="utf-8")
    temporary.replace(path)
    try:
        os.chmod(path, 0o600)
    except OSError:
        pass


def _read_json(path: Path, default: Any) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def get_api_key() -> str:
    from .platform_win import read_secret
    fallback = data_dir() / "api_key.bin"
    if fallback.exists():
        try:
            return read_secret(fallback)
        except (OSError, ValueError):
            return ""
    try:
        import keyring
        value = keyring.get_password("Do AI", "anthropic_api_key")
        if value:
            return value
    except Exception:
        pass
    return ""


def set_api_key(value: str) -> None:
    from .platform_win import write_secret
    path = data_dir() / "api_key.bin"
    try:
        import keyring
        keyring.set_password("Do AI", "anthropic_api_key", value)
        if path.exists():
            path.unlink()
        return
    except Exception:
        write_secret(path, value)


def remove_api_key() -> None:
    try:
        import keyring
        keyring.delete_password("Do AI", "anthropic_api_key")
    except Exception:
        pass
    (data_dir() / "api_key.bin").unlink(missing_ok=True)


def list_notes() -> list[dict]:
    with _LOCK:return _read_json(data_dir() / "notes.json", [])


def create_note(title: str, text: str) -> dict:
    with _LOCK:
        notes = list_notes()
        note = {"id": str(uuid.uuid4()), "title": title, "text": text}
        notes.append(note)
        _secure_write(data_dir() / "notes.json", json.dumps(notes, ensure_ascii=False))
        return note


def delete_note(id: str) -> bool:
    with _LOCK:
        notes = list_notes()
        kept = [note for note in notes if note["id"] != id]
        _secure_write(data_dir() / "notes.json", json.dumps(kept, ensure_ascii=False))
        return len(kept) != len(notes)


def audit(tool: str, args: dict, result: object) -> None:
    from .services.sessions import redact
    entry = {"time": datetime.now(timezone.utc).isoformat(), "tool": tool, "args": args, "result": result}
    if tool in ('read_clipboard','read_text_file'):
        entry['result']={'omitted':'Private content is not duplicated in audit logs'}
    with _LOCK, (data_dir() / "audit.jsonl").open("a", encoding="utf-8") as file:
        serialized = json.dumps(redact(entry), ensure_ascii=False, default=str)
        file.write(re.sub(r"sk-ant-[A-Za-z0-9_-]+", "[redacted]", serialized) + "\n")


def read_audit() -> str:
    path = data_dir() / "audit.jsonl"
    if not path.exists():
        return ""
    with path.open("rb") as file:
        file.seek(max(0, path.stat().st_size - 200_000))
        return file.read().decode("utf-8", errors="replace")
