import os,sys,time
from pathlib import Path
from threading import Event
sys.path[:0]=[str(Path('.deps').resolve()),str(Path('.').resolve())]
os.environ['DOAI_DATA_DIR']=str(Path('.test-data/local-tool-live').resolve())
from doai.ai.ollama_provider import OllamaProvider
from doai.config import Config
p=OllamaProvider(Config(name='Do AI',language='kk',share_personal_context=False))
calls=[]
def tool(name,args):
 calls.append((name,args))
 return [{'title':'Тест жазбасы','text':'Ертең кітап оқу'}] if name=='list_notes' else {'error':'test_no_actions'}
started=time.monotonic()
answer=p.reply('Сақталған жазбаларымды list_notes құралымен қарап, қысқаша қазақша айтып бер.',[],tool,Event())
print('CALLS',calls,flush=True);print('ANSWER',answer,flush=True);print('SECONDS',round(time.monotonic()-started,1),flush=True)
assert calls and calls[0][0]=='list_notes'
assert p.history[-1].get('content')
