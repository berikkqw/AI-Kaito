"""Exercise real plan-to-alarm drag/drop using isolated local data."""
import os,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'.deps'),str(ROOT)]
os.environ['DOAI_DATA_DIR']=str(ROOT/'.test-data/alarm-drag'/__import__('uuid').uuid4().hex)
from PySide6.QtCore import QObject,QUrl,Qt,QPointF
from PySide6.QtWidgets import QApplication
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtQuickControls2 import QQuickStyle
from PySide6.QtTest import QTest
from doai.island import IslandController
from doai import database
app=QApplication([]);QQuickStyle.setStyle('Basic');app.setQuitOnLastWindowClosed(False)
b=IslandController(app,integration=False);b.clock.stop();b.pool.waitForDone(5000)
task=database.create_task(title='Drag test plan');task=next(r for r in database.list_tasks() if r['title']=='Drag test plan')
alarm=b.utilities.alarms.save(dict(title='Drag test alarm',time='08:00',days=[0,1]))
b.personal_store.refresh();b.level=3;b.page='personal';b.pinned=True
engine=QQmlApplicationEngine();warnings=[];engine.warnings.connect(lambda rows:warnings.extend(r.toString() for r in rows))
engine.rootContext().setContextProperty('B',b);engine.load(QUrl.fromLocalFile(str(ROOT/'doai/qml/Island.qml')))
w=engine.rootObjects()[0];b.bind(w);b.changed.emit();QTest.qWait(1000)
page=w.findChild(QObject,'personalPage');assert page,warnings;page.setProperty('section','day');page.setProperty('allTasks',True);QTest.qWait(300)
def walk(item):
 yield item
 for child in item.childItems():yield from walk(child)
def find(name):return next((i for i in walk(w.contentItem()) if i.objectName()==name),None)
def center(item):return item.mapToScene(QPointF(item.width()/2,item.height()/2)).toPoint()
handle=find('planAlarmDrag');target=find('planAlarmTarget');assert handle and target,warnings
QTest.mousePress(w,Qt.LeftButton,Qt.NoModifier,center(handle));QTest.qWait(150)
point=center(target)
QTest.mouseMove(w,point,150);QTest.qWait(350)
drop=find('planAlarmDrop');assert drop,'Alarm chooser did not open on drag'
QTest.mouseMove(w,center(drop),150);QTest.qWait(150);QTest.mouseRelease(w,Qt.LeftButton,Qt.NoModifier,center(drop));QTest.qWait(400)
assert alarm['taskId']==task['id'],b.utilities.snapshot()
assert not warnings,warnings
print('PASS actual drag from plan into alarm; association persisted')
b.cancelled.set();b.utilities.timer.stop();b.messengers.shutdown();b.pool.waitForDone(5000);w.hide()


