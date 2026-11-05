import json
from pathlib import Path
from unittest.mock import patch

from doai.config import Config, load_config, save_config
from doai.i18n import LANGUAGES, ROOT
from doai.permissions import PermissionManager, Tier
from doai import platform_win


def test_config_roundtrip(tmp_path: Path) -> None:
    target = tmp_path / "config.json"
    save_config(Config(name="Ada", allowed_tools=["search_files"]), target)
    assert load_config(target).name == "Ada"
    assert load_config(target).allowed_tools == ["search_files"]


def test_i18n_parity() -> None:
    sets = [set(json.loads((ROOT / f"{language}.json").read_text(encoding="utf-8"))) for language in LANGUAGES]
    assert sets[0] == sets[1] == sets[2]


def test_permission_denial_never_executes(tmp_path: Path) -> None:
    calls = []
    manager = PermissionManager(Config(), lambda description, args, remember: (False, False))
    result = manager.request("open_application", {"app_name": "notepad"}, Tier.CONFIRM, "open Notepad", lambda: calls.append(1))
    assert result == "user denied"
    assert calls == []


def test_safe_runs_and_critical_is_blocked(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.setenv("APPDATA", str(tmp_path))
    manager = PermissionManager(Config(), lambda description, args, remember: (False, False))
    assert manager.request("list_notes", {}, Tier.SAFE, "list notes", lambda: 42) == 42
    assert manager.request("delete_file", {}, Tier.CRITICAL, "delete file", lambda: 7) == "user denied"


def test_open_website_rejects_non_http() -> None:
    with patch.object(platform_win.webbrowser, "open") as browser:
        try:
            platform_win.open_website("file:///etc/passwd")
        except ValueError:
            pass
        else:
            raise AssertionError("Must reject file URL")
        browser.assert_not_called()


def test_application_alias(monkeypatch) -> None:
    with patch.object(platform_win.subprocess, "Popen") as process:
        monkeypatch.setattr(platform_win.sys, "platform", "linux")
        assert platform_win.open_application("notepad") == "Opened notepad"
        process.assert_called_once_with(["notepad.exe"])
