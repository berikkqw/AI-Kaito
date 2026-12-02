"""Synthetic productivity-page layout QA. No accounts, sensors or AI requests."""
import os,sys,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'.deps'),str(ROOT)]
os.environ['DOAI_DATA_DIR']=str(ROOT/'.test-data/productivity034-ui');os.environ['QSG_RENDER_LOOP']='basic';os.environ['QT_QUICK_CONTROLS_STYLE']='Basic'
from PySide6.QtCore import QUrl,QObject
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtGui import QFontDatabase,QFont
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication
from shiboken6 import delete
from doai.island import IslandController
app=QApplication([]);app.setQuitOnLastWindowClosed(False)
for font in ('segoeui.ttf','segoeuib.ttf','SegUIVar.ttf'):QFontDatabase.addApplicationFont(str(Path(os.environ['WINDIR'])/'Fonts'/font))
app.setFont(QFont('Segoe UI',10))
b=IslandController(app,integration=False);b.clock.stop();b.config.reduce_motion=True;b.config.name='Preview';b.pinned=True;b.level=3
engine=QQmlApplicationEngine();warnings=[];engine.warnings.connect(lambda rows:warnings.extend(r.toString() for r in rows));engine.rootContext().setContextProperty('B',b)
engine.load(QUrl.fromLocalFile(str(ROOT/'doai/qml/Island.qml')));assert engine.rootObjects(),warnings
w=engine.rootObjects()[0];b.bind(w);out=ROOT/'artifacts/productivity034';out.mkdir(parents=True,exist_ok=True)
def capture(name):
 b.changed.emit();QTest.qWait(350);assert w.grabWindow().save(str(out/(name+'.png')))
try:
 for language in ('kk','ru','en'):
  b.page='work';b.changed.emit();QTest.qWait(80)
  b.config.language=language;b.page='study';b.study_state.update(name='Atoms',answer='A short lesson with a worked example.',cards=[],busy=False);capture(language+'-lesson')
  b.study_state.update(cards=[dict(question='Атом деген не?',answer='Химиялық элементтің қасиеттерін сақтайтын ең кіші бөлшек.')]);capture(language+'-cards')
  loader=w.findChild(QObject,'islandPageLoader');page=loader.property('item');assert page
  page.setProperty('revealed',True);capture(language+'-answer');assert page.property('revealed'), 'Card answer was reset by an unrelated state update'
  b.folder_search.update(results=[dict(name='Physics/lesson.txt',label='§ 2',snippet='Атом құрылысы туралы мәтін.',path='C:/synthetic/lesson.txt')],status='1 file')
  page.setProperty('finding',True);capture(language+'-search')
 b.page='routines';capture('routines')
 page=w.findChild(QObject,'islandPageLoader').property('item');page.setProperty('editing',True);page.setProperty('draftSteps',[dict(kind='application',value='notepad'),dict(kind='document',value='C:/Notes/lesson.txt'),dict(kind='timer',value=25)]);capture('routine-editor')
 b.page='';b.tab='whatsapp';b.messengers.states['whatsapp'].update(status='connected',chat='test',title='Test friend',draft='Thanks, see you!',messages=[dict(text='See you soon?',mine=False)]);capture('reply-draft')
 assert not warnings,'\n'.join(warnings)
 print('15 productivity layouts rendered without QML warnings; all data synthetic')
finally:
 b.cancelled.set();b.pool.waitForDone(5000);w.hide();delete(engine)
