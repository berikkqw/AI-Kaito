from datetime import datetime, timedelta, timezone
from unittest.mock import patch

import pytest

from doai import database
from doai.ai.prompts import system_prompt
from doai.config import Config
from doai.services.personal import PersonalStore, daily_summary, day_items


def test_memory_edit_keeps_identity_and_duplicate_edit_is_atomic():
    store = PersonalStore()
    store.action("memory_save", {"title": "Музыка", "text": "Jazz"})
    first = store.snapshot["memory"][0]
    store.action("memory_save", {"id": first["id"], "title": "Music", "text": "Piano"})
    assert store.snapshot["memory"][0]["id"] == first["id"]
    store.action("memory_save", {"title": "Study", "text": "Evenings"})
    with pytest.raises(ValueError, match="memory_title_exists"):
        store.action("memory_save", {"id": first["id"], "title": "Study", "text": "Bad overwrite"})
    assert {x["title"]: x["text"] for x in PersonalStore().snapshot["memory"]} == {"Music": "Piano", "Study": "Evenings"}
    store.action("memory_delete", {"id": first["id"]})
    assert [x["title"] for x in PersonalStore().snapshot["memory"]] == ["Study"]


@pytest.mark.parametrize("remember,forget,language", [
    ("Есте сақта: Музыка: домбыра", "Жадтан өшір: Музыка", "kk"),
    ("Запомни: Музыка: домбыра", "Забудь: Музыка", "ru"),
    ("Remember: Музыка: домбыра", "Forget: Музыка", "en"),
])
def test_explicit_local_memory_commands_three_languages(remember, forget, language):
    store = PersonalStore()
    assert store.command(remember, language)
    assert database.list_memory()[0]["text"] == "домбыра"
    assert store.command(forget, language)
    assert database.list_memory() == []


def test_ordinary_conversation_never_implicitly_saves_or_erases():
    store = PersonalStore()
    for text in ("Мен Алматыда тұрамын", "I remember last summer", "Please do not remember this", "Не запоминай это", "He said forget: Secret"):
        assert store.command(text) is None
    assert store.snapshot["memory"] == []
    store.command("Remember: Work: Designer", "en")
    assert "couldn't find" in store.command("Forget: Wor", "en")
    assert len(database.list_memory()) == 1


def test_sharing_off_blocks_personal_context_but_keeps_local_ui():
    store = PersonalStore()
    store.command("Remember: Favourite: Green", "en")
    with patch("doai.database.context", side_effect=AssertionError("No provider access")):
        prompt = system_prompt(Config(share_personal_context=False))
    assert "Green" not in prompt
    assert "Green" in store.command("show my memory", "en")
    assert "Green" in system_prompt(Config(share_personal_context=True))


def test_cache_does_not_read_database_during_ui_state_access():
    store = PersonalStore()
    with patch("doai.database.connect", side_effect=AssertionError("Unexpected DB read")):
        for _ in range(50):
            assert store.snapshot["memory"] == []
        assert store.matches("Есте сақта: музыка: jazz")
        assert store.matches("what's my plan today")
        assert not store.matches("I love jazz")


def test_daily_agenda_combines_overdue_today_and_unscheduled_without_duplicates():
    at = datetime(2030, 4, 10, 12, tzinfo=timezone.utc).astimezone()
    earlier = (at - timedelta(hours=2)).isoformat()
    later = (at + timedelta(hours=1)).isoformat()
    next_day = (at + timedelta(days=1)).isoformat()
    tasks = [dict(id="old", title="Overdue lesson", status="todo", deadline=earlier),
             dict(id="done", title="Done", status="done", deadline=earlier),
             dict(id="future", title="Tomorrow", status="todo", deadline=next_day),
             dict(id="open", title="Read", status="todo", deadline=None)]
    reminders = [dict(id="visit", text="Appointment", due_at=later, delivered_at=None, task_id=None),
                 dict(id="task-copy", text="Overdue lesson", due_at=earlier, task_id="old", delivered_at=None),
                 dict(id="past", text="Already told", due_at=earlier, task_id=None, delivered_at=earlier)]
    rows = day_items(tasks, reminders, at)
    assert [x["id"] for x in rows] == ["old", "visit", "open"]
    summary = daily_summary("en", tasks, reminders, at)
    assert "Appointment" in summary and "Overdue lesson — overdue" in summary
    assert "Tomorrow" not in summary and "Already told" not in summary


def test_tasks_complete_and_restore_with_persistent_reminders():
    store = PersonalStore()
    store.action("task_save", {"title": "Lesson", "deadline": (datetime.now().astimezone()+timedelta(hours=2)).isoformat()})
    task = store.snapshot["tasks"][0]
    assert len(database.list_reminders()) == 1
    store.action("task_toggle", {"id": task["id"], "done": True})
    assert database.list_tasks()[0]["status"] == "done"
    assert database.list_reminders() == []
    store.action("task_toggle", {"id": task["id"], "done": False})
    assert len(database.list_reminders()) == 1
    store.action("task_delete", {"id": task["id"]})
    assert database.list_reminders() == []


def test_compact_task_editor_preserves_agent_created_metadata():
    task = database.create_task("Essay", priority="high", duration="90", category="Study")
    store = PersonalStore()
    store.action("task_save", {"id": task["id"], "title": "Long essay", "text": "References"})
    result = database.list_tasks()[0]
    assert (result["title"], result["priority"], result["duration"], result["category"]) == ("Long essay", "high", 90, "Study")


def test_manual_reminder_requires_future_nonempty_time_and_can_be_deleted():
    store = PersonalStore()
    for args in ({"text": "", "due_at": "2035-10-30T10:00"}, {"text": "Read", "due_at": "yesterday"},
                 {"text": "Read", "due_at": "2000-10-30T10:00"}):
        with pytest.raises(ValueError):
            store.action("reminder_save", args)
    store.action("reminder_save", {"text": "Read", "due_at": (datetime.now().astimezone()+timedelta(minutes=10)).isoformat()})
    identifier = store.snapshot["reminders"][0]["id"]
    store.action("reminder_delete", {"id": identifier})
    assert database.list_reminders() == []


def test_malformed_memory_cannot_erase_existing_fact():
    store = PersonalStore()
    store.command("Remember: Safe: Keep this", "en")
    for text in ("Remember: Safe:", "Remember: " + "x"*10001):
        with pytest.raises(ValueError):
            store.command(text, "en")
    assert database.list_memory()[0]["text"] == "Keep this"
