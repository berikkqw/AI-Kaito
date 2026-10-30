import sys,os,json
from pathlib import Path
root=Path(__file__).resolve().parents[1];sys.path[:0]=[str(root/'.deps'),str(root)]
os.environ['DOAI_DATA_DIR']=str(root/'.test-data/inline-check');os.environ['QT_QPA_PLATFORM']='windows';os.environ['QT_QUICK_CONTROLS_STYLE']='Basic'
from PySide6.QtCore import Qt,QUrl,QObject,QTimer
from PySide6.QtWebEngineQuick import QtWebEngineQuick
from PySide6.QtWidgets import QApplication
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtTest import QTest
QApplication.setAttribute(Qt.AA_ShareOpenGLContexts);QtWebEngineQuick.initialize();app=QApplication([])
from doai.island import IslandController
b=IslandController(app,integration=False);b.clock.stop();b.config.name='Kaito';b.messengers.enabled=['whatsapp'];b.messengers.selected='whatsapp';b.tab='messengers';b.page='';b.level=3
fixture=root/'.test-data/inline-fixture.html';fixture.write_text('<html><body style="background:black;color:white"><h2>Local test · Alice</h2><p>Hello</p><textarea id="reply" placeholder="Reply"></textarea><button onclick="document.getElementById(\'out\').textContent=document.getElementById(\'reply\').value">Send</button><p id="out"></p></body></html>',encoding='utf-8')
b.messenger_test_url=QUrl.fromLocalFile(str(fixture)).toString()
e=QQmlApplicationEngine();warnings=[];e.warnings.connect(lambda rows:warnings.extend(x.toString() for x in rows));e.rootContext().setContextProperty('B',b);e.load(QUrl.fromLocalFile(str(root/'doai/qml/Island.qml')))
assert e.rootObjects(),warnings
w=e.rootObjects()[0];b.bind(w);QTest.qWait(3000)
def find(item,name):
 if item.objectName()==name:return item
 for child in item.childItems():
  found=find(child,name)
  if found is not None:return found
 return None
web=find(w.contentItem(),'messengerWeb_whatsapp');assert web is not None,warnings
assert w.property('messengerExpanded') and w.width()>=700
assert web.property('visible')
from PySide6.QtQml import QQmlExpression
# Exercise only our local fixture's composer; never execute JavaScript in a real account.
script="document.getElementById('reply').value='Local test reply';document.querySelector('button').click();document.getElementById('out').textContent"
import json
expr=QQmlExpression(e.rootContext(),web,"runJavaScript("+json.dumps(script)+",function(value){objectName='verified_'+value})")
expr.evaluate();QTest.qWait(400)
assert not expr.hasError() and web.objectName()=='verified_Local test reply'
web.setObjectName('messengerWeb_whatsapp')

b.action('hide');QTest.qWait(350);assert find(w.contentItem(),'messengerWeb_whatsapp') is web
b.action('tab','{"tab":"messengers"}');QTest.qWait(350)
out=root/'artifacts/messengers';out.mkdir(parents=True,exist_ok=True);w.grabWindow().save(str(out/'inline.png'))
assert not warnings,warnings
print('Persistent in-island web composer rendered; hide/reopen preserves the session',flush=True)
b.cancelled.set();b.pool.waitForDone(3000);w.hide()
from shiboken6 import delete
delete(e)
