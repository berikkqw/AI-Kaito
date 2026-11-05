"""Preview/confirm hook edits; ownership is exact command identity, never fuzzy text."""
from __future__ import annotations
import copy
import difflib
import hashlib
import json
import time
from dataclasses import dataclass
from pathlib import Path

EVENTS=('SessionStart','SessionEnd','UserPromptSubmit','PreToolUse','PostToolUse','PostToolUseFailure','PermissionRequest','Notification','Stop','StopFailure','SubagentStart','SubagentStop')
MARKER='--doai-owned-hook-v1'


def merge(settings,command,install=True,args=()):
    updated=copy.deepcopy(settings)
    hooks=updated.get('hooks',{})
    if not isinstance(hooks,dict):raise ValueError('invalid_hooks')
    for event in EVENTS:
        entries=hooks.get(event,[])
        if not isinstance(entries,list):raise ValueError('invalid_hooks')
        kept=[]
        for group in entries:
            row=copy.deepcopy(group)
            row['hooks']=[h for h in row.get('hooks',[]) if not (h.get('type')=='command' and h.get('command')==command and h.get('args',[])==list(args))]
            if row['hooks']:kept.append(row)
        if install:
            row={'hooks':[{'type':'command','command':command,'timeout':65 if event in ('PermissionRequest','PreToolUse') else 2}]}
            if args:row['hooks'][0]['args']=list(args)
            if event in ('PreToolUse','PostToolUse','PostToolUseFailure','PermissionRequest'):row['matcher']='*'
            kept.append(row)
        if kept:hooks[event]=kept
        else:hooks.pop(event,None)
    if hooks:updated['hooks']=hooks
    else:updated.pop('hooks',None)
    # Never replace an existing status line: the user can explicitly compose it.
    # Forward slashes and double quotes work with the documented Windows status-line shell.
    status_command=' '.join('"'+part.replace('\\','/').replace('"','')+'"' for part in [command,*args,'--statusline'])
    if install and 'statusLine' not in updated:
        updated['statusLine']={'type':'command','command':status_command}
    if not install and updated.get('statusLine',{}).get('command')==status_command:
        updated.pop('statusLine')
    return updated


@dataclass
class HookPlan:
    path:Path
    original:bytes
    replacement:bytes
    diff:str

    def apply(self):
        current=self.path.read_bytes() if self.path.exists() else b''
        if current!=self.original:raise ValueError('hooks_conflict')
        self.path.parent.mkdir(parents=True,exist_ok=True)
        if self.path.exists():
            self.path.with_name(self.path.name+f'.doai-backup-{time.time_ns()}').write_bytes(current)
        temporary=self.path.with_name(self.path.name+'.doai-tmp')
        temporary.write_bytes(self.replacement)
        temporary.replace(self.path)


def plan(path:Path,command:str,install=True,args=()):
    original=path.read_bytes() if path.exists() else b''
    settings=json.loads(original.decode('utf-8-sig')) if original else {}
    if not isinstance(settings,dict):raise ValueError('invalid_settings')
    replacement=(json.dumps(merge(settings,command,install,args),ensure_ascii=False,indent=2)+'\n').encode('utf-8')
    diff='\n'.join(difflib.unified_diff(original.decode('utf-8-sig').splitlines(),replacement.decode('utf-8').splitlines(),fromfile=str(path),tofile=str(path)+' (Do AI)',lineterm=''))
    return HookPlan(path,original,replacement,diff)
