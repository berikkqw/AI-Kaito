"""Render the 13 user portraits and character-only selection page."""
import os,sys,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'.deps'),str(ROOT)]
os.environ['DOAI_DATA_DIR']=str(ROOT/'.test-data/characters-ui')
os.environ['QSG_RENDER_LOOP']='basic'
os.environ['QT_QUICK_CONTROLS_STYLE']='Basic'
from PySide6.QtCore import QUrl,QObject
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication
from shiboken6 import delete
from doai.island import IslandController
app=QApplication([]);app.setQuitOnLastWindowClosed(False)
b=IslandController(app,integration=False);b.clock.stop();b.config.reduce_motion=True
b.config.active_agent='ollama';b.config.mascot_skin='gojo';b.config.agent_skins={'ollama':'gojo'}
engine=QQmlApplicationEngine();warnings=[];engine.warnings.connect(lambda rows:warnings.extend(r.toString() for r in rows))
engine.rootContext().setContextProperty('B',b)
engine.load(QUrl.fromLocalFile(str(ROOT/'doai/qml/Island.qml')))
assert engine.rootObjects(),warnings
w=engine.rootObjects()[0];out=ROOT/'artifacts/chibi-ui033';out.mkdir(parents=True,exist_ok=True)
try:
 for language in ('kk','ru','en'):
  for theme in ('dark','light'):
   b.config.language=language;b.config.island_theme=theme;b.action('appearance','{}');b.changed.emit();QTest.qWait(1200)
   assert w.findChild(QObject,'appearancePreview') is not None, 'Character page did not load'
   assert w.grabWindow().save(str(out/(language+'-'+theme+'.png')))
   assert len(b.state['skinOptions'])==14
   assert w.findChild(QObject,'appearancePicker') is None
 for skin in b.state['skinOptions']:
  b.action('skin',json.dumps({'skin':skin['id']}));QTest.qWait(50)
  assert b.state['skin']==skin['id']
 b.action('poke','{}');assert b.expression=='surprised'
 b.action('poke','{}');assert b.expression=='offended'
 b.action('pet','{}');assert b.expression in ('happy','shy')
 assert not warnings,'\n'.join(warnings)
 print('14 character selections, 6 localized theme layouts, poke/pet and removed color control verified')
finally:
 b.clock.stop();b.cancelled.set();b.pool.waitForDone(5000);w.hide();delete(engine)
