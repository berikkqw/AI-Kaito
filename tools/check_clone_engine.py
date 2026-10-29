"""Real offline synthesis/conversion check using only a synthetic reference voice."""
import hashlib,json,os,subprocess,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
runtime=ROOT/'voice-runtime';output=ROOT/'artifacts/voice-013/engine';output.mkdir(parents=True,exist_ok=True)
log=(output/'worker.log').open('w',encoding='utf-8')
process=subprocess.Popen([str(runtime/'python.exe'),'-u',str(runtime/'engine/worker.py'),str(runtime/'models')],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=log,text=True,encoding='utf-8',creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
def request(name,text,language,reference=None):
    data=dict(id=name,text=text,language=language,output=str(output/name))
    if reference:data['reference']=str(reference)
    process.stdin.write(json.dumps(data)+'\n');process.stdin.flush();events=[]
    for line in process.stdout:
        event=json.loads(line);events.append(event)
        if event['type']=='error':raise RuntimeError(event)
        if event['type']=='done':print(json.dumps(dict(name=name,**event)),flush=True);return events
    raise RuntimeError('Worker exited')
try:
    request('reference','Hello, I am a synthetic voice used only to check this speech system. This recording does not belong to a real person.','en')
    reference=output/'reference/000.wav'
    rows=[]
    for language,text in [('kk','Сәлем! Мен сіздің көмекшіңізбін.'),('ru','Привет! Я ваш помощник.'),('en','Hello! I am your assistant.')]:
        events=request('clone-'+language,text,language,reference)
        rows.append(dict(language=language,chunks=len([e for e in events if e['type']=='chunk']),seconds=events[-1]['seconds']))
    (output/'result.json').write_text(json.dumps(dict(offline=True,syntheticReference=True,languages=rows),indent=2))
finally:
    process.terminate();process.wait(timeout=10);log.close()
