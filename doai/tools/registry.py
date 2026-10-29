from dataclasses import dataclass
from typing import Callable

from .. import platform_win, storage, database
from ..permissions import Tier
from ..i18n import tr


@dataclass(frozen=True)
class Tool:
    name: str
    schema: dict
    tier: Tier
    description: str
    executor: Callable[..., object]

    def anthropic_schema(self) -> dict:
        return {"name": self.name, "description": self.description, "input_schema": self.schema}

    def describe(self, args: dict, language: str) -> str:
        values = dict(args)
        if self.name == "search_files":
            values["folder"] = values.get("folder") or "\n".join(str(path) for path in platform_win.default_folders())
        return tr(f"action_{self.name}", language, **values)

    def validate(self, args: dict) -> bool:
        if not isinstance(args, dict) or set(args) - set(self.schema["properties"]):
            return False
        if not set(self.schema["required"]).issubset(args):
            return False
        return all(isinstance(value, str) and 0 < len(value) <= (100_000 if key == "text" else 2048) for key, value in args.items())


def schema(properties: dict, required: list[str]) -> dict:
    return {"type": "object", "properties": properties, "required": required, "additionalProperties": False}


S = lambda description: {"type": "string", "description": description}
TOOLS = {
    tool.name: tool for tool in (
        Tool("open_application", schema({"app_name": S("Application name")}, ["app_name"]), Tier.CONFIRM, "open application {app_name}", platform_win.open_application),
        Tool("open_website", schema({"url": S("HTTP or HTTPS URL")}, ["url"]), Tier.CONFIRM, "open website {url}", platform_win.open_website),
        Tool("search_files", schema({"query": S("Filename search"), "folder": S("Optional folder")}, ["query"]), Tier.CONFIRM, "search files for {query}", platform_win.search_files),
        Tool("open_file", schema({"path": S("Path from search results")}, ["path"]), Tier.CONFIRM, "open file {path}", platform_win.open_file),
        Tool("create_note", schema({"title": S("Note title"), "text": S("Note contents")}, ["title", "text"]), Tier.SAFE, "create note {title}", storage.create_note),
        Tool("list_notes", schema({}, []), Tier.SAFE, "list notes", storage.list_notes),
        Tool("delete_note", schema({"id": S("Note ID")}, ["id"]), Tier.SAFE, "delete note {id}", storage.delete_note),
        Tool("create_task", schema({"title": S("Task title"), "description": S("Task details"), "priority": S("low, normal or high"), "deadline": S("ISO 8601 date/time with timezone, optional"), "duration": S("Estimated minutes, 0..10080"), "category": S("Project or category")}, ["title"]), Tier.SAFE, "Create a local task. Deadline creates a reminder one hour before.", database.create_task),
        Tool("list_tasks", schema({"status": S("all, todo, doing or done")}, []), Tier.SAFE, "Read planner tasks ordered by priority and deadline.", database.list_tasks),
        Tool("update_task", schema({"id": S("Exact task ID from list_tasks"), "title": S("Title"), "description": S("Details"), "priority": S("low, normal or high"), "deadline": S("ISO 8601 date/time"), "duration": S("Estimated minutes"), "status": S("todo, doing or done"), "category": S("Category")}, ["id"]), Tier.SAFE, "Edit or complete a planner task.", database.update_task),
        Tool("delete_task", schema({"id": S("Task ID")}, ["id"]), Tier.CONFIRM, "Delete a local planner task and reminders.", database.delete_task),
        Tool("remember_fact", schema({"title": S("Fact label"), "text": S("Fact explicitly approved by the user")}, ["title", "text"]), Tier.CONFIRM, "Persist a fact only when the user asks to remember it. It may be shared in future AI requests when enabled.", database.remember_fact),
        Tool("list_memory", schema({}, []), Tier.SAFE, "Read user-approved personal memory.", database.list_memory),
        Tool("forget_fact", schema({"id": S("Fact ID")}, ["id"]), Tier.SAFE, "Forget a saved personal fact.", database.forget_fact),
        Tool("create_reminder", schema({"text": S("Reminder text"), "due_at": S("ISO 8601 date/time with timezone")}, ["text", "due_at"]), Tier.SAFE, "Create a local reminder. Delivery requires this app to be running.", database.create_reminder),
        Tool("list_reminders", schema({}, []), Tier.SAFE, "Read reminders and delivery status.", database.list_reminders),
        Tool("delete_reminder", schema({"id": S("Reminder ID")}, ["id"]), Tier.SAFE, "Cancel a local reminder.", database.delete_reminder),
        Tool("create_folder", schema({"path": S("Absolute new folder path; parent must exist")}, ["path"]), Tier.CRITICAL, "Create one local folder after fresh approval.", platform_win.create_folder),
        Tool("copy_file", schema({"source": S("Absolute source file"), "destination": S("Absolute new destination file")}, ['source', 'destination']), Tier.CRITICAL, "Copy one ordinary file, never overwrite. Requires fresh approval.", platform_win.copy_file),
        Tool("move_file", schema({"source": S("Absolute source file"), "destination": S("Absolute new destination file")}, ['source', 'destination']), Tier.CRITICAL, "Move or rename one file on the same drive, never overwrite. Requires fresh approval.", platform_win.move_file),
        Tool("recycle_file", schema({'path': S('Absolute ordinary file path')}, ['path']), Tier.CRITICAL, "Ask Windows to delete one file with Recycle Bin support. Windows may show an additional confirmation. No folders.", platform_win.recycle_file),
        Tool("read_text_file", schema({'path': S('Absolute UTF-8 text/markdown/CSV/JSON/log file, at most 100 KB')}, ['path']), Tier.CRITICAL, "Read one text file and send its content to Anthropic only after explicit user approval.", platform_win.read_text_file),
        Tool("list_windows", schema({}, []), Tier.CRITICAL, "Read visible application window titles and IDs and share with Anthropic, after fresh approval.", platform_win.list_windows),
        Tool("control_window", schema({'window_id': S('Exact window_id from list_windows'), 'title': S('Exact window title'), 'action': S('focus, minimize or close')}, ['window_id', 'title', 'action']), Tier.CRITICAL, "Focus, minimize or ask a window to close after fresh approval. Never force terminates a process.", platform_win.control_window),
        Tool("type_text", schema({'window_id': S('Exact window_id'), 'title': S('Exact window title'), 'text': S('Single line, maximum 2000 characters')}, ['window_id', 'title', 'text']), Tier.CRITICAL, "Type literal text in a specific window. Does not press Enter. Requires approval of exact text.", platform_win.type_text),
        Tool("press_shortcut", schema({'window_id': S('Exact window_id'), 'title': S('Exact window title'), 'shortcut': S('Enter, Escape, Tab, Backspace, Left, Up, Right, Down, Ctrl+A/C/V/S/Z')}, ['window_id', 'title', 'shortcut']), Tier.CRITICAL, "Send a shortcut to an approved window. Enter can submit data; ask only for user-requested actions.", platform_win.press_shortcut),
        Tool("mouse_action", schema({'window_id': S('Exact window_id'), 'title': S('Exact window title'), 'x': S('Client-area X in pixels, as a string'), 'y': S('Client-area Y in pixels, as a string'), 'action': S('move, click, double_click, scroll_up, scroll_down')}, ['window_id', 'title', 'x', 'y', 'action']), Tier.CRITICAL, "Move/click/scroll after fresh approval. Never guess coordinates from a resized screenshot. Requires exact client coordinates.", platform_win.mouse_action),
    )
}

PERSONAL_TOOLS = {'create_task', 'list_tasks', 'update_task', 'delete_task', 'remember_fact', 'list_memory', 'forget_fact', 'create_reminder', 'list_reminders', 'delete_reminder'}
DESKTOP_TOOLS = {'control_window', 'type_text', 'press_shortcut', 'mouse_action'}
