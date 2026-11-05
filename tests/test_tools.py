from pathlib import Path
from unittest.mock import Mock, patch

from doai import platform_win, storage
from doai.config import Config
from doai.permissions import PermissionManager
from doai.tools.dispatcher import ToolDispatcher
from doai.tools.registry import TOOLS


def test_search_is_bounded_and_skips_hidden(tmp_path):
    (tmp_path / ".hidden").mkdir()
    (tmp_path / ".hidden" / "match.txt").write_text("hidden")
    for index in range(25):
        (tmp_path / f"match{index}.txt").write_text("test")
    found = platform_win.search_files("match", str(tmp_path))
    assert len(found) == 20
    assert not any(".hidden" in path for path in found)


def test_note_crud_through_registry():
    manager = PermissionManager(Config(), Mock())
    dispatch = ToolDispatcher(manager, lambda _: None)
    note = dispatch("create_note", {"title": "Example", "text": "Text"})
    assert dispatch("list_notes", {}) == [note]
    assert dispatch("delete_note", {"id": note["id"]}) is True
    assert storage.list_notes() == []


def test_registry_application_keyword_matches_executor():
    with patch.object(platform_win.os, "startfile", create=True) as start:
        with patch.object(platform_win.sys, "platform", "win32"):
            TOOLS["open_application"].executor(app_name="notepad")
        start.assert_called_once_with("notepad.exe")


def test_unsearched_path_requires_confirmation_even_with_allowlist(tmp_path):
    ask = Mock(return_value=(False, False))
    dispatcher = ToolDispatcher(PermissionManager(Config(allowed_tools=["open_file"]), ask), lambda _: None)
    assert dispatcher("open_file", {"path": str(tmp_path / "example.txt")}) == "user denied"
    assert ask.call_args.args[2] is False


def test_invalid_args_never_reach_permission_manager():
    manager = Mock()
    dispatch = ToolDispatcher(manager, lambda _: None)
    assert dispatch("open_application", {"app_name": 3}) == {"error": "invalid_tool_arguments"}
    assert dispatch("open_application", {"app_name": "notepad", "command": "ignored"}) == {"error": "invalid_tool_arguments"}
    manager.request.assert_not_called()


def test_hotkey_validation():
    assert platform_win.parse_hotkey("Ctrl+Alt+Space") == (3, 32)
    assert platform_win.parse_hotkey("Alt+Shift+K") == (5, ord("K"))
    assert platform_win.parse_hotkey("Ctrl+Enter") == (2, 0)
    assert platform_win.parse_hotkey("Space") == (0, 0)
