"""Render voice-only UI on both desktop extremes; never use accounts or sensors.

The transparent-window check catches the original white-on-white bug: the skin
must have its own opaque contrasting card, independently of the desktop below.
"""
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / '.deps'), str(ROOT)]
os.environ['DOAI_DATA_DIR'] = str(ROOT / '.test-data' / 'voice-contrast-review')
os.environ['QT_QUICK_CONTROLS_STYLE'] = 'Basic'

from PySide6.QtCore import QObject, QPointF, QUrl
from PySide6.QtGui import QColor
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtQuick import QQuickWindow
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication
from shiboken6 import delete

from doai.island import IslandController


def luminance(color):
    def linear(value):
        value /= 255
        return value / 12.92 if value <= .04045 else ((value + .055) / 1.055) ** 2.4
    return .2126 * linear(color.red()) + .7152 * linear(color.green()) + .0722 * linear(color.blue())


def contrast(first, second):
    a, b = sorted((luminance(first), luminance(second)))
    return (b + .05) / (a + .05)


def main():
    app = QApplication([])
    app.setQuitOnLastWindowClosed(False)
    bridge = IslandController(app, integration=False)
    bridge.clock.stop()
    bridge.pool.waitForDone(5000)
    app.processEvents()
    bridge.config.name = 'Preview'
    bridge.config.provider = 'demo'
    bridge.config.agent_skins = {}
    bridge.config.reduce_motion = True
    bridge.config.voice_enabled = False
    bridge.config.wake_word_enabled = False
    bridge.voice_only = True
    bridge.level = 1
    bridge.page = ''
    bridge.pinned = True
    bridge.rebuild_provider()
    engine = QQmlApplicationEngine()
    warnings = []
    engine.warnings.connect(lambda errors: warnings.extend(error.toString() for error in errors))
    engine.rootContext().setContextProperty('B', bridge)
    engine.load(QUrl.fromLocalFile(str(ROOT / 'doai/qml/Island.qml')))
    assert engine.rootObjects(), 'Voice surface did not load'
    window = engine.rootObjects()[0]
    bridge.bind(window)
    window.requestActivate()
    surface = window.findChild(QObject, 'islandSurface')
    mascot = window.findChild(QObject, 'voiceMascot')
    close = window.findChild(QObject, 'voiceClose')
    assert surface is not None and mascot is not None, 'Voice UI objects missing'
    assert close is not None, 'Voice close button must remain reachable'
    out = ROOT / 'artifacts/soft-ui'
    out.mkdir(parents=True, exist_ok=True)
    rows = []
    try:
        for theme in ('dark', 'light'):
            bridge.config.island_theme = theme
            for skin in ('orbit', 'seed', 'ribbon', 'cat', 'ghost', 'moth', 'nova'):
                bridge.config.mascot_skin = skin
                for mood in ('listening', 'speaking', 'idle'):
                    bridge.mood = mood
                    bridge.set_speech_level(.65 if mood == 'speaking' else 0)
                    bridge.changed.emit()
                    window.setColor(QColor('transparent'))
                    QTest.qWait(80)
                    assert window.property('voiceSurface') is True
                    assert mascot.property('visible') and close.property('visible')
                    assert close.property('enabled'), 'Cannot stop voice interaction'
                    assert not window.findChild(QObject, 'islandHeader').property('visible')
                    width, height = (surface.property(key) for key in ('width', 'height'))
                    assert 48 <= width <= 110 and 48 <= height <= 110, (width, height)
                    ratio = window.devicePixelRatio()
                    image = window.grabWindow()
                    left, top = surface.property('x'), surface.property('y')
                    backdrop = QColor(window.property('surface'))
                    # Inner points include transparent space between vector strokes.
                    # They must be opaque even when the desktop is not painted.
                    for nx, ny in ((.15, .5), (.85, .5), (.5, .2), (.5, .75)):
                        color = image.pixelColor(round((left + width * nx) * ratio), round((top + height * ny) * ratio))
                        assert color.alpha() >= 250, f'Transparent voice backdrop: {theme}/{skin}/{mood}'
                    origin = mascot.mapToScene(QPointF(0, 0))
                    x0, y0 = round(origin.x() * ratio), round(origin.y() * ratio)
                    x1 = round((origin.x() + mascot.property('width')) * ratio)
                    y1 = round((origin.y() + mascot.property('height')) * ratio)
                    visible_pixels = sum(
                        image.pixelColor(x, y).alpha() >= 250 and contrast(image.pixelColor(x, y), backdrop) >= 7
                        for y in range(y0, y1) for x in range(x0, x1)
                    )
                    assert visible_pixels >= 25 * ratio * ratio, f'Skin blends into card: {theme}/{skin}/{mood}'
                    rows.append(dict(theme=theme, skin=skin, mood=mood, contrast_pixels=visible_pixels))
                    # Render both desktop extremes natively, without photo editing.
                    for desktop in ('white', 'black'):
                        window.setColor(QColor(desktop))
                        QTest.qWait(20)
                        rendered = window.grabWindow()
                        # The actual character region must be desktop independent.
                        for nx, ny in ((.15, .5), (.85, .5), (.5, .75)):
                            x, y = round((left + width * nx) * ratio), round((top + height * ny) * ratio)
                            assert rendered.pixelColor(x, y) == image.pixelColor(x, y), f'Desktop leaks through voice card: {theme}/{skin}/{mood}/{desktop}'
                        if skin == 'cat' and mood in ('listening', 'speaking'):
                            assert rendered.save(str(out / f'voice-{theme}-{desktop}-{mood}.png'))
        assert not bridge.camera_service.requested
        assert not bridge.recording and not bridge.wake_active
        assert not bridge.conversation_service.active
    finally:
        bridge.clock.stop()
        bridge.cancelled.set()
        bridge.voice_cancel.set()
        bridge.wake_cancel.set()
        bridge.clone_speech.release()
        bridge.natural_speech.release()
        bridge.pool.waitForDone(5000)
        window.hide()
        delete(engine)
    assert not warnings, '\n'.join(warnings)
    (out / 'voice-contrast.json').write_text(json.dumps(dict(passed=True, states=rows, desktop_backgrounds=['white', 'black'], sensors=False, warnings=warnings), indent=2), encoding='utf-8')
    print(f'{len(rows)} voice states passed on white/black desktops; opaque skin backdrop, readable contrast, stop control and compact layout verified; sensors off', flush=True)


if __name__ == '__main__':
    main()
