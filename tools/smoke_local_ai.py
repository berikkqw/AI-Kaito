import os,sys,time
from pathlib import Path
from threading import Event
sys.path[:0]=[str(Path('.deps').resolve()),str(Path('.').resolve())]
os.environ['DOAI_DATA_DIR']=str(Path('.test-data/local-ai-live').resolve())
from doai.ai.ollama_provider import OllamaProvider
from doai.config import Config
p=OllamaProvider(Config(name='Do AI',language='kk',share_personal_context=False))
print(p.check(),flush=True)
started=time.monotonic()
answer=p.reply('Сәлем! Өзіңді қазақ тілінде бір сөйлеммен таныстыр. Ешбір құрал қолданба.',[],lambda name,args:{'error':'test_no_actions'},Event())
print('ANSWER:',answer,flush=True)
print('SECONDS:',round(time.monotonic()-started,1),flush=True)
assert p.history and p.history[-1].get('content'), 'Local inference failed'
