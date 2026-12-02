"""Native account gate/profile workflow using synthetic data only."""
import os,sys,time,tempfile,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'.deps'),str(ROOT)]
from PySide6.QtWidgets import QApplication,QPushButton,QLineEdit
from PySide6.QtCore import Qt,QUrl
from PySide6.QtTest import QTest
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtQuickControls2 import QQuickStyle
from doai.services.accounts import AccountStore,activate
from doai.services.account_ui import AccountDialog,open_profile
app=QApplication([]);app.setQuitOnLastWindowClosed(False);QQuickStyle.setStyle('Basic')
shots=ROOT/'artifacts/accounts';shots.mkdir(parents=True,exist_ok=True)
def wait(dialog):
    end=time.monotonic()+15
    while dialog.busy and time.monotonic()<end:app.processEvents();time.sleep(.02)
    assert not dialog.busy
    app.processEvents()
def click(dialog,label):
    button=next(b for b in dialog.findChildren(QPushButton) if b.text()==label)
    QTest.mouseClick(button,Qt.LeftButton);wait(dialog)
with tempfile.TemporaryDirectory(prefix='kaito-accounts-') as tmp:
    os.environ['DOAI_DATA_DIR']=tmp;store=AccountStore(tmp);dialog=AccountDialog(store);dialog.show();QTest.qWait(300);dialog.grab().save(str(shots/'login.png'))
    assert dialog.authenticated_uid is None
    dialog.tabs.setCurrentIndex(1);fields=dialog.tabs.widget(1).findChildren(QLineEdit)
    for field,value in zip(fields,['Demo User','demo@example.test','Example-pass-123','Example-pass-123']):field.setText(value)
    dialog.grab().save(str(shots/'register.png'));click(dialog,'Аккаунт жасау');assert dialog.tabs.currentIndex()==0
    dialog.password.setText('wrong-password');click(dialog,'Кіру');assert dialog.authenticated_uid is None and dialog.isVisible()
    dialog.password.setText('Example-pass-123');click(dialog,'Кіру');assert dialog.authenticated_uid
    assert AccountStore(tmp).remembered()==dialog.authenticated_uid
    activate(store,dialog.authenticated_uid)
    from doai.island import IslandController
    b=IslandController(app,integration=False);b.clock.stop();b.config.name='Kaito';b.level=3;b.page='';b.pinned=True
    engine=QQmlApplicationEngine();warnings=[];engine.warnings.connect(lambda rows:warnings.extend(r.toString() for r in rows));engine.rootContext().setContextProperty('B',b);engine.load(QUrl.fromLocalFile(str(ROOT/'doai/qml/Island.qml')));assert engine.rootObjects();window=engine.rootObjects()[0];b.bind(window);b.changed.emit();QTest.qWait(600);window.grabWindow().save(str(shots/'home.png'))
    open_profile(b);profile=b.account_dialog;QTest.qWait(200);profile.grab().save(str(shots/'profile.png'))
    profile.tabs.widget(0).findChildren(QLineEdit)[0].setText('Берік Demo');click(profile,'Профильді сақтау');assert b.account_profile['name']=='Берік Demo'
    for index,name in [(1,'password'),(2,'mail')]:profile.tabs.setCurrentIndex(index);QTest.qWait(80);profile.grab().save(str(shots/(name+'.png')))
    profile.reject();assert not warnings,warnings
    b.cancelled.set();b.academic.cancelled.set();b.messengers.shutdown();b.utilities.timer.stop();b.pool.waitForDone(5000);window.hide();engine.deleteLater();app.processEvents()
    result=dict(registration=True,invalid_password_rejected=True,login=True,profile_saved=True,home_loaded=True,qml_warnings=warnings)
    (shots/'ui-validation.json').write_text(json.dumps(result),encoding='utf-8');print(result)
