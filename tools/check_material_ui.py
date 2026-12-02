"""Isolated Qt/glass layout and transition checks; no microphone or accounts.

Run from the project root with the bundled Python/dependencies. Generated review
images and disposable data live under .test-data/clear-glass-review.
"""
import os,sys,json,math
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'.deps'),str(ROOT)]
os.environ['DOAI_DATA_DIR']=str(ROOT/'.test-data/clear-glass-review/data')
from PySide6.QtCore import Qt,QUrl,QObject,QPoint,QPointF
from PySide6.QtGui import QWheelEvent
from PySide6.QtQuick import QQuickWindow
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtQuickControls2 import QQuickStyle
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication
from doai.island import IslandController
app=QApplication([]);app.setQuitOnLastWindowClosed(False);QQuickStyle.setStyle('Basic')
b=IslandController(app,integration=False);b.clock.stop();b.pool.waitForDone(5000)
b.config.name='Kaito';b.config.glass_opacity=.49;b.config.reduce_motion=True;b.config.island_theme='glass';b.config.language='kk';b.level=3;b.pinned=True;b.page='';b.tab='home'
e=QQmlApplicationEngine();warnings=[];e.warnings.connect(lambda items:warnings.extend(i.toString() for i in items));e.rootContext().setContextProperty('B',b);e.load(QUrl.fromLocalFile(str(ROOT/'doai/qml/Island.qml')))
assert e.rootObjects(),warnings
w=e.rootObjects()[0];b.bind(w);out=ROOT/'.test-data/clear-glass-review';sizes=[]
def wait(ms=500):b.changed.emit();QTest.qWait(ms)
def capture(name):
 wait(1200);shell=w.findChild(QObject,'islandSurface');size=(w.width(),w.height());assert abs(size[0]-shell.width())<=1 and abs(size[1]-shell.height())<=1,(name,size,shell.width(),shell.height());sizes.append((name,size));assert w.grabWindow().save(str(out/(name+'.png')))

import time,ctypes
from ctypes import wintypes
b.config.dock_tabs=['whatsapp','telegram','instagram','binance','chat','music'];b.changed.emit()
for language in ('kk','ru','en'):
 b.config.language=language
 for page in ('','settings','quick_panel','appearance'):
  b.page=page;b.tab='home';capture('material-'+language+'-'+(page or 'home'));assert (w.width(),w.height())==(420,225)
b.page='';b.tab='binance';capture('binance-login')
b.binance.data.update(connected=True,total='12500.25',updated=int(time.time()),rows=[dict(asset='BTC',amount='.1',free='.1',locked='0',price='100000',value='10000'),dict(asset='USDT',amount='2500.25',free='2500.25',locked='0',price='1',value='2500.25')]);capture('binance-spot')
b.binance.data.update(mode='futures',total='1500',pnl='-32.4',available='1100',rows=[dict(asset='BTCUSDT',amount='.1',side='LONG',pnl='-32.4',entry='100324',mark='100000',liquidation='92000')]);capture('binance-futures')
b.page='';b.tab='home';b.config.reduce_motion=False;wait(900)
frames=[];w.frameSwapped.connect(lambda:frames.append(time.perf_counter()))
transitions=[]
for level in (0,3,0,3):
 frames.clear();b.level=level;b.changed.emit();native=[];painted=[]
 for i in range(40):
  QTest.qWait(20);shell=w.findChild(QObject,'islandSurface');native.append((w.width(),w.height()));painted.append((round(shell.width()),round(shell.height())))
  assert shell.x()+shell.width()<=w.width()+1 and shell.height()<=w.height()+1
 deltas=[round((y-x)*1000,1) for x,y in zip(frames,frames[1:])]
 transitions.append(dict(level=level,native_sizes=len(set(native)),painted_sizes=len(set(painted)),max_frame_ms=max(deltas,default=0),frames=len(frames)))
 assert len(set(native))<=3,transitions
 assert (w.width(),w.height())==((420,225) if level==3 else (46,30))
# The native window region must reject the rounded bottom corner.
u=ctypes.WinDLL('user32');g=ctypes.WinDLL('gdi32');g.CreateRectRgn.restype=ctypes.c_void_p;u.GetWindowRgn.argtypes=[ctypes.c_void_p,ctypes.c_void_p];g.PtInRegion.argtypes=[ctypes.c_void_p,ctypes.c_int,ctypes.c_int];g.DeleteObject.argtypes=[ctypes.c_void_p]
r=g.CreateRectRgn(0,0,0,0);assert u.GetWindowRgn(int(w.winId()),r)>0
scale=w.devicePixelRatio();assert not g.PtInRegion(r,0,round(w.height()*scale)-1);assert g.PtInRegion(r,round(w.width()*scale/2),round(w.height()*scale)-2);g.DeleteObject(r)
assert not warnings,warnings
(out/'material-result.json').write_text(json.dumps(dict(transitions=transitions,warnings=warnings),indent=2));print(transitions)
b.cancelled.set();b.spotify.close();b.pool.waitForDone(5000);w.hide();e.deleteLater();app.processEvents()
