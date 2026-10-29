"""Exercise every QML page using isolated synthetic data, without OS integrations."""
import os
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'.deps'),str(ROOT)]
os.environ['DOAI_DATA_DIR']=str(ROOT/'.test-data'/'island-qml-review')
os.environ['QT_QUICK_CONTROLS_STYLE']='Basic'
from PySide6.QtCore import QUrl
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
out=ROOT/'artifacts'/'island';out.mkdir(parents=True,exist_ok=True)
for tab in ('home','claude','music','chat','timer','inbox','clipboard','notes'):
    bridge.action('tab','{"tab":"'+tab+'"}')
    QTest.qWait(350)
    window.grabWindow().save(str(out/(tab+'.png')))
for page in ('settings','permissions','volume','hooks'):
    bridge.page=page;bridge.level=3;bridge.changed.emit();QTest.qWait(350)
    window.grabWindow().save(str(out/(page+'.png')))
bridge.clock.stop();bridge.cancelled.set();bridge.pool.waitForDone(5000);app.processEvents()
window.hide()
assert not warnings,'\n'.join(warnings)
print('QML pages clean:',12,flush=True)
