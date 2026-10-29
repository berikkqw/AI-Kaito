"""Deterministic agent event reducer and local SQLite history."""
from __future__ import annotations
import difflib
import json
import re
import sqlite3
import threading
import time
from collections import Counter
from datetime import datetime, timedelta
from pathlib import Path


def redact(value):
    if isinstance(value,dict):
        return {k:('[redacted]' if any(p in k.lower() for p in ('password','api_key','authorization','token','secret')) else redact(v)) for k,v in value.items()}
    if isinstance(value,list):return [redact(v) for v in value]
    if isinstance(value,str):
        value=re.sub(r'(?i)(?:sk-ant-|sk-)[a-z0-9_-]{12,}','[redacted]',value)
        return re.sub(r'(?i)(password|api[_-]?key|secret|bearer)(\s*[:= ]\s*)[^\s,;"\']+',r'\1\2[redacted]',value)
    return value


class SessionStore:
    def __init__(self,path:Path):
        self.path=path
        self.lock=threading.RLock()
        self.snapshots={}
        path.parent.mkdir(parents=True,exist_ok=True)
        with self.connect() as db:
            db.execute('CREATE TABLE IF NOT EXISTS sessions (id TEXT PRIMARY KEY, body TEXT NOT NULL)')
            db.execute('CREATE TABLE IF NOT EXISTS events (id INTEGER PRIMARY KEY, session TEXT, time REAL, kind TEXT, body TEXT)')

    def connect(self):
        return sqlite3.connect(self.path,timeout=5)

    def all(self):
        with self.lock,self.connect() as db:
            return [json.loads(row[0]) for row in db.execute('SELECT body FROM sessions ORDER BY rowid DESC LIMIT 200')]

    def consume(self,event,now=None):
        now=time.time() if now is None else now
        sid=str(event.get('session_id',''))[:200]
        if not sid:return None
        event=redact(event)
        kind=event.get('hook_event_name','')
        with self.lock,self.connect() as db:
            row=db.execute('SELECT body FROM sessions WHERE id=?',(sid,)).fetchone()
            s=json.loads(row[0]) if row else dict(id=sid,project=Path(event.get('cwd','')).name or '—',cwd=event.get('cwd',''),
                agent=event.get('adapter','Claude Code'),started=now,updated=now,active=False,periods=[],step=0,status='idle',
                action='',message='',diff='',file='',added=0,removed=0,files=[],commands=0,permissions=0,questions=0,
                subagents={},seen=[],usage=-1,terminal=event.get('terminal',{}))
            s['updated']=now
            if event.get('terminal'):s['terminal']=event['terminal']
            tool=event.get('tool_name','')
            args=event.get('tool_input',{})
            if not isinstance(args,dict):args={}
            token=event.get('tool_use_id','')
            if kind in ('SessionStart','UserPromptSubmit'):
                if not s['active']:s['active_since']=now
                s.update(active=True,step=0,status='working')
            if kind=='PreToolUse':
                if not s['active']:s['active_since']=now
                s['active']=True;s['status']='working'
                s['action']=str(args.get('description') or args.get('file_path') or args.get('command') or tool)[:1000]
                s['step']=max(s['step'] if s['step']<3 else 0,1 if tool in ('Edit','Write','MultiEdit','NotebookEdit') else 2 if tool in ('Bash','PowerShell') and re.search(r'\b(test|pytest|jest|vitest|ctest|unittest)\b',str(args.get('command',''))) else 0)
                if tool in ('Edit','Write'):
                    path=Path(str(args.get('file_path','')))
                    try:
                        resolved=path.resolve()
                        # Never follow an event into another project or a symlink.
                        if resolved.is_relative_to(Path(s['cwd']).resolve()) and not path.is_symlink() and (not path.exists() or path.stat().st_size<=1024*1024):
                            self.snapshots[(sid,token)]=path.read_text(encoding='utf-8') if path.exists() else ''
                    except (OSError,UnicodeError,ValueError):pass
            if kind=='PostToolUse' and (not token or token not in s['seen']):
                if token:s['seen']=(s['seen']+[token])[-2000:]
                if tool in ('Bash','PowerShell'):s['commands']+=1
                if tool in ('Edit','Write'):
                    file=str(args.get('file_path',''))
                    before=self.snapshots.pop((sid,token),None)
                    after=None
                    if before is not None:
                        try:
                            path=Path(file)
                            if not path.is_symlink() and path.resolve().is_relative_to(Path(s['cwd']).resolve()) and path.stat().st_size<=1024*1024:
                                after=path.read_text(encoding='utf-8')
                        except (OSError,UnicodeError,ValueError):pass
                    if before is None or after is None:
                        before=str(args.get('old_string',''));after=str(args.get('new_string',args.get('content','')))
                        s['diff_scope']='tool_input'
                    else:s['diff_scope']='full_file'
                    diff=list(difflib.unified_diff(before.splitlines(),after.splitlines(),fromfile=file,tofile=file,lineterm=''))
                    added=sum(x.startswith('+') and not x.startswith('+++') for x in diff)
                    removed=sum(x.startswith('-') and not x.startswith('---') for x in diff)
                    s.update(file=file,diff=redact('\n'.join(diff)),added=s['added']+added,removed=s['removed']+removed)
                    if file not in s['files']:s['files'].append(file)
            if kind=='PostToolUseFailure':s.update(status='error',action=str(event.get('error',''))[:1000])
            if kind=='SubagentStart':s['subagents'][str(event.get('agent_id',''))]=dict(type=event.get('agent_type','agent'),active=True)
            if kind=='SubagentStop':s['subagents'].setdefault(str(event.get('agent_id','')),{}).update(active=False)
            if kind in ('Stop','SessionEnd','StopFailure'):
                if s['active']:s['periods'].append([s.get('active_since',now),now])
                s.update(active=False,status='error' if kind=='StopFailure' else 'done',step=3)
                s['message']=str(event.get('last_assistant_message',s['message']))[:20000]
            if kind=='Notification':s['message']=str(event.get('message',''))[:20000]
            if kind=='PermissionAnswered':s['permissions']+=1
            if kind=='QuestionAnswered':s['questions']+=1
            if kind=='StatusLine':
                usage=event.get('rate_limits',{}).get('five_hour',{}).get('used_percentage')
                s['usage']=float(usage) if isinstance(usage,(float,int)) and 0<=usage<=100 else -1
            db.execute('INSERT OR REPLACE INTO sessions(id,body) VALUES(?,?)',(sid,json.dumps(s,ensure_ascii=False)))
            # Metadata is sufficient for statistics; never persist prompts/tool content twice.
            metadata={k:event[k] for k in ('tool_name','hook_event_name','agent_id') if k in event}
            db.execute('INSERT INTO events(session,time,kind,body) VALUES(?,?,?,?)',(sid,now,kind,json.dumps(metadata)))
        return s


def weekly_recap(sessions,now:datetime):
    end=(now-timedelta(days=now.weekday())).replace(hour=0,minute=0,second=0,microsecond=0)
    start=end-timedelta(days=7)
    a,b=start.timestamp(),end.timestamp()
    selected=[s for s in sessions if any(y>a and x<b for x,y in s.get('periods',[]))]
    duration=lambda s:sum(max(0,min(y,b)-max(x,a)) for x,y in s.get('periods',[]))
    days=Counter()
    for s in selected:
        for x,y in s.get('periods',[]):
            cursor=max(a,x);finish=min(b,y)
            while cursor<finish:
                local=datetime.fromtimestamp(cursor,now.tzinfo)
                midnight=(local+timedelta(days=1)).replace(hour=0,minute=0,second=0,microsecond=0).timestamp()
                stop=min(finish,midnight);days[local.strftime('%Y-%m-%d')]+=stop-cursor;cursor=stop
    top=lambda field:Counter(s.get(field,'—') for s in selected).most_common(1)
    return dict(week=start.strftime('%Y-%m-%d'),seconds=round(sum(duration(s) for s in selected)),sessions=len(selected),
        files=len({f for s in selected for f in s.get('files',[])}),lines=sum(s.get('added',0)+s.get('removed',0) for s in selected),
        commands=sum(s.get('commands',0) for s in selected),permissions=sum(s.get('permissions',0) for s in selected),questions=sum(s.get('questions',0) for s in selected),
        topAgent=top('agent')[0][0] if top('agent') else '—',topProject=top('project')[0][0] if top('project') else '—',
        busiestDay=days.most_common(1)[0][0] if days else '—',longestSession=round(max((duration(s) for s in selected),default=0)))
