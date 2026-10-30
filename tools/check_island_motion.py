"""Check real QML island transitions with synthetic state and no sensors/accounts."""
import json
import os
import sys
import time
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / '.deps'), str(ROOT)]
os.environ['DOAI_DATA_DIR'] = str(ROOT / '.test-data' / 'island-motion-review')
os.environ['QT_QUICK_CONTROLS_STYLE'] = 'Basic'

from PySide6.QtCore import QObject, QPoint, QUrl
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication
from shiboken6 import delete

from doai.island import IslandController


def main():
    app = QApplication([])
    app.setQuitOnLastWindowClosed(False)
    bridge = IslandController(app, integration=False)
    bridge.clock.stop()
    bridge.pool.waitForDone(5000)
    app.processEvents()
    bridge.config.name = 'Motion preview'
    bridge.config.provider = 'demo'
    bridge.config.voice_enabled = False
    bridge.config.wake_word_enabled = False
    bridge.config.reduce_motion = False
    bridge.config.open_on_hover = False
    bridge.animations_enabled = True
    bridge.voice_only = False
    bridge.level = 0
    bridge.tab = 'home'
    bridge.page = ''
    bridge.pinned = True
    bridge.rebuild_provider()
    engine = QQmlApplicationEngine()
    warnings = []
    engine.warnings.connect(lambda errors: warnings.extend(error.toString() for error in errors))
    engine.rootContext().setContextProperty('B', bridge)
    engine.load(QUrl.fromLocalFile(str(ROOT / 'doai/qml/Island.qml')))
    assert engine.rootObjects(), 'Island failed to load'
    window = engine.rootObjects()[0]
    bridge.bind(window)
    surface = window.findChild(QObject, 'islandSurface')
    content = window.findChild(QObject, 'expandedContent')
    loader = window.findChild(QObject, 'islandPageLoader')
    assert surface is not None and content is not None and loader is not None, 'Motion inspection objects missing'
    out = ROOT / 'artifacts' / 'motion'
    out.mkdir(parents=True, exist_ok=True)
    report = {}

    def point(start):
        return dict(ms=round((time.perf_counter() - start) * 1000, 2),
                    width=round(surface.property('width'), 3), height=round(surface.property('height'), 3),
                    moving=bool(surface.property('morphing')),
                    content_width=round(content.property('width'), 3),
                    content_height=round(content.property('height'), 3),
                    opacity=round(content.property('opacity'), 4), enabled=bool(content.property('enabled')),
                    loader_active=bool(loader.property('active')), source=loader.property('source').toString())

    def transition(change, *, screenshot=False):
        start = time.perf_counter()
        change()
        rows = [point(start)]
        captured = False
        while time.perf_counter() - start < 1.1:
            QTest.qWait(16)
            rows.append(point(start))
            if screenshot and not captured and rows[-1]['ms'] >= 170:
                window.grabWindow().save(str(out / 'closing.png'))
                captured = True
            if rows[-1]['ms'] > 520 and not rows[-1]['moving']:
                break
        return rows

    def settled(width, height):
        assert abs(surface.property('width') - width) < .2
        assert abs(surface.property('height') - height) < .2
        assert not surface.property('morphing')
        assert window.y() == window.screen().geometry().top(), 'Island detached from screen top'

    def smooth(rows, increasing):
        direction = 1 if increasing else -1
        for dimension in ('width', 'height'):
            values = [row[dimension] for row in rows]
            assert all((b - a) * direction >= -.25 for a, b in zip(values, values[1:])), f'{dimension} reverses unexpectedly'
            middle = {round(v, 1) for v in values if min(values) + 1 < v < max(values) - 1}
            assert len(middle) >= 8, f'{dimension} jumped instead of animating: {values}'
        moving = [row for row in rows if row['moving']]
        assert moving and moving[-1]['ms'] >= 250, 'Motion finished too abruptly'

    try:
        QTest.qWait(700)
        opening = transition(lambda: bridge.action('expand'))
        smooth(opening, True)
        settled(520, 214)
        report['opening'] = opening

        # Settings has a different source from Panel; hiding clears s.page.
        # Its existing content must survive until the full shell closes.
        bridge.action('settings')
        QTest.qWait(700)
        width, height = content.property('width'), content.property('height')
        source = loader.property('source').toString()
        assert source.endswith('Settings.qml') and loader.property('active')
        closing = transition(lambda: bridge.action('hide'), screenshot=True)
        smooth(closing, False)
        assert not closing[0]['enabled'], 'Closing controls still accept input'
        early = next(row for row in closing if row['ms'] >= 50)
        assert early['loader_active'], 'Page was destroyed at the start of closing'
        for row in closing:
            if row['moving']:
                assert row['loader_active'], 'Page teardown occurred during shell animation'
                assert abs(row['content_width'] - width) < .2 and abs(row['content_height'] - height) < .2, 'Closing page reflows with the shrinking shell'
                assert row['source'] == source, f"Closing page source changed at {row['ms']}ms: {source} → {row['source']}"
        settled(46, 30)
        assert not loader.property('active'), 'Hidden page was not released'
        report['closing'] = closing

        # Expanding only the small pill must not reload the last hidden page.
        # Its cached source is still Settings, but that page has no visible use.
        peek = transition(lambda: bridge.wake(False))
        settled(244, 44)
        assert all(not row['loader_active'] for row in peek), 'Pill peek reloads the hidden expanded page'
        assert not content.property('enabled')
        report['pill_peek'] = peek
        bridge.action('hide')
        QTest.qWait(600)
        settled(46, 30)

        def reveal_voice():
            bridge.voice_only = True
            bridge.level = 1
            bridge.mood = 'listening'
            bridge.changed.emit()

        voice = transition(reveal_voice)
        settled(96, 94)
        assert all(not row['loader_active'] for row in voice), 'Voice reveal reloads the hidden expanded page'
        assert not content.property('enabled')
        assert window.findChild(QObject, 'voiceMascot').property('visible')
        report['voice_reveal'] = voice
        bridge.voice_only = False
        bridge.action('hide')
        QTest.qWait(600)
        settled(46, 30)

        bridge.action('expand')
        QTest.qWait(600)
        bridge.action('hide')
        QTest.qWait(150)
        before = (surface.property('width'), surface.property('height'))
        assert 46 < before[0] < 520
        reopened = transition(lambda: bridge.action('expand'))
        assert abs(reopened[0]['width'] - before[0]) < 1, 'Interrupted transition snaps its width'
        assert abs(reopened[0]['height'] - before[1]) < 1, 'Interrupted transition snaps its height'
        settled(520, 214)
        assert loader.property('active') and content.property('enabled')
        report['interrupted_reopen'] = reopened

        # Exercise the real controller's mouse-away decision, not just a button.
        bridge.pinned = False
        outside = window.mapToGlobal(QPoint(window.width() + 180, window.height() + 160))
        bridge.away_since = time.monotonic() - 1
        with patch('doai.island.QCursor.pos', return_value=outside):
            away = transition(bridge.tick)
        assert bridge.level == 0
        smooth(away, False)
        settled(46, 30)
        report['mouse_away'] = away

        for guard in ('pinned', 'dialog_active', 'approval'):
            bridge.level = 3
            bridge.page = ''
            bridge.changed.emit()
            QTest.qWait(600)
            setattr(bridge, guard, {'id': 'motion-check'} if guard == 'approval' else True)
            bridge.away_since = time.monotonic() - 1
            with patch('doai.island.QCursor.pos', return_value=outside):
                bridge.tick()
            assert bridge.level == 3, f'Auto-hide ignored {guard}'
            setattr(bridge, guard, {} if guard == 'approval' else False)
        report['guards'] = ['pinned', 'dialog_active', 'approval']

        bridge.config.reduce_motion = True
        bridge.changed.emit()
        bridge.action('hide')
        QTest.qWait(35)
        settled(46, 30)
        assert not loader.property('active')
        bridge.action('expand')
        QTest.qWait(80)
        settled(520, 214)
        report['reduced_motion'] = 'instant'
        assert not bridge.camera_service.requested and not bridge.recording and not bridge.wake_active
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
    report.update(passed=True, sensors=False, warnings=warnings)
    (out / 'motion.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    print('Smooth open/close, stable exiting layout, delayed teardown, interruption, mouse-away guards and reduced motion passed; sensors off', flush=True)


if __name__ == '__main__':
    main()
