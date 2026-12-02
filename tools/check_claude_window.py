"""Native Qt lifecycle check for the detached Claude pane; no CLI/account calls."""
import os,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'.deps'),str(ROOT)]
out=ROOT/'.test-data/claude-window';out.mkdir(parents=True,exist_ok=True)
os.environ['DOAI_DATA_DIR']=str(out/'data')
from PySide6.QtCore import QObject,QUrl,QMetaObject,Qt,QPointF,QProcess
from PySide6.QtWidgets import QApplication
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtQuickControls2 import QQuickStyle
from PySide6.QtTest import QTest
from doai.island import IslandController
app=QApplication([]);app.setQuitOnLastWindowClosed(False);QQuickStyle.setStyle('Basic')
b=IslandController(app,integration=False);b.clock.stop();b.pool.waitForDone(5000)
b.level=3;b.pinned=True;b.config.island_theme='dark'
engine=QQmlApplicationEngine();warnings=[]
engine.warnings.connect(lambda rows:warnings.extend(r.toString() for r in rows))
engine.rootContext().setContextProperty('B',b)
engine.load(QUrl.fromLocalFile(str(ROOT/'doai/qml/Island.qml')))
assert engine.rootObjects(),warnings
w=engine.rootObjects()[0];b.bind(w);b.changed.emit();QTest.qWait(700)
popup=w.findChild(QObject,'claudeWindow');assert popup and not popup.isVisible()
b.action('tab','{"tab":"claude"}');QTest.qWait(700)
assert popup.isVisible() and popup.width()>=460,warnings
content=popup.findChild(QObject,'claudeSessionContent');assert content,warnings
worker=QProcess();worker.start(sys.executable,['-c','import time;time.sleep(45)']);assert worker.waitForStarted(3000)
b.claude_console.process=worker;b.claude_console.busy=True
composer=popup.findChild(QObject,'claudeComposer');assert composer
composer.setProperty('text','Draft retained while hidden')
b.claude_console.rows=[dict(role='user',text='Synthetic request'),dict(role='assistant',text='Synthetic answer')]
b.claude_console.pending={'test':dict(tool_name='Write',input={'file_path':'sample.txt','content':'example'})}
b.changed.emit();QTest.qWait(200)
assert popup.findChild(QObject,'claudeOutput').property('text').endswith('Synthetic answer')
b.claude_console.pending={};b.changed.emit();QTest.qWait(100)
popup.grabWindow().save(str(out/'claude-window.png'))
def walk(item):
 yield item
 for child in item.childItems():yield from walk(child)
def click(name):
 item=next(i for i in walk(popup.contentItem()) if i.objectName()==name)
 pt=item.mapToScene(QPointF(item.width()/2,item.height()/2)).toPoint()
 QTest.mouseClick(popup,Qt.LeftButton,Qt.NoModifier,pt);QTest.qWait(250)
width=popup.width();click('claudeTraffic_size');assert popup.width()>width
click('claudeTraffic_size');assert popup.width()==width
popup.setProperty('manualPosition',True);popup.setX(50);popup.setY(60)
click('claudePin');assert popup.property('pinned')
b.level=0;b.changed.emit();QTest.qWait(350);assert popup.isVisible()
b.level=3;b.changed.emit();QTest.qWait(300);click('claudePin')
b.level=0;b.changed.emit();QTest.qWait(350);assert not popup.isVisible()
b.level=3;b.changed.emit();QTest.qWait(400);assert popup.isVisible()
assert popup.x()==50 and popup.y()==60
assert popup.findChild(QObject,'claudeSessionContent')==content
assert composer.property('text')=='Draft retained while hidden'
click('claudeTraffic_hide');assert not popup.isVisible()
assert worker.state()==QProcess.Running and b.claude_console.busy
b.claude_console.add('assistant','Answer arrived while hidden');QTest.qWait(100)
b.level=0;b.changed.emit();QTest.qWait(250)
b.level=3;b.changed.emit();QTest.qWait(300);assert not popup.isVisible()
b.action('claude_window','');QTest.qWait(300);assert popup.isVisible()
assert popup.findChild(QObject,'claudeOutput').property('text').endswith('Answer arrived while hidden')
worker.kill();worker.waitForFinished(3000);b.claude_console.process=None;b.claude_console.busy=False
b.claude_console.save()
from doai.services.claude_console import ClaudeConsole
restored=ClaudeConsole(b,b.claude_console.path)
assert restored.rows[-1]['text']=='Answer arrived while hidden' and restored.draft=='Draft retained while hidden'
click('claudeTraffic_close');assert not popup.isVisible()
assert not warnings,warnings
print('PASS Claude window: separate lazy content, three controls, pin, paired hide/restore, retained content/position, explicit hide, no QML warnings')
b.cancelled.set();b.utilities.timer.stop();b.messengers.shutdown();b.pool.waitForDone(5000);w.hide()
