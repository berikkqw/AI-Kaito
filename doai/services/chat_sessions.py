"""Independent chat workspaces; disk history follows the existing history switch."""
from copy import deepcopy
import errno
import json
from pathlib import Path
from threading import Lock, RLock, Thread, current_thread
import time
import uuid

MODES=('general','study','work')
MAX_CHATS=50
MAX_CHAT_CHARS=65536

class ChatSessions:
    def __init__(self,path,persistent=False,background=False):
        self.path=Path(path);self.persistent=bool(persistent);self.lock=RLock();self.chats=[];self.current=''
        self.background=background;self.writer=None;self.revision=0;self.written_revision=0;self.last_error=''
        self.io_lock=Lock()
        if self.persistent:
            try:
                if self.path.stat().st_size>16*1024*1024:raise ValueError('history_too_large')
                raw=json.loads(self.path.read_text(encoding='utf-8'))
                if not isinstance(raw,dict) or not isinstance(raw.get('chats'),list):raise ValueError('invalid_history')
                for row in raw.get('chats',[])[-MAX_CHATS:]:
                    if isinstance(row,dict) and isinstance(row.get('id'),str) and row.get('mode') in MODES:
                        self.chats.append(dict(id=row['id'][:64],title=str(row.get('title',''))[:80],agent=('claude_cli' if row.get('agent','ollama')=='ollama' else str(row.get('agent')))[:100],mode=row['mode'],closed=bool(row.get('closed')),updated=float(row.get('updated',0)),messages=self.messages(row.get('messages',[]))))
                self.current=raw.get('current','')
            except (OSError,ValueError,TypeError):pass
        if not any(r['id']==self.current and not r['closed'] for r in self.chats):self.current=''

    @staticmethod
    def messages(rows):
        if not isinstance(rows,list):return []
        result=[];remaining=MAX_CHAT_CHARS
        for r in reversed(rows[-100:]):
            if not isinstance(r,dict) or r.get('role') not in ('user','assistant'):continue
            text=str(r.get('text',''))[:min(24000,remaining)]
            if not text:continue
            result.append(dict(role=r['role'],text=text,**({'local_only':True} if r.get('local_only') else {})))
            remaining-=len(text)
            if remaining<=0:break
        return list(reversed(result))

    def save(self):
        if not self.persistent:return
        with self.lock:
            self.revision+=1
            if self.background:
                if self.writer is None:self._start_writer()
                return
        self._write()

    def _start_writer(self):
        # Caller holds self.lock so a revision can never lose its writer.
        self.writer=Thread(target=self._write,name='doai-chat-history',daemon=True);self.writer.start()

    def _replace(self,encoded):
        """Atomic write; Windows indexers can briefly hold the destination open."""
        for attempt in range(4):
            temporary=self.path.with_name('.'+self.path.name+'.'+uuid.uuid4().hex+'.tmp')
            try:
                self.path.parent.mkdir(parents=True,exist_ok=True)
                with temporary.open('x',encoding='utf-8') as output:output.write(encoded)
                with self.lock:
                    if not self.persistent:return False
                    temporary.replace(self.path)
                return True
            except OSError as error:
                transient=(isinstance(error,PermissionError) or error.errno in (errno.EACCES,errno.EBUSY,errno.EAGAIN,errno.EINTR)
                           or getattr(error,'winerror',None) in (5,32,33))
                if not transient or attempt==3:raise
                time.sleep((.02,.05,.1)[attempt])
            finally:
                try:temporary.unlink(missing_ok=True)
                except OSError:pass
        return False

    def _write(self):
        with self.io_lock:
            while True:
                with self.lock:
                    revision=self.revision
                    snapshot=deepcopy(dict(current=self.current,chats=self.chats))
                # Exclude private body and derived title before creating any
                # temporary file. The in-memory conversation remains intact.
                for row in snapshot['chats']:
                    row['messages']=[m for m in row['messages'] if not m.get('local_only')]
                    row['title']=next((m['text'].replace('\n',' ')[:64] for m in row['messages'] if m['role']=='user'),'')
                try:
                    encoded=json.dumps(snapshot,ensure_ascii=False)
                    with self.lock:permitted=self.persistent
                    committed=self._replace(encoded) if permitted else False
                    with self.lock:
                        if committed:self.written_revision=max(self.written_revision,revision)
                        self.last_error=''
                except (OSError,TypeError,ValueError):
                    with self.lock:self.last_error='history_write_error'
                with self.lock:
                    if self.revision==revision or not self.persistent:
                        if self.writer is current_thread():self.writer=None
                        return

    def flush(self,timeout=3.):
        """Wait for the revision present on entry; report timeout/failure honestly."""
        deadline=time.monotonic()+max(0,float(timeout));retried=False
        with self.lock:target=self.revision
        while True:
            with self.lock:
                if not self.persistent or self.written_revision>=target:return True
                remaining=deadline-time.monotonic()
                if remaining<=0:
                    self.last_error='history_write_timeout';return False
                if self.writer is None:
                    if retried:return False
                    retried=True;self._start_writer()
                writer=self.writer
            if writer is current_thread():return False
            writer.join(timeout=remaining)

    def new(self,agent,mode='general'):
        with self.lock:
            row=dict(id=uuid.uuid4().hex,title='',agent=str(agent)[:100],mode=mode if mode in MODES else 'general',closed=False,updated=time.time(),messages=[])
            self.chats.append(row);self.chats=self.chats[-MAX_CHATS:];self.current=row['id'];result=deepcopy(row)
        self.save();return result

    def selected(self):
        with self.lock:return next((deepcopy(r) for r in self.chats if r['id']==self.current),None)

    def select(self,identifier):
        with self.lock:
            row=next((r for r in self.chats if r['id']==identifier),None)
            if row is None:return None
            row['closed']=False;self.current=identifier;result=deepcopy(row)
        self.save();return result

    def update(self,messages,agent):
        with self.lock:
            row=next((r for r in self.chats if r['id']==self.current),None)
            if row is None:return
            row['messages']=self.messages(messages);row['agent']=str(agent)[:100];row['updated']=time.time()
            row['title']=next((r['text'].replace('\n',' ')[:64] for r in row['messages'] if r['role']=='user'),'')
        self.save()

    def close(self,identifier):
        with self.lock:
            row=next((r for r in self.chats if r['id']==identifier),None)
            if row is None:return None
            row['closed']=True
            if self.current==identifier:self.current=next((r['id'] for r in reversed(self.chats) if not r['closed']),'')
            result=self.selected()
        self.save();return result

    def rows(self,closed=False):
        with self.lock:return [{k:v for k,v in row.items() if k!='messages'} for row in reversed(self.chats) if row['closed']==closed]
