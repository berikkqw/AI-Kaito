import os,sys,time
from pathlib import Path
from unittest.mock import Mock,patch
sys.path[:0]=[str(Path('.deps').resolve()),str(Path('.').resolve())]
os.environ['DOAI_DATA_DIR']=str(Path('.test-data/vision-ui-live').resolve())
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import QApplication,QPushButton
from PySide6.QtTest import QTest
from doai.app import Window
app=QApplication([]);w=Window(app,integration=False);w.config.name='Do AI';w.config.language='kk';w.config.share_personal_context=False;w.apply_config();w.rebuild_provider();w.modal_open=True;w.show();w.collapse();QTest.qWait(300)
fake=Mock();fake.grabWindow.return_value=QPixmap('artifacts/vision-test.png')
with patch.object(w,'screen',return_value=fake):
 w.screen_prompt();w.card.content.allow.click();started=time.monotonic()
 while w.mode!='screen_preview' and time.monotonic()-started<5:QTest.qWait(20)
 assert w.mode=='screen_preview' and w.chat_job is None
 QTest.qWait(500);w.grab().save('artifacts/DoAI-Vision-Preview.png')
 w.pill.input.setPlainText('Суреттегі Verification code және Total мәндерін дәл жаз.')
 next(b for b in w.card.content.findChildren(QPushButton) if b.text()==w.t('analyse_screen')).click()
 started=time.monotonic()
 while w.busy and time.monotonic()-started<180:QTest.qWait(50)
 assert not w.busy
 answer=w.card.content.text();print('UI VISION ANSWER:',answer,flush=True);print('SECONDS:',round(time.monotonic()-started,1),flush=True)
 assert 'K7M482' in answer and '42' in answer
 QTest.qWait(500);w.grab().save('artifacts/DoAI-Vision-Result.png')
w.closing=True;w.close();w.pool.waitForDone(3000)
