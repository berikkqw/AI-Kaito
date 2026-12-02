import base64
from unittest.mock import Mock

import pytest
from PySide6.QtCore import QPoint, QRect, Qt
from PySide6.QtGui import QColor, QImage, QPainter, QPixmap
from PySide6.QtTest import QTest

from doai.services.region_picker import RegionPicker
from doai.services.screen_selection import selection_rect
from test_camera_conversation import bridge


def scene():
    picture = QPixmap(600, 400)
    picture.fill(QColor('white'))
    p = QPainter(picture)
    p.fillRect(QRect(100, 80, 200, 100), QColor('red'))
    p.end()
    screen = Mock()
    screen.geometry.return_value = QRect(-600, 0, 600, 400)
    screen.grabWindow.return_value = picture
    return screen, picture


@pytest.mark.parametrize('reverse', [False, True])
def test_drag_coordinates_and_retina_mapping(qt_app, reverse):
    screen, picture = scene()
    picker = RegionPicker(screen, picture)
    selected, cancelled = [], []
    picker.selected.connect(selected.append)
    picker.cancelled.connect(lambda: cancelled.append(True))
    picker.show()
    a, b = QPoint(100, 80), QPoint(299, 179)
    if reverse:a, b = b, a
    QTest.mousePress(picker, Qt.LeftButton, pos=a)
    QTest.mouseMove(picker, b)
    QTest.mouseRelease(picker, Qt.LeftButton, pos=b)
    assert len(selected) == 1 and not cancelled
    assert selection_rect(600, 400, selected[0]) == (100, 80, 200, 100)
    assert selection_rect(1200, 800, selected[0]) == (200, 160, 400, 200)


def test_small_click_keeps_picker_open_and_escape_cancels(qt_app):
    screen, picture = scene()
    picker = RegionPicker(screen, picture)
    selected, cancelled = [], []
    picker.selected.connect(selected.append)
    picker.cancelled.connect(lambda: cancelled.append(True))
    picker.show()
    QTest.mouseClick(picker, Qt.LeftButton, pos=QPoint(50, 50))
    assert not selected and picker.isVisible()
    QTest.keyClick(picker, Qt.Key_Escape)
    assert cancelled == [True] and not selected


def test_controller_sends_only_selected_pixels_and_releases_full_screen(bridge):
    screen, picture = scene()
    bridge.window = Mock()
    bridge.window.screen.return_value = screen
    bridge.screen_options = {'operation': 'help', 'goal': 'What color?'}
    bridge.explain_selection = Mock()
    bridge.capture_screen()
    picker = bridge._region_picker
    QTest.mousePress(picker, Qt.LeftButton, pos=QPoint(100, 80))
    QTest.mouseRelease(picker, Qt.LeftButton, pos=QPoint(299, 179))
    bridge.explain_selection.assert_called_once()
    assert 'What color?' in bridge.explain_selection.call_args.args[0]
    image = QImage.fromData(base64.b64decode(bridge.attachments[0]['source']['data']))
    for x, y in ((0, 0), (image.width()-1, image.height()-1), (image.width()//2, image.height()//2)):
        assert image.pixelColor(x, y) == QColor('red')
    assert bridge.screen_picture is None and bridge._region_picker is None
    bridge.window.show.assert_called_once()


def test_cancel_restores_window_without_analysis(bridge):
    screen, picture = scene()
    bridge.window = Mock()
    bridge.window.screen.return_value = screen
    bridge.explain_selection = Mock()
    bridge.capture_screen()
    QTest.keyClick(bridge._region_picker, Qt.Key_Escape)
    bridge.explain_selection.assert_not_called()
    bridge.window.show.assert_called_once()
    assert bridge.screen_picture is None and bridge._region_picker is None
