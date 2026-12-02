"""Agent picker and setup UI, synthetic profiles; no network or account access."""
import os,sys,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'.deps'),str(ROOT)]
os.environ['DOAI_DATA_DIR']=str(ROOT/'.test-data/workspace039-ui');os.environ['QT_QPA_PLATFORM']='offscreen';os.environ['QSG_RENDER_LOOP']='basic';os.environ['QT_QUICK_CONTROLS_STYLE']='Basic'
from PySide6.QtCore import QUrl,QObject,QMetaObject
from PySide6.QtGui import QFontDatabase,QFont
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication
from unittest.mock import Mock
from shiboken6 import delete
from doai.island import IslandController
app=QApplication([]);app.setQuitOnLastWindowClosed(False)
for font in ('segoeui.ttf','segoeuib.ttf'):QFontDatabase.addApplicationFont(str(Path(os.environ['WINDIR'])/'Fonts'/font))
app.setFont(QFont('Segoe UI',10))
b=IslandController(app,integration=False);b.clock.stop();b.pool.waitForDone(5000);app.processEvents();b.config.reduce_motion=True;b.config.name='Preview';b.pinned=True;b.level=3;b.page='';b.tab='chat';b.run_job=Mock()
engine=QQmlApplicationEngine();warnings=[];engine.warnings.connect(lambda rows:warnings.extend(r.toString() for r in rows));engine.rootContext().setContextProperty('B',b)
engine.load(QUrl.fromLocalFile(str(ROOT/'doai/qml/Island.qml')));assert engine.rootObjects(),warnings
w=engine.rootObjects()[0];b.bind(w);out=ROOT/'artifacts/workspace039';out.mkdir(parents=True,exist_ok=True)
def wait():b.changed.emit();QTest.qWait(350)
def capture(name):wait();assert w.grabWindow().save(str(out/(name+'.png')))
try:
 from PySide6.QtCore import QPoint, QPointF, Qt
 from PySide6.QtGui import QWheelEvent
 b.page='';b.tab='home';wait()
 def wheel(delta):
  event=QWheelEvent(QPointF(270,120),QPointF(270,120),QPoint(),QPoint(0,delta),Qt.NoButton,Qt.NoModifier,Qt.ScrollUpdate,False)
  QApplication.sendEvent(w,event);QTest.qWait(800)
 wheel(-120);assert b.page=='quick_panel',b.page
 wheel(120);assert b.page=='' and b.tab=='home',(b.page,b.tab)
 b.tab='chat';wait();wheel(-120);assert b.page=='' and b.tab=='chat'
 for language in ('kk','ru','en'):
  b.config.language=language;b.page='workspace';b.tab='work';capture(language+'-workspace')
  b.media=dict(session=True,playing=True,title='Evening music',artist='Local media session',source='Spotify',position=42,duration=180,artwork='')
  b.page='';b.tab='home';capture(language+'-home')
  for page in ('quick_panel','home_agents','binance'):
   b.page=page;capture(language+'-'+page)
  w.setProperty('dropping',True);capture(language+'-drop');w.setProperty('dropping',False)
  b.page='';b.tab='music';capture(language+'-local-music')
  b.page='settings';capture(language+'-settings')
  settings=w.findChild(QObject,'voiceSettings');assert settings is not None
  settings.setProperty('section','voice');capture(language+'-character-voice')
 assert not warnings,'\n'.join(warnings)
 print('Workspace, local music and settings loaded in three languages without QML warnings')
finally:
 b.spotify.close();b.cancelled.set();b.pool.waitForDone(5000);w.hide();delete(engine)
