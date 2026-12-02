import os,sys,time
from pathlib import Path
from threading import Event,Timer
sys.path[:0]=[str(Path('.deps').resolve()),str(Path('.').resolve())]
os.environ['DOAI_DATA_DIR']=str(Path('.test-data/local-cancel-live').resolve())
from doai.ai.ollama_provider import OllamaProvider
from doai.config import Config
p=OllamaProvider(Config(language='en',share_personal_context=False))
cancelled=Event();timer=Timer(0.5,cancelled.set);timer.start();started=time.monotonic()
answer=p.reply('Write a long detailed story about space in 100 paragraphs. Do not use tools.',[],lambda *a:None,cancelled)
elapsed=time.monotonic()-started
print('Cancellation:',answer,'seconds',round(elapsed,2))
assert elapsed < 5 and not p.history and cancelled.is_set()
