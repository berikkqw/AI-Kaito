"""Verify social panels, synthetic QR enlargement and public asset layout."""
import os,sys,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'.deps'),str(ROOT)]
out=ROOT/'.test-data/social-check';out.mkdir(parents=True,exist_ok=True)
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
# No real accounts, credentials or network in this UI check.
b.binance.refresh_market=lambda *args:None
b.binance.data.update(marketRows=[dict(asset='BTC',price='100000',change='2.50',logo='btc'),dict(asset='ETH',price='3000',change='-1.20',logo='eth')],marketUpdated=1)
b.tab='binance';b.changed.emit();QTest.qWait(800)
assert w.findChild(QObject,'binanceMarketList')
w.grabWindow().save(str(out/'binance.png'))
b.tab='instagram';b.changed.emit();QTest.qWait(500)
assert w.findChild(QObject,'instagramStories'),warnings
w.grabWindow().save(str(out/'instagram.png'))
b.tab='telegram';b.changed.emit();QTest.qWait(300)
w.grabWindow().save(str(out/'telegram.png'))
# Synthetic QR is generated locally, never a real session token.
import qrcode,io,base64
buffer=io.BytesIO();qrcode.make('kaito-ui-test').save(buffer,format='PNG')
b.tab='whatsapp';b.messengers.states['whatsapp'].update(stage='qr',status='login',qr='data:image/png;base64,'+base64.b64encode(buffer.getvalue()).decode());b.changed.emit();QTest.qWait(500)
qr=w.findChild(QObject,'messengerQrWindow');assert qr and qr.isVisible()
assert qr.width()==300 and qr.height()==300
qr.grabWindow().save(str(out/'qr.png'))
# Switching the main tab must not destroy the QR, nor replace it with another
# service's empty state. Kaito collapse restores only previously visible panes.
b.tab='instagram';b.changed.emit();QTest.qWait(300);assert qr.isVisible()
b.level=1;b.changed.emit();QTest.qWait(400);assert not qr.isVisible()
b.level=3;b.changed.emit();QTest.qWait(500);assert qr.isVisible()
qr.setProperty('pinned',True);b.level=1;b.changed.emit();QTest.qWait(300);assert qr.isVisible()
b.level=3;b.changed.emit();qr.setProperty('pinned',False)
qr.setProperty('restoreWithKaito',False);qr.hide()
b.level=1;b.changed.emit();QTest.qWait(200)
b.level=3;b.changed.emit();QTest.qWait(300);assert not qr.isVisible()
b.utilities.alarms.save(dict(title='Weekly test',time='08:00',days=[0,2,4]))
b.utilities.trans['text']='Synthetic translated text'
for page in ('translator','alarms','personal'):
 b.page=page;b.level=3;b.changed.emit();QTest.qWait(600)
 assert w.findChild(QObject,'islandPageLoader').property('item') is not None
assert not warnings,warnings
print('PASS social main views, independent 300x300 QR, tab switch, paired hide/restore, manual hide, no QML warnings')
b.cancelled.set();b.messengers.shutdown();b.pool.waitForDone(5000);w.hide()

