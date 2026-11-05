from unittest.mock import patch

from PySide6.QtCore import QPoint

from doai.ui.home import HomePanel
from doai.ui.organizer import Organizer
from doai.ui.permission_prompt import PermissionPrompt
from test_ui import configure, wait_until


def test_menu_opens_planner_and_close_returns_to_bar(window):
    configure(window)
    window.pill.menu_button.click()
    assert isinstance(window.card.content, HomePanel)
    window.card.content.buttons['planner'].click()
    wait_until(lambda: isinstance(window.card.content, Organizer))
    window.card.dismiss.click()
    wait_until(lambda: not window.panel_visible)
    window.pill.menu_button.click()
    assert isinstance(window.card.content, HomePanel)


def test_menu_screen_action_keeps_capture_behind_consent(window):
    configure(window)
    window.show_menu()
    with patch.object(window, 'capture_screen') as capture:
        window.card.content.buttons['screen_vision'].click()
        assert isinstance(window.card.content, PermissionPrompt)
        capture.assert_not_called()
        window.show_menu()
        assert isinstance(window.card.content, PermissionPrompt)
        window.card.content.deny.click()
        capture.assert_not_called()
        wait_until(lambda: not window.panel_visible)
        window.show_menu()
        assert isinstance(window.card.content, HomePanel)


def test_peek_does_not_stay_open_for_invisible_window_padding(window):
    configure(window)
    window.dock.dock()
    window.dock.timer.stop()
    wait_until(lambda: window.dock.state == 'hidden')
    window.dock.peek()
    wait_until(lambda: window.dock.state == 'peek')
    # Inside the old expanded window, but well outside the visible capsule.
    point = window.mapToGlobal(QPoint(22, 48))
    with patch('doai.ui.camera_dock.QCursor.pos', return_value=point):
        for _ in range(6):
            window.dock.poll()
    wait_until(lambda: window.dock.state == 'hidden')
