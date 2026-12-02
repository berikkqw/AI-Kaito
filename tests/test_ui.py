from dataclasses import replace
from threading import Event
from time import monotonic
from unittest.mock import patch

from PySide6.QtCore import Qt
from PySide6.QtTest import QTest

from doai.ui.settings import SettingsForm
from doai.ui.permission_prompt import PermissionPrompt
from doai.config import load_config
from doai.ui.theme import PILL_HEIGHT, PILL_WIDTH, SHADOW_MARGIN, SMALL_CARD_WIDTH


def wait_until(predicate, timeout=4000):
    deadline = monotonic() + timeout / 1000
    while not predicate():
        assert monotonic() < deadline, "UI did not reach expected state"
        QTest.qWait(20)


def configure(window):
    form = window.card.content
    assert isinstance(form, SettingsForm)
    form.name.setText("Test assistant")
    form.commit()
    wait_until(lambda: not window.busy)


def test_onboarding_persists_name_and_pill_states(window):
    configure(window)
    assert load_config().name == "Test assistant"
    window.activate()
    QTest.qWait(30)
    assert window.pill.state == "focused"
    window.pill.input.setPlainText("Hello")
    assert window.pill.state == "typing"
    QTest.keyClick(window.pill.input, Qt.Key_Return, Qt.ShiftModifier)
    assert window.pill.height() > PILL_HEIGHT
    window.collapse()
    wait_until(lambda: window.width() == PILL_WIDTH + SHADOW_MARGIN * 2)
    assert window.pill.state == "idle"
    window.collapse()
    QTest.qWait(30)
    window.show_text("Still usable")
    assert window.panel_visible


def test_demo_roundtrip_and_panel_replacement(window):
    configure(window)
    window.config.provider = 'demo'
    window.rebuild_provider()
    window.config.provider = 'demo'
    window.rebuild_provider()
    window.config.provider = 'demo'
    window.rebuild_provider()
    window.pill.input.setPlainText("Hello")
    window.submit()
    wait_until(lambda: not window.busy)
    assert "Demo mode" in window.card.content.text()
    window.show_settings()
    assert isinstance(window.card.content, SettingsForm)
    window.show_text("Short answer")
    assert window.card.content.text() == "Short answer"
    assert window.card.width() == SMALL_CARD_WIDTH


class ToolProvider:
    def reply(self, message, attachments, tool_call, cancelled):
        return str(tool_call("open_application", {"app_name": "notepad"}))

    def clear(self):
        pass


def test_allow_runs_only_after_click_and_deny_does_nothing(window):
    configure(window)
    window.provider = ToolProvider()
    with patch("doai.platform_win.os.startfile", create=True) as launch:
        window.pill.input.setPlainText("Open Notepad")
        window.submit()
        wait_until(lambda: isinstance(window.card.content, PermissionPrompt))
        launch.assert_not_called()
        window.card.content.deny.click()
        wait_until(lambda: not window.busy)
        launch.assert_not_called()
        window.pill.input.setPlainText("Open Notepad")
        window.submit()
        wait_until(lambda: isinstance(window.card.content, PermissionPrompt))
        window.card.content.allow.click()
        wait_until(lambda: not window.busy)
        launch.assert_called_once_with("notepad.exe")


def test_busy_request_cannot_replace_permission_view(window):
    configure(window)
    window.provider = ToolProvider()
    window.pill.input.setPlainText("Open Notepad")
    window.submit()
    wait_until(lambda: window.pending is not None)
    pending = window.pending
    window.show_settings()
    window.submit()
    assert window.pending is pending
    window.collapse()
    wait_until(lambda: not window.busy)
    assert pending.allowed is False


def test_settings_rebuild_preserves_claude_context(window):
    from doai.ai.anthropic_provider import AnthropicProvider
    configure(window)
    window.key = 'test-key'
    window.config.provider = 'anthropic'
    window.config.provider = 'anthropic'
    window.config.provider = 'anthropic'
    window.rebuild_provider()
    assert isinstance(window.provider, AnthropicProvider)
    window.provider.history = [{'role': 'user', 'content': 'Previous message'}]
    window.config.name = 'Renamed'
    window.rebuild_provider()
    assert window.provider.history[0]['content'] == 'Previous message'


def test_planner_editor_completes_and_deletes_task(window):
    from doai import database
    from doai.ui.organizer import Organizer, OrganizerEditor
    configure(window)
    window.show_organizer()
    wait_until(lambda: isinstance(window.card.content, Organizer))
    window.organizer_action('edit_planner', {})
    editor = window.card.content
    assert isinstance(editor, OrganizerEditor)
    editor.title.setText('Native planner task')
    editor.commit()
    wait_until(lambda: not window.busy)
    task = database.list_tasks()[0]
    window.organizer_action('toggle_task', task)
    wait_until(lambda: not window.busy)
    assert database.list_tasks()[0]['status'] == 'done'
    window.organizer_action('delete_planner', task)
    assert isinstance(window.card.content, PermissionPrompt)
    window.card.content.allow.click()
    wait_until(lambda: not window.busy)
    assert database.list_tasks() == []


def test_voice_text_is_reviewed_not_submitted(window):
    configure(window)
    with patch('doai.platform_win.recognize_speech', return_value='Open something'):
        window.start_voice()
        wait_until(lambda: not window.busy)
    assert window.pill.input.toPlainText() == 'Open something'
    assert window.chat_job is None


def test_screen_requires_approval_and_explicit_send(window):
    from PySide6.QtGui import QPixmap, QColor
    from unittest.mock import Mock
    configure(window)
    picture = QPixmap(200, 100)
    picture.fill(QColor('gray'))
    screen = Mock()
    screen.grabWindow.return_value = picture
    with patch.object(window, 'screen', return_value=screen):
        window.screen_prompt()
        screen.grabWindow.assert_not_called()
        window.card.content.deny.click()
        QTest.qWait(200)
        screen.grabWindow.assert_not_called()
        window.screen_prompt()
        window.card.content.allow.click()
        wait_until(lambda: bool(window.attachments))
        assert window.chat_job is None
        assert window.attachments[0]['type'] == 'image'
        window.collapse()
        assert not window.attachments


def test_approved_windows_dialog_does_not_cancel_request(window, monkeypatch):
    from doai.tools.registry import TOOLS
    configure(window)
    release = Event()
    started = Event()
    def execute(path):
        started.set()
        release.wait(3)
        return {'removed': path}
    monkeypatch.setitem(TOOLS, 'recycle_file', replace(TOOLS['recycle_file'], executor=execute))
    class Provider:
        def reply(self, message, attachments, tool_call, cancelled):
            return str(tool_call('recycle_file', {'path': 'C:/example.txt'}))
    window.provider = Provider()
    window.pill.input.setPlainText('Delete example')
    window.submit()
    wait_until(lambda: window.pending is not None)
    window.card.content.allow.click()
    wait_until(started.is_set)
    assert window.modal_open
    window.deactivated()
    assert not window.cancelled.is_set()
    release.set()
    wait_until(lambda: not window.busy)
    assert not window.modal_open
