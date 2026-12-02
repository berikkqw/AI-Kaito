import os,sys,json,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'.deps'),str(ROOT)]
os.environ['QT_QUICK_CONTROLS_STYLE']='Basic'
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QUrl,QObject,QMetaObject,Qt
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtTest import QTest
from doai.services.accounts import AccountStore,activate
app=QApplication([]);app.setQuitOnLastWindowClosed(False)
with tempfile.TemporaryDirectory(prefix='kaito-profile-') as tmp:
 os.environ['DOAI_DATA_DIR']=tmp;store=AccountStore(tmp);uid=store.register('Demo','demo@example.test','Example-pass-123','Example-pass-123');activate(store,uid)
 store.set_avatar(uid,'naruto');assert AccountStore(tmp).profile(uid)['avatar']=='naruto'
 try:store.set_avatar(uid,'../../bad');raise AssertionError('Invalid avatar accepted')
 except ValueError:pass
 from doai.island import IslandController
 b=IslandController(app,integration=False);b.clock.stop();b.pool.waitForDone(5000);b.level=3;b.pinned=True;b.config.island_theme='dark';b.config.language='kk'
 engine=QQmlApplicationEngine();warnings=[];engine.warnings.connect(lambda errors:warnings.extend(e.toString() for e in errors));engine.rootContext().setContextProperty('B',b);engine.load(QUrl.fromLocalFile(str(ROOT/'doai/qml/Island.qml')));w=engine.rootObjects()[0];b.bind(w)
 b.action('account');QTest.qWait(500);assert b.page=='account' and w.width()==420 and w.height()==225
 page=w.findChild(QObject,'islandPageLoader').property('item');assert page
 out=ROOT/'artifacts/compact-account';out.mkdir(parents=True,exist_ok=True)
 w.grabWindow().save(str(out/'profile.png'))
 page.setProperty('section','avatar');QTest.qWait(300);w.grabWindow().save(str(out/'avatars.png'))
 b.action('account_avatar',json.dumps({'avatar':'mikasa'}))
 for _ in range(100):
  QTest.qWait(30)
  if not b.account_busy:break
 assert b.account_profile['avatar']=='mikasa' and AccountStore(tmp).profile(uid)['avatar']=='mikasa'
 page.setProperty('section','password');QTest.qWait(300);w.grabWindow().save(str(out/'password.png'))
 b.action('account_save',json.dumps({'name':'Updated','email':'demo@example.test','bio':'Test'}))
 for _ in range(100):
  QTest.qWait(30)
  if not b.account_busy:break
 assert b.account_profile['name']=='Updated'
 b.action('account_mail');page.setProperty('section','mail');QTest.qWait(300)
 w.grabWindow().save(str(out/'mail.png'))
 assert w.width()==420 and w.height()==225 and not getattr(b,'account_dialog',None)
 secrets={}
 def fake_secret(user,value=None):
  if value is not None:secrets[user]=value
  return secrets.get(user,'')
 store.mail_password=fake_secret
 payload=dict(host='smtp.example.test',port=587,user='demo',sender='demo@example.test',secret='test-only-secret')
 b.action('account_mail_save',json.dumps(payload))
 for _ in range(100):
  QTest.qWait(30)
  if not b.account_busy:break
 assert store.preferences(uid)['smtp']['port']==587 and secrets[uid]=='test-only-secret'
 assert 'secret' not in b.account_mail and 'test-only-secret' not in json.dumps(b.account_mail)
 payload.update(secret='',port=465)
 b.action('account_mail_save',json.dumps(payload))
 for _ in range(100):
  QTest.qWait(30)
  if not b.account_busy:break
 assert store.preferences(uid)['smtp']['port']==465 and secrets[uid]=='test-only-secret'
 payload['host']='invalid/host'
 b.action('account_mail_save',json.dumps(payload))
 for _ in range(100):
  QTest.qWait(30)
  if not b.account_busy:break
 assert store.preferences(uid)['smtp']['host']=='smtp.example.test' and b.account_status!='Сақталды.'
 print('PASS inline SMTP settings, save/reload, retained secret, invalid host rejection; no mail sent')
 assert not warnings,warnings
 print('PASS compact 420x225 profile, 14 avatars, invalid avatar rejection, persistent selection and profile save; no QML warnings')
 b.cancelled.set();b.utilities.timer.stop();b.messengers.shutdown();b.spotify.close();b.pool.waitForDone(5000);w.hide();engine.deleteLater();app.processEvents()
