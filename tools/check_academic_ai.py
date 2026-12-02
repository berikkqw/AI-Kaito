"""Live, read-only AI evaluation with synthetic data only; no mail or host actions."""
import os,sys,time,json,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'.deps'),str(ROOT)]
from PySide6.QtCore import QCoreApplication,QObject,Signal
from doai.config import Config
from doai.services.academic_hub import AcademicHub
from doai.services.academic_store import rank_agents
class Bridge(QObject):
    changed=Signal()
app=QCoreApplication([]);b=Bridge();b.config=Config();b.config.language='kk';b.config.active_agent='catalog_codex';b.config.catalog_agents=['codex'];b.key=''
datasets=[
 ('budget',[('Budget Demo',1,3,80),('Premium Demo',8,2,85)],dict(price=8,latency=1,quality=1),'Budget Demo'),
 ('latency',[('Quick Demo',4,.5,80),('Slow Demo',2,8,90)],dict(price=1,latency=8,quality=1),'Quick Demo'),
 ('quality',[('Expert Demo',6,4,98),('Basic Demo',1,1,45)],dict(price=1,latency=1,quality=8),'Expert Demo')]
results=[]
with tempfile.TemporaryDirectory(prefix='academic-ai-') as tmp:
 h=AcademicHub(b,Path(tmp)/'academic.sqlite3');h.uid=h.store.register('Synthetic','synthetic@example.test','Test-password-123','Test-password-123')
 for name,values,weights,expected in datasets:
    rows=[dict(id=i+1,name=n,price=p,latency=l,quality=q,notes='Synthetic test data; not real prices or benchmarks.') for i,(n,p,l,q) in enumerate(values)]
    h.result=rank_agents(rows,weights);start=time.monotonic();h.action('ai',{});deadline=start+135
    while h.busy and time.monotonic()<deadline:app.processEvents();time.sleep(.04)
    if h.busy:h.cancelled.set();h.pool.waitForDone(10000);app.processEvents()
    answer=h.result.get('ai','');row=dict(dataset=name,expected=expected,winner=h.result['rows'][0]['name'],agent=h.result.get('agent',''),elapsed=round(time.monotonic()-start,1),answer=answer,error=h.error,passed=bool(answer and expected.casefold() in answer.casefold() and h.result['rows'][0]['name']==expected));results.append(row)
    print(json.dumps({k:v for k,v in row.items() if k!='answer'},ensure_ascii=False),flush=True)
 h.cancelled.set();h.pool.waitForDone(10000)
out=ROOT/'artifacts/academic';out.mkdir(parents=True,exist_ok=True);(out/'ai-validation.json').write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding='utf-8')
raise SystemExit(0 if all(r['passed'] for r in results) else 1)
