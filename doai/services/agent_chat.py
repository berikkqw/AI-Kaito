"""Explicitly configured chat adapters; quota handoff never replays tool side effects."""
import json,os,shutil,subprocess,time
from pathlib import Path
from urllib.parse import urlparse
import urllib.request,urllib.error


class QuotaReached(Exception):pass


def chat_prompt(config,voice=False):
    """Text adapters share the same explicit-memory and personality boundary."""
    from ..ai.prompts import system_prompt
    return system_prompt(config,voice=voice) + ('\nThis adapter has no computer tools. '
        'Never claim to have performed an action or saved memory. '
        'The app handles explicit memory commands locally. Preserve proper names such as YouTube.')


def endpoint(value):
    parsed=urlparse(value)
    if not parsed.hostname or parsed.username or parsed.password or (parsed.scheme!='https' and not (parsed.scheme=='http' and parsed.hostname in ('127.0.0.1','localhost','::1'))):
        raise ValueError('invalid_settings')
    return value.rstrip('/')


def executable(value):
    found=shutil.which(value) if not Path(value).is_absolute() else value
    if not found or not Path(found).is_file() or Path(found).suffix.lower() not in ('.exe','.com'):
        raise ValueError('agent_not_installed')
    return str(Path(found).resolve())


def launch(value):
    # User-selected native programs only; never shell commands, batch files or scripts.
    return subprocess.Popen([executable(value)],creationflags=getattr(subprocess,'CREATE_NEW_CONSOLE',0)).pid


class ClaudeCLI:
    def __init__(self,config):
        from ..config import Config
        self.config=config or Config();self.history=[]
    def clear(self):self.history.clear()
    def reply(self,message,attachments,dispatch,cancelled):
        if cancelled.is_set():raise InterruptedError()
        if attachments:raise ValueError('agent_text_only')
        from ..config import data_dir
        workspace=data_dir()/'agent-chat';workspace.mkdir(exist_ok=True)
        prompt=chat_prompt(self.config,voice=getattr(self,'voice_reply',False))+'\nConversation:\n'+json.dumps(self.history[-12:]+[{'role':'user','content':message}],ensure_ascii=False)
        # Safe mode preserves subscription authentication; bare mode does not.
        args=[executable('claude'),'-p','--output-format','json','--tools','','--disallowedTools','*','--safe-mode','--settings','{"disableAllHooks":true}','--strict-mcp-config','--mcp-config','{}','--no-session-persistence']
        process=subprocess.Popen(args,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,cwd=workspace,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        started=time.monotonic();payload=prompt.encode()
        while True:
            try:out,_=process.communicate(input=payload,timeout=.15);break
            except subprocess.TimeoutExpired:
                payload=None
                if cancelled.is_set() or time.monotonic()-started>120:
                    process.kill();process.communicate();raise InterruptedError()
        try:result=json.loads(out)
        except (ValueError,UnicodeError):raise ValueError('agent_login_required')
        if result.get('is_error'):
            code=str(result.get('result','')).lower()
            if any(word in code for word in ('rate limit','usage limit','quota','hit your limit')):raise QuotaReached()
            raise ValueError('agent_login_required')
        answer=str(result.get('result',''))
        if not answer:raise ValueError('service_error')
        self.history.extend([{'role':'user','content':message},{'role':'assistant','content':answer}]);return answer


class CompatibleChat:
    """Text-only /chat/completions. Keys stay in the OS credential store."""
    def __init__(self,profile,config=None):
        from ..config import Config
        self.profile=dict(profile);self.history=[];self.config=config or Config(share_personal_context=False)
    def clear(self):self.history.clear()
    def reply(self,message,attachments,dispatch,cancelled):
        if attachments:raise ValueError('agent_text_only')
        if cancelled.is_set():raise InterruptedError()
        import keyring
        key=keyring.get_password('DoAI.Agents',self.profile['id']) or ''
        rows=self.history[-12:]+[{'role':'user','content':message}]
        messages=[{'role':'system','content':chat_prompt(self.config,voice=getattr(self,'voice_reply',False))}]+rows
        req=urllib.request.Request(endpoint(self.profile['endpoint'])+'/chat/completions',data=json.dumps({'model':self.profile['model'],'messages':messages,'max_tokens':2048}).encode(),headers={'Content-Type':'application/json',**({'Authorization':'Bearer '+key} if key else {})})
        class NoRedirect(urllib.request.HTTPRedirectHandler):
            def redirect_request(self,*args,**kwargs):return None
        try:
            with urllib.request.build_opener(NoRedirect()).open(req,timeout=45) as response:raw=response.read(2*1024*1024+1)
        except urllib.error.HTTPError as error:
            if error.code==429:raise QuotaReached()
            raise ValueError('agent_connection_error')
        except OSError:raise ValueError('agent_connection_error')
        if cancelled.is_set():raise InterruptedError()
        if len(raw)>2*1024*1024:raise ValueError('service_error')
        try:answer=json.loads(raw)['choices'][0]['message']['content']
        except (ValueError,KeyError,IndexError,TypeError):raise ValueError('service_error')
        if not isinstance(answer,str):raise ValueError('service_error')
        self.history=rows+[{'role':'assistant','content':answer}];return answer
