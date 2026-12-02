"""Local project workspaces, deterministic agent preferences and reviewed file plans."""
import json,re,uuid,threading
from pathlib import Path
from copy import deepcopy
from ..config import data_dir

class ProjectStore:
    def __init__(self,path=None):
        self.path=Path(path or data_dir()/'projects.json');self.lock=threading.RLock()
        try:self.data=json.loads(self.path.read_text(encoding='utf-8'))
        except (OSError,ValueError):self.data={'current':'','auto':False,'routes':{},'projects':[]}
        if not isinstance(self.data,dict) or not isinstance(self.data.get('projects'),list):raise ValueError('invalid_projects')
    def save(self):
        with self.lock:
            self.path.parent.mkdir(parents=True,exist_ok=True);tmp=self.path.with_suffix('.tmp');tmp.write_text(json.dumps(self.data,ensure_ascii=False,indent=2),encoding='utf-8');tmp.replace(self.path)
    def snapshot(self):return deepcopy(self.data)
    def selected(self):return next((r for r in self.data['projects'] if r['id']==self.data.get('current')),None)
    def create(self,name,folder=''):
        name=str(name).strip()[:80]
        if not name or len(self.data['projects'])>=50:raise ValueError('invalid_settings')
        if str(folder).startswith('file:'):
            from PySide6.QtCore import QUrl
            folder=QUrl(folder).toLocalFile()
        if folder and not Path(folder).is_dir():raise ValueError('invalid_settings')
        row=dict(id=uuid.uuid4().hex,name=name,folder=str(Path(folder).resolve()) if folder else '',memory='',tasks='',chats=[])
        self.data['projects'].append(row);self.data['current']=row['id'];self.save();return row
    def update(self,fields):
        row=self.selected()
        if row is None:return
        for key in ('memory','tasks'):
            if key in fields:row[key]=str(fields[key])[:12000]
        chat=fields.get('chat')
        if chat and chat not in row['chats']:row['chats']=(row['chats']+[str(chat)])[-50:]
        self.save()

def category(text,mode='general',attachments=False):
    if attachments:return 'vision'
    if re.search(r'\b(code|python|javascript|bug|sql|код|бағдарлама|ошибка)\b',text,re.I):return 'code'
    if mode=='study' or re.search(r'\b(сабақ|есеп|үй тапсырма|урок|учеб|homework|lesson)\b',text,re.I):return 'study'
    return 'writing'

def preferred_agent(store,text,mode,available,active,attachments=False):
    kind=category(text,mode,attachments);requested=store.data.get('routes',{}).get(kind)
    if requested in available:return requested
    order={'code':['catalog_codex','claude_cli','anthropic','ollama'],'study':['anthropic','claude_cli','catalog_codex','ollama'],'writing':[active,'claude_cli','catalog_codex','ollama'],'vision':['ollama','anthropic']}[kind]
    return next((v for v in order if v in available),active)

GROUPS={'Images':{'.jpg','.jpeg','.png','.gif','.webp','.svg'},'Documents':{'.pdf','.docx','.doc','.txt','.md','.xlsx','.pptx','.csv'},'Audio':{'.mp3','.wav','.flac','.m4a'},'Video':{'.mp4','.mkv','.mov','.webm'},'Archives':{'.zip','.rar','.7z'}}
def organize_plan(folder):
    from ..platform_win import editable_path
    root=editable_path(str(folder))
    if not root.is_dir():raise ValueError('invalid_settings')
    rows=[]
    for source in sorted(root.iterdir()):
        if len(rows)>=100:break
        if not source.is_file() or source.is_symlink() or source.name.startswith('.') or source.suffix.lower() in ('.lnk','.url','.exe','.ini','.dll'):continue
        group=next((name for name,ext in GROUPS.items() if source.suffix.lower() in ext),None)
        if not group:continue
        destination=root/group/source.name
        if (root/group).is_symlink() or destination.exists():continue
        stat=source.stat();rows.append(dict(source=str(source),destination=str(destination),size=stat.st_size,mtime=stat.st_mtime_ns))
    return rows

def execute_plan(rows,approve,cancelled):
    from .. import platform_win
    from .action_history import record_action
    done=[]
    for row in rows:
        if cancelled.is_set():break
        source=Path(row['source']);destination=Path(row['destination'])
        stat=source.stat()
        if stat.st_size!=row['size'] or stat.st_mtime_ns!=row['mtime'] or destination.exists():raise ValueError('file_changed')
        if not destination.parent.exists():
            args={'path':str(destination.parent)}
            if not approve('create_folder',args) or cancelled.is_set():break
            record_action('create_folder',args,lambda:platform_win.create_folder(**args))
        args={'source':str(source),'destination':str(destination)}
        if not approve('move_file',args) or cancelled.is_set():break
        record_action('move_file',args,lambda:platform_win.move_file(**args));done.append(str(destination))
    return done
