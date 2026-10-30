"""User-saved checkpoints. No background screen, app or message monitoring."""
import json
from datetime import datetime
from pathlib import Path
from threading import RLock
from uuid import uuid4
from ..config import data_dir

LOCK=RLock()


class WorkSessions:
    def __init__(self,path=None):self.path=Path(path) if path else data_dir()/'work-checkpoints.json'
    def snapshot(self):
        with LOCK:
            if not self.path.exists():return []
            rows=json.loads(self.path.read_text('utf-8'))
            if not isinstance(rows,list):raise ValueError('checkpoint_invalid')
            return [r for r in rows if isinstance(r,dict) and all(isinstance(r.get(k),str) for k in ('id','title','done','next','created'))][:60]
    def _write(self,rows):
        self.path.parent.mkdir(parents=True,exist_ok=True);tmp=self.path.with_suffix('.tmp')
        tmp.write_text(json.dumps(rows,ensure_ascii=False,indent=2),'utf-8');tmp.replace(self.path)
    def save(self,data):
        values={k:str(data.get(k,'')).strip() for k in ('title','done','next')}
        if not values['title'] or not values['done'] or len(values['title'])>150 or any(len(values[k])>6000 for k in ('done','next')):raise ValueError('checkpoint_invalid')
        row=dict(values,id=str(uuid4()),created=datetime.now().astimezone().isoformat())
        with LOCK:self._write([row]+self.snapshot()[:59])
        return row
    def delete(self,identifier):
        with LOCK:self._write([r for r in self.snapshot() if r['id']!=identifier])
    @staticmethod
    def matches(text):
        return str(text).casefold().strip().rstrip('.?!') in ('кеше қайда тоқтадық','қайда тоқтадық','кеше қай жерде тоқтадық','на чём мы остановились','на чем мы остановились','где мы остановились','where did we leave off','resume my work')
    def recap(self,language='kk',identifier=None):
        rows=self.snapshot();row=next((r for r in rows if r['id']==identifier),None) if identifier else next(iter(rows),None)
        if not row:return {'kk':'Сақталған жұмыс нүктесі жоқ. Жұмыс бөлімінде өзіңіз сақтай аласыз.','ru':'Сохранённых этапов работы нет. Добавьте запись в разделе «Работа».','en':'No saved checkpoint yet. Add one in Work.'}.get(language,'No checkpoint.')
        labels={'kk':('Тоқтаған жеріміз','Келесі қадам'),'ru':('Где остановились','Следующий шаг'),'en':('Where we left off','Next step')}.get(language,('Where we left off','Next step'))
        return f"{row['title']} · {row['created'][:10]}\n{labels[0]}: {row['done']}\n{labels[1]}: {row['next'] or '—'}"
