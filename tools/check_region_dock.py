"""Synthetic UI review of screen selection entry and dock; no screen upload."""
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / '.deps'), str(ROOT)]
OUT = ROOT / '.test-data/region-dock-review'
OUT.mkdir(parents=True, exist_ok=True)
os.environ['DOAI_DATA_DIR'] = str(OUT / 'data')
from PySide6.QtCore import QObject, QPointF, QUrl, QEvent, Qt
from PySide6.QtGui import QMouseEvent
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtQuickControls2 import QQuickStyle
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication
from doai.island import IslandController

app = QApplication([])
app.setQuitOnLastWindowClosed(False)
QQuickStyle.setStyle('Basic')
b = IslandController(app, integration=False)
b.clock.stop(); b.pool.waitForDone(5000)
b.config.name = 'Kaito'; b.config.language = 'kk'; b.config.island_theme = 'glass'
b.config.dock_tabs = ['whatsapp', 'telegram', 'instagram', 'binance', 'chat', 'music', 'screen_help']
b.yandex.rows=[dict(id='track:sample',kind='track',title='A long track title to check compact layout',artist='Artist',cover=''),dict(id='/playlists/sample',kind='playlist',title='My playlist',artist='',cover='')]
b.yandex.catalog_ready=True
b.level = 3; b.pinned = True; b.page = ''; b.tab = 'home'
e = QQmlApplicationEngine(); warnings = []
e.warnings.connect(lambda rows: warnings.extend(i.toString() for i in rows))
e.rootContext().setContextProperty('B', b)
e.load(QUrl.fromLocalFile(str(ROOT / 'doai/qml/Island.qml')))
assert e.rootObjects(), warnings
w = e.rootObjects()[0]; b.bind(w)
b.changed.emit()
QTest.qWait(1800)
def visual_item(item, name):
    if item.objectName() == name:return item
    for child in item.childItems():
        found = visual_item(child, name)
        if found is not None:return found
    return None

entry = visual_item(w.contentItem(), 'dock-instagram')
neighbor = visual_item(w.contentItem(), 'dock-telegram')
assert entry and neighbor
center = entry.mapToScene(QPointF(entry.width()/2, entry.height()/2)).toPoint()
def move(point):
    # Deliver to this test window, independent of another topmost application.
    app.sendEvent(w, QMouseEvent(QEvent.MouseMove, QPointF(point), QPointF(w.mapToGlobal(point)), Qt.NoButton, Qt.NoButton, Qt.NoModifier))
    app.processEvents()
move(QPointF(200,60).toPoint())
move(center)
w.grabWindow().save(str(OUT / 'dock-hover.png'))
assert entry.property('magnification') > 1.25, (entry.property('magnification'),entry.property('hovered'),b.config.reduce_motion,w.isActive(),center,w.width(),w.height())
assert neighbor.property('magnification') > 1.05
for symbol in ('instagram', 'whatsapp', 'telegram'):
    button = visual_item(w.contentItem(), 'dock-' + symbol)
    art = visual_item(button, 'dockArtwork')
    button_center = button.mapToScene(QPointF(button.width()/2, button.height()/2))
    art_center = art.mapToScene(QPointF(art.width()/2, art.height()/2))
    assert abs(button_center.x()-art_center.x()) < .1
    assert abs(button_center.y()-art_center.y()) < .1
    assert abs(button_center.y()-center.y()) < 1
w.grabWindow().save(str(OUT / 'dock-hover.png'))
move(QPointF(200,60).toPoint())
assert entry.property('magnification') == 1
b.config.reduce_motion = True; b.changed.emit(); QTest.qWait(100)
move(center)
assert entry.property('magnification') == 1
for lang in ('kk', 'ru', 'en'):
    for tab in ('screen_help','music'):
        b.config.language = lang; b.tab = tab; b.changed.emit(); QTest.qWait(800)
        assert (w.width(), w.height()) == (420, 225)
        assert not w.findChild(QObject, 'homeDock').isVisible()
        w.grabWindow().save(str(OUT / (tab + '-' + lang + '.png')))
        if tab=='music':
            section=visual_item(w.contentItem(),'musicSection')
            for name in ('system','files'):
                section.setProperty('section',name);QTest.qWait(200)
                w.grabWindow().save(str(OUT / ('music-'+name+'-'+lang+'.png')))
assert not warnings, warnings
(OUT / 'result.json').write_text(json.dumps({'dock_hover': True, 'reduced_motion': True, 'screen_languages': ['kk','ru','en'], 'warnings': warnings}, indent=2))
print('Dock magnification, neighbors, reduced motion, three screen-help layouts: passed')
b.cancelled.set(); b.spotify.close(); b.pool.waitForDone(5000)
w.hide(); e.deleteLater(); app.processEvents()
