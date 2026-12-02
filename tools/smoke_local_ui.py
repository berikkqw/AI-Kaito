import os,sys,time
from pathlib import Path
sys.path[:0]=[str(Path('.deps').resolve()),str(Path('.').resolve())]
os.environ['DOAI_DATA_DIR']=str(Path('.test-data/free-app-live').resolve())
from PySide6.QtWidgets import QApplication
from PySide6.QtTest import QTest
from doai.app import Window
from doai.ai.ollama_provider import OllamaProvider
app=QApplication([]);w=Window(app,integration=False)
w.config.name='Do AI';w.config.language='kk';w.config.share_personal_context=False;w.apply_config();w.rebuild_provider();w.modal_open=True;w.show();w.collapse();QTest.qWait(300)
w.pill.input.setPlainText('2+2 нешеге тең? Қазақша қысқа жауап бер. Құрал қолданба.');started=time.monotonic();w.submit()
while w.busy and time.monotonic()-started<90:QTest.qWait(50)
assert not w.busy,'Chat did not complete'
assert isinstance(w.provider,OllamaProvider)
answer=w.card.content.text();print('UI ANSWER:',answer,flush=True);print('TIME:',round(time.monotonic()-started,1),flush=True)
assert '4' in answer and 'Demo' not in answer
QTest.qWait(500);w.grab().save('artifacts/DoAI-Free-Chat.png');w.closing=True;w.close();w.pool.waitForDone(3000)
