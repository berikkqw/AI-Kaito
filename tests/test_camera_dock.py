from unittest.mock import patch
from threading import Event

from PySide6.QtCore import QPoint, Qt
from PySide6.QtTest import QTest
from PySide6.QtTextToSpeech import QTextToSpeech

from doai.config import load_config
from doai.ui.voice_panel import VoicePanel
from doai.ui.theme import PEEK_WIDTH, PEEK_HEIGHT
from test_ui import configure, wait_until


def test_drag_into_camera_hides_and_click_peek_opens(window):
    configure(window)
    area = window.app.primaryScreen().geometry()
    point = QPoint(area.center().x() - 30, area.top() + 6)
    with patch('doai.ui.camera_dock.QCursor.pos', return_value=point):
        window.dock.finish_drag()
        window.dock.timer.stop()
        wait_until(lambda: window.dock.state == 'hidden')
        assert not window.isVisible()
        assert not window.panel_visible
        wait_until(lambda: load_config().camera_docked)
        window.dock.poll()
        wait_until(lambda: window.dock.state == 'peek')
        assert window.isVisible()
        assert window.pill.width() == PEEK_WIDTH
        assert window.pill.height() == PEEK_HEIGHT
        window.pill.click_action()
        assert window.dock.state == 'open'
        wait_until(window.pill.input.hasFocus)
        assert not window.listening  # First click opens; it never starts the microphone.
        wait_until(lambda: not load_config().camera_docked)


def test_peek_retracts_when_pointer_leaves_and_hotkey_recovers(window):
    configure(window)
    window.dock.dock()
    window.dock.timer.stop()
    wait_until(lambda: window.dock.state == 'hidden')
    window.dock.peek()
    wait_until(lambda: window.dock.state == 'peek')
    with patch('doai.ui.camera_dock.QCursor.pos', return_value=QPoint(0, 500)):
        for _ in range(6):
            window.dock.poll()
    wait_until(lambda: window.dock.state == 'hidden')
    window.activate()
    assert window.dock.state == 'open'
    assert window.isVisible()


def test_camera_zone_uses_selected_monitor(window):
    area = window.app.primaryScreen().geometry()
    assert window.dock.near_camera(QPoint(area.center().x(), area.top() + 2))
    assert not window.dock.near_camera(QPoint(area.left() + 2, area.top() + 2))
    assert not window.dock.near_camera(QPoint(area.center().x(), area.top() + 100))


def test_voice_panel_cancel_stops_animation_and_recording(window):
    configure(window)
    def record(language, cancelled):
        cancelled.wait(2)
        return ''
    with patch('doai.platform_win.recognize_speech', side_effect=record):
        window.start_voice()
        assert isinstance(window.card.content, VoicePanel)
        assert window.pill.avatar.activity == 'listening'
        window.card.content.stopped.emit()
        wait_until(lambda: not window.busy)
        assert window.voice_cancelled.is_set()
        assert window.pill.avatar.activity == 'idle'
        assert window.pill.avatar.timer.isActive()  # Idle breathing continues while visible.


def test_word_gestures_and_hidden_character_stops_rendering(window):
    configure(window)
    face = window.pill.avatar
    window.pill.set_speaking(True)
    face.spoken_word('Hello', 0, 0, 5)
    assert face.word_energy == 1.0
    assert face.round_mouth
    face.advance()
    assert 0 < face.word_energy < 1
    window.pill.set_speaking(False)
    assert face.word_energy == 0
    window.hide()
    assert not face.timer.isActive()


def test_dock_interrupts_expansion_and_can_reopen(window):
    configure(window)
    window.dock.dock()
    window.dock.timer.stop()
    wait_until(lambda: window.dock.state == 'hidden')
    window.activate()
    QTest.qWait(80)
    window.dock.dock()
    window.dock.timer.stop()
    wait_until(lambda: window.dock.state == 'hidden')
    assert window.pill.width() == PEEK_WIDTH
    window.activate()
    wait_until(lambda: window.pill.width() == 252 and window.pill.input.hasFocus())
    assert window.pill.input.isVisible()
    assert window.pill.action.isVisible()


def test_character_mouth_follows_speech_state(window):
    configure(window)
    with patch.object(QTextToSpeech, 'say'):
        window.speak('Example')
        window.speech.stateChanged.emit(QTextToSpeech.Speaking)
        assert window.pill.avatar.activity == 'speaking'
        QTest.qWait(80)
        assert window.pill.avatar.phase > 0
        window.speech.stateChanged.emit(QTextToSpeech.Ready)
        assert window.pill.avatar.activity == 'idle'
        assert window.pill.avatar.timer.isActive()  # Idle breathing continues while visible.
