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
 wait();shell=w.findChild(QObject,'islandSurface');size=(w.width(),w.height());assert abs(size[0]-shell.width())<=1 and abs(size[1]-shell.height())<=1,(name,size,shell.width(),shell.height());sizes.append((name,size));assert w.grabWindow().save(str(out/(name+'.png')))
for theme in ('glass','dark','light'):
 b.config.island_theme=theme;b.apply_glass()
 for language in ('kk','ru','en'):
  b.config.language=language
  for page in ('','quick_panel','addons','appearance','settings'):
   b.page=page;capture(theme+'-'+language+'-'+(page or 'home'))
b.config.island_theme='glass';b.apply_glass();b.config.reduce_motion=False;b.page='';b.tab='home';b.level=3;wait(650)
# Sample the native window throughout a closing/opening morph. No large hidden HWND remains.
for level in (0,1,3):
 b.level=level;b.changed.emit()
 for frame in range(34):
  QTest.qWait(20);shell=w.findChild(QObject,'islandSurface')
  assert shell.x()>=-.1 and shell.x()+shell.width()<=w.width()+1.1 and shell.height()<=w.height()+1.1,(level,frame,w.width(),shell.width(),w.height(),shell.height())
 capture('morph-'+str(level))
# Wheel switching must survive the exact-width shell.
b.page='';b.tab='home';wait(650)
def wheel(delta):
 event=QWheelEvent(QPointF(180,90),QPointF(w.x()+180,w.y()+90),QPoint(),QPoint(0,delta),Qt.NoButton,Qt.NoModifier,Qt.ScrollUpdate,False)
 QApplication.sendEvent(w,event);QTest.qWait(900)
wheel(-120);assert b.page=='quick_panel',b.page
wheel(120);assert b.page=='' and b.tab=='home',(b.page,b.tab)
b.config.reduce_motion=False;wait(650)
# Wheel starts a delayed page transition; hide during exit must stay hidden.
def wheel(delta):
 ev=QWheelEvent(QPointF(180,90),QPointF(w.x()+180,w.y()+90),QPoint(),QPoint(0,delta),Qt.NoButton,Qt.NoModifier,Qt.ScrollUpdate,False)
 QApplication.sendEvent(w,ev)
wheel(-120);QTest.qWait(40);b.level=0;b.changed.emit();QTest.qWait(800)
assert b.level==0 and b.page=='',(b.level,b.page)
# Change reduced-motion preference during exit, then let the page load.
b.level=3;b.page='';b.tab='home';wait(750);wheel(-120);QTest.qWait(50);b.config.reduce_motion=True;b.changed.emit();QTest.qWait(800)
assert b.page=='quick_panel',b.page
loader=w.findChild(QObject,'islandPageLoader');assert loader.property('opacity')==1 and loader.property('slide')==0,(loader.property('opacity'),loader.property('slide'))
assert not warnings,'\n'.join(warnings)
(out/'result.json').write_text(json.dumps({'sizes':sizes,'warnings':warnings,'morph_samples':102,'wheel':True},indent=2))
print('45 UI variants, 102 animated window-size samples, wheel down/up: PASS')
b.cancelled.set();b.spotify.close();b.pool.waitForDone(5000);w.hide();e.deleteLater();app.processEvents()
