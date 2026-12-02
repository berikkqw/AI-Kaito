"""Isolated academic workflow and screenshots; never sends real email."""
import os,sys,time,json,uuid
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'.deps'),str(ROOT)]
out=ROOT/'.test-data/academic-ui'/uuid.uuid4().hex;out.mkdir(parents=True,exist_ok=True)
os.environ['DOAI_DATA_DIR']=str(out/'data')
from PySide6.QtCore import QObject,QUrl
from PySide6.QtWidgets import QApplication
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtQuickControls2 import QQuickStyle
from PySide6.QtTest import QTest
from doai.island import IslandController
app=QApplication([]);app.setQuitOnLastWindowClosed(False);QQuickStyle.setStyle('Basic')
b=IslandController(app,integration=False);b.clock.stop();b.pool.waitForDone(5000)
b.config.language='kk';b.config.island_theme='dark';b.page='academic';b.level=3;b.pinned=True
engine=QQmlApplicationEngine();warnings=[];engine.warnings.connect(lambda rows:warnings.extend(r.toString() for r in rows));engine.rootContext().setContextProperty('B',b)
engine.load(QUrl.fromLocalFile(str(ROOT/'doai/qml/Island.qml')));assert engine.rootObjects(),warnings
w=engine.rootObjects()[0];b.bind(w);b.changed.emit();QTest.qWait(800)
page=w.findChild(QObject,'academicPage');assert page,warnings
shots=ROOT/'artifacts/academic';shots.mkdir(parents=True,exist_ok=True)
def snap(name):QTest.qWait(250);w.grabWindow().save(str(shots/(name+'.png')))
def act(op,data={}):
 b.action('academic_'+op,json.dumps(data));end=time.monotonic()+15
 while b.academic.busy and time.monotonic()<end:QTest.qWait(40);time.sleep(.02)
 assert not b.academic.busy and not b.academic.error,b.academic.snapshot()
snap('login');page.setProperty('authPage','register');snap('register')
act('register',dict(name='Demo Student',email='student@example.test',password='Demo-password-123',confirmation='Demo-password-123'))
act('login',dict(email='student@example.test',password='Demo-password-123'))
for name,price,latency,quality in [('Demo Budget',1,5,60),('Demo Fast',3,1,70),('Demo Quality',5,3,95)]:act('save',dict(name=name,price=price,latency=latency,quality=quality,category='DEMO',notes='Synthetic teaching data, not actual provider measurements.'))
page.setProperty('page','agents');snap('agents')
act('compare',dict(weights=dict(price=1,latency=1,quality=2)))
for name in ('compare','history','profile','password','smtp','mail','edit'):
 page.setProperty('page',name);snap(name)
act('search_ai',dict(query='Budget'));assert len(b.academic.rows)==1
act('logout');assert not b.academic.profile and not b.academic.rows and not b.academic.history
b.action('academic_save',json.dumps(dict(name='unauthorized',price=1,latency=1,quality=1)))
assert b.academic.error
assert not warnings,warnings
print('PASS register/login, protected CRUD, compare/chart, history/profile/SMTP/export layouts, intelligent search and logout; no QML warnings')
b.cancelled.set();b.academic.cancelled.set();b.messengers.shutdown();b.utilities.timer.stop();b.pool.waitForDone(5000);w.hide()
