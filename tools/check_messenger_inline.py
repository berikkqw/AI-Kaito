"""Render native chat and exercise Enter against a fake local adapter only."""
import os,sys,time
from pathlib import Path
root=Path(__file__).resolve().parents[1];sys.path[:0]=[str(root/'.deps'),str(root)]
os.environ['DOAI_DATA_DIR']=str(root/'.test-data/native-ui-check');os.environ['QT_QPA_PLATFORM']='windows';os.environ['QT_QUICK_CONTROLS_STYLE']='Basic'
from PySide6.QtCore import Qt,QUrl
from PySide6.QtWidgets import QApplication
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtTest import QTest
from doai.island import IslandController
app=QApplication([]);b=IslandController(app,integration=False);b.clock.stop();b.config.name='Kaito';b.config.mascot_skin='cat';b.config.dock_tabs=['chat','music','whatsapp','telegram','instagram'];b.tab='whatsapp';b.page='';b.level=3
s=b.messengers.states['whatsapp'];s.update(status='connected',chats=[dict(id='alice',name='Alice',preview='Are you free tonight?',unread=2),dict(id='family',name='Family',preview='See you soon',unread=1)])
class Fake:
 def __init__(self):self.sent=[]
 def send(self,chat,text):self.sent.append((chat,text));return dict(id='2',text=text,mine=True)
 def close(self):pass
fake=Fake();b.messengers.clients['whatsapp']=fake
e=QQmlApplicationEngine();warnings=[];e.warnings.connect(lambda rows:warnings.extend(x.toString() for x in rows));e.rootContext().setContextProperty('B',b);e.load(QUrl.fromLocalFile(str(root/'doai/qml/Island.qml')))
assert e.rootObjects(),warnings
w=e.rootObjects()[0];b.bind(w);QTest.qWait(700)
out=root/'artifacts/messengers';out.mkdir(parents=True,exist_ok=True);w.grabWindow().save(str(out/'native-list.png'))
s.update(chat='alice',title='Alice',messages=[dict(id='1',text='Are you free tonight?',mine=False)]);b.changed.emit();QTest.qWait(200)
def find(item,name):
 if item.objectName()==name:return item
 for c in item.childItems():
  hit=find(c,name)
  if hit is not None:return hit
reply=find(w.contentItem(),'nativeMessengerReply');assert reply is not None,warnings
reply.forceActiveFocus();QTest.keyClick(w,Qt.Key_H);QTest.keyClick(w,Qt.Key_I);QTest.keyClick(w,Qt.Key_Return)
QTest.qWait(400)
assert fake.sent==[('alice','hi')],fake.sent
assert len(s['messages'])==2 and not s['draft']
assert w.width()==560 and w.height()==360
w.grabWindow().save(str(out/'native-chat.png'))
b.action('hide');QTest.qWait(100);b.action('tab','{"tab":"whatsapp"}');QTest.qWait(150)
assert s['chat']=='alice' and len(s['messages'])==2
assert not warnings,warnings
b.messengers.shutdown();b.cancelled.set();b.pool.waitForDone(5000);w.hide()
from shiboken6 import delete
delete(e)
print('Compact native list/chat rendered; keyboard Enter sends once to selected fake recipient; hide preserves chat')
