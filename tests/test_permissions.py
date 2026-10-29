from threading import Event
from unittest.mock import Mock

import pytest

from doai.config import Config, load_config
from doai.permissions import PermissionManager, Tier
from doai.storage import read_audit


def test_allow_once_prompts_again():
    ask = Mock(return_value=(True, False))
    execute = Mock(return_value="opened")
    manager = PermissionManager(Config(), ask)
    for _ in range(2):
        assert manager.request("open_file", {"path": "test.txt"}, Tier.CONFIRM, "description", execute) == "opened"
    assert ask.call_count == execute.call_count == 2
    assert 'opened' in read_audit()


def test_remember_is_persisted_and_revocable():
    ask = Mock(return_value=(True, True))
    manager = PermissionManager(Config(), ask)
    for _ in range(2):
        manager.request("open_website", {}, Tier.CONFIRM, "description", lambda: "ok")
    assert ask.call_count == 1
    assert load_config().allowed_tools == ["open_website"]
    manager.config.allowed_tools.clear()
    manager.request("open_website", {}, Tier.CONFIRM, "description", lambda: "ok")
    assert ask.call_count == 2


def test_force_confirm_cannot_be_remembered():
    ask = Mock(return_value=(True, True))
    manager = PermissionManager(Config(allowed_tools=["open_file"]), ask)
    manager.request("open_file", {}, Tier.CONFIRM, "description", lambda: 1, force_confirm=True)
    ask.assert_called_once_with("description", {}, False)


def test_cancelled_approval_never_executes():
    cancelled = Event()
    def ask(*args):
        cancelled.set()
        return True, True
    execute = Mock()
    manager = PermissionManager(Config(), ask, cancelled)
    assert manager.request("open_file", {}, Tier.CONFIRM, "description", execute) == "user denied"
    execute.assert_not_called()


def test_failed_executor_is_audited_without_exception_content():
    execute = Mock(side_effect=RuntimeError("sensitive value"))
    manager = PermissionManager(Config(), Mock())
    assert manager.request("create_note", {}, Tier.SAFE, "description", execute) == {"error": "tool_failed"}
    assert "tool_failed" in read_audit()
    assert "sensitive value" not in read_audit()


def test_critical_always_asks_even_if_allowlisted():
    manager = PermissionManager(Config(allowed_tools=["delete_file"]), Mock(return_value=(True, True)))
    execute = Mock(return_value='done')
    for _ in range(2):
        assert manager.request("delete_file", {}, Tier.CRITICAL, "description", execute) == 'done'
    assert manager.ask.call_count == 2
    manager.ask.assert_called_with('description', {}, False)
    manager.ask.return_value = (False, False)
    assert manager.request("delete_file", {}, Tier.CRITICAL, "description", execute) == 'user denied'
    assert execute.call_count == 2
