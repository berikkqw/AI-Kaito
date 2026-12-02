"""Read-only usage adapters inspired by Coucou's MIT-licensed plan integration.

Codex stays responsible for its login. Only initialize and rateLimits/read are
sent; no thread, inference, reset-credit, login, or account mutation RPC exists.
"""
import json
import math
import queue
import subprocess
import threading
import time

def number(value):
    return isinstance(value,(int,float)) and not isinstance(value,bool) and math.isfinite(value)

def window(used,resets,minutes):
    if not number(used) or not 0<=used<=200:return None
    if not number(resets) or resets<=0 or resets>time.time()+400*86400:resets=0
    if not number(minutes) or not 0<minutes<=525600:minutes=0
    return dict(used=min(100,used),remaining=max(0,100-used),resets=int(resets),minutes=int(minutes))

def claude_plan(raw,updated=None):
    windows=[]
    if isinstance(raw,dict):
        for name,minutes in (('five_hour',300),('seven_day',10080)):
            item=raw.get(name)
            if not isinstance(item,dict):continue
            parsed=window(item.get('used_percentage'),item.get('resets_at'),minutes)
            if parsed:windows.append(parsed)
    return dict(id='claude',name='Claude',updated=updated or time.time(),buckets=[dict(id='claude',name='Claude',plan='',windows=windows)] if windows else [])

def codex_plan(raw,updated=None):
    if not isinstance(raw,dict):raise ValueError('quota_unavailable')
    groups=raw.get('rateLimitsByLimitId')
    if not isinstance(groups,dict) or not groups:
        legacy=raw.get('rateLimits');groups={'codex':legacy} if isinstance(legacy,dict) else {}
    buckets=[]
    for key,item in list(groups.items())[:20]:
        if not isinstance(item,dict):continue
        windows=[]
        for name in ('primary','secondary'):
            part=item.get(name)
            if not isinstance(part,dict):continue
            parsed=window(part.get('usedPercent'),part.get('resetsAt'),part.get('windowDurationMins'))
            if parsed:windows.append(parsed)
        if windows:buckets.append(dict(id=str(key)[:80],name=str(item.get('limitName') or key)[:80],plan=str(item.get('planType') or '')[:40],windows=windows))
    buckets.sort(key=lambda row:row['id']!='codex')
    if not buckets:raise ValueError('quota_unavailable')
    return dict(id='codex',name='Codex',updated=updated or time.time(),buckets=buckets)

def read_codex(timeout=15,command=None):
    from .agent_catalog import command_for
    argv=command if command is not None else command_for('codex')
    process=subprocess.Popen([*argv,'app-server'],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,
                             creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    messages=queue.Queue(maxsize=64);done=threading.Event()
    def reader():
        total=0
        try:
            while not done.is_set():
                line=process.stdout.readline(256*1024+1);total+=len(line)
                if not line or len(line)>256*1024 or total>2*1024*1024:break
                try:value=json.loads(line)
                except (ValueError,UnicodeError):continue
                if isinstance(value,dict):
                    try:messages.put(value,timeout=.1)
                    except queue.Full:break
        finally:
            try:messages.put(None,timeout=.1)
            except queue.Full:pass
    worker=threading.Thread(target=reader,daemon=True);worker.start()
    deadline=time.monotonic()+timeout
    def send(value):
        process.stdin.write((json.dumps(value)+'\n').encode());process.stdin.flush()
    def receive(identifier):
        while time.monotonic()<deadline:
            try:message=messages.get(timeout=max(.01,deadline-time.monotonic()))
            except queue.Empty:raise ValueError('quota_timeout')
            if message is None:raise ValueError('quota_unavailable')
            if message.get('id')==identifier:
                if 'error' in message:raise ValueError('codex_signin')
                return message.get('result')
        raise ValueError('quota_timeout')
    try:
        send(dict(id=1,method='initialize',params=dict(clientInfo=dict(name='doai',title='Do AI',version='0.47.0'))))
        receive(1)
        send(dict(method='initialized'))
        send(dict(id=2,method='account/rateLimits/read'))
        return codex_plan(receive(2))
    except (OSError,BrokenPipeError):raise ValueError('quota_unavailable')
    finally:
        done.set()
        if process.stdin:
            try:process.stdin.close()
            except OSError:pass
        if process.poll() is None:process.kill()
        process.wait(timeout=5);worker.join(timeout=1)
        if process.stdout:process.stdout.close()
