"""Verify independent music window geometry and hide/reopen lifecycle."""
import os,sys,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'.deps'),str(ROOT)]
out=ROOT/'.test-data/music-window';out.mkdir(parents=True,exist_ok=True)
os.environ['DOAI_DATA_DIR']=str(out/'data')
from PySide6.QtCore import QObject,QUrl,QMetaObject,Qt
from PySide6.QtWidgets import QApplication
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtQuickControls2 import QQuickStyle
from PySide6.QtTest import QTest
from doai.island import IslandController
app=QApplication([]);app.setQuitOnLastWindowClosed(False);QQuickStyle.setStyle('Basic')
b=IslandController(app,integration=False);b.clock.stop();b.pool.waitForDone(5000)
b.media={'session':True,'playing':True,'title':'Current song','artist':'Artist','source':'kaito:yandex','position':42,'duration':120};
b.config.name='Kaito';b.page='';b.config.language='kk';b.level=3;b.tab='home';b.pinned=True
b.yandex.track=dict(b.media)
b.yandex.rows=[dict(id='track:sample',kind='track',title='A sample song',artist='Artist',cover=''),dict(id='/playlists/sample',kind='playlist',title='My playlist',artist='',cover='')];b.yandex.catalog_ready=True
engine=QQmlApplicationEngine();warnings=[];engine.warnings.connect(lambda v:warnings.extend(x.toString() for x in v))
engine.rootContext().setContextProperty('B',b);engine.load(QUrl.fromLocalFile(str(ROOT/'doai/qml/Island.qml')))
assert engine.rootObjects(),warnings
w=engine.rootObjects()[0];b.bind(w);b.changed.emit();QTest.qWait(800)
QTest.qWait(2500)
cover=w.findChild(QObject,'homeAlbumCover');title=w.findChild(QObject,'homeNowPlaying');mascot=w.findChild(QObject,'homeMusicMascot')
assert cover and title and mascot
for song,asset in [('First','instagram-color.svg'),('Second','whatsapp-color.svg')]:
    art=QUrl.fromLocalFile(str(ROOT/'doai/ui/icons'/asset)).toString()
    b.yandex.track=dict(b.media,title=song,artwork=art);b.mediaChanged.emit();QTest.qWait(100)
    assert song in title.property('text') and cover.property('source').toString()==art
b.yandex.track=dict(b.media,playing=False);b.mediaChanged.emit();QTest.qWait(100)
assert not mascot.property('musicListening') and mascot.property('musicPhase')==0
b.yandex.track=dict(b.media);b.mediaChanged.emit();QTest.qWait(100)
w.grabWindow().save(str(out/'home.png'))
b.action('tab',json.dumps({'tab':'music'}));QTest.qWait(700)
p=w.findChild(QObject,'musicWindow');assert p and p.isVisible()
assert b.tab=='home' and w.width()==420 and w.height()==225
assert (p.width(),p.height())==(300,400) and b.yandex.panel_visible
assert p.x()==w.x()+w.width()+12
assert p.x()>=p.screen().availableGeometry().left() and p.y()>=p.screen().availableGeometry().top()
frame=p.grabWindow();assert frame.pixelColor(0,0).alpha()==0,'Square window corner'
frame.save(str(out/'music.png'))
for lang in ('ru','en'):
 b.config.language=lang;b.changed.emit();QTest.qWait(150)
 p.grabWindow().save(str(out/('music-'+lang+'.png')))
before=list(b.yandex.rows)
b.level=0;b.changed.emit();QTest.qWait(350)
assert not p.isVisible() and p.property('restoreWithKaito')
assert b.yandex.rows==before and b.yandex.track['playing']
b.level=3;b.changed.emit();QTest.qWait(650)
assert p.isVisible() and b.yandex.rows==before and b.yandex.track['title']=='Current song'
p.setProperty('pinned',True);p.setProperty('manualPosition',True);p.setX(20);p.setY(40)
b.level=0;b.changed.emit();QTest.qWait(350)
assert p.isVisible() and p.x()==20 and p.y()==40,'Pinned music must remain visible and placed'
b.level=3;b.changed.emit();QTest.qWait(200)
p.setProperty('pinned',False)

p.hide();QTest.qWait(100);assert not p.isVisible() and not b.yandex.panel_visible
b.action('tab',json.dumps({'tab':'music'}));QTest.qWait(450);assert p.isVisible()
assert b.yandex.rows==before and b.media['playing'] and b.media['title']=='Current song'
p.close();QTest.qWait(300);assert not p.isVisible()
b.level=0;b.changed.emit();QTest.qWait(200);b.level=3;b.changed.emit();QTest.qWait(450)
assert not p.isVisible(),'Manual hide must remain hidden'
assert not warnings,warnings[:5]
print('PASS: portrait right-side window, main unchanged, hide/reopen, close hides, no QML warnings')
b.cancelled.set();b.spotify.close();b.pool.waitForDone(5000);w.hide();engine.deleteLater();app.processEvents()
