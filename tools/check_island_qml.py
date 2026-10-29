"""Exercise every QML page using isolated synthetic data, without OS integrations."""
import os
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'.deps'),str(ROOT)]
os.environ['DOAI_DATA_DIR']=str(ROOT/'.test-data'/'island-qml-review')
os.environ['QT_QUICK_CONTROLS_STYLE']='Basic'
from PySide6.QtCore import QUrl,QPoint
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtWidgets import QApplication
from PySide6.QtTest import QTest
from doai.island import IslandController

app=QApplication([]);app.setQuitOnLastWindowClosed(False)
bridge=IslandController(app,integration=False)
bridge.config.name='Preview';bridge.config.provider='demo';bridge.rebuild_provider()
bridge.messages=[dict(role='user',text='Hello'),dict(role='assistant',text='Local preview')]
engine=QQmlApplicationEngine();warnings=[]
engine.warnings.connect(lambda errors:warnings.extend(e.toString() for e in errors))
engine.rootContext().setContextProperty('B',bridge)
engine.load(QUrl.fromLocalFile(str(ROOT/'doai/qml/Island.qml')))
assert engine.rootObjects(),'QML failed to load'
window=engine.rootObjects()[0];bridge.bind(window)
for _ in range(20):
    QTest.qWait(25)
    if not window.mask().isEmpty():break
assert not window.mask().isEmpty(),'Initial input mask was not applied'
assert not window.mask().contains(QPoint(0,0)),'Transparent corner captures clicks'
bridge.pool.waitForDone(5000);app.processEvents()
sample=dict(id='preview',project='Do AI',cwd=str(ROOT),active=False,status='done',step=3,periods=[[100,225]],action='Reviewing changes',message='Updated the island interface. All checks passed.',file='doai/qml/Island.qml',diff='--- Island.qml\n+++ Island.qml\n@@ -1,2 +1,2 @@\n-width: 320\n+width: 680\n radius: 28',added=1,removed=1,subagents={},terminal={},usage=36)
bridge.load_sessions([sample])
out=ROOT/'artifacts'/'island';out.mkdir(parents=True,exist_ok=True)
for tab in ('home','claude','music','chat','timer','inbox','clipboard','notes'):
    bridge.action('tab','{"tab":"'+tab+'"}')
    QTest.qWait(350)
    window.grabWindow().save(str(out/(tab+'.png')))
for page in ('settings','permissions','volume','hooks','onboarding','notetaker','voice_review'):
    bridge.page=page;bridge.level=3;bridge.changed.emit();QTest.qWait(350)
    window.grabWindow().save(str(out/(page+'.png')))
bridge.confirm('Open Notepad?\nnotepad.exe',lambda:None,True);QTest.qWait(350);window.grabWindow().save(str(out/'approval.png'))
bridge.approval['questions']=[dict(question='Choose the layout',header='Layout',options=[dict(label='Compact',description='Small island'),dict(label='Expanded',description='Dashboard')],multiSelect=False)]
bridge.changed.emit();QTest.qWait(350);window.grabWindow().save(str(out/'question.png'))
bridge.action('collapse');bridge.config.island_theme='light';bridge.action('tab','{"tab":"home"}');QTest.qWait(350);window.grabWindow().save(str(out/'light.png'))
bridge.clock.stop();bridge.cancelled.set();bridge.pool.waitForDone(5000);app.processEvents()
window.hide()
assert not warnings,'\n'.join(warnings)
print('QML pages and approval states clean',flush=True)
