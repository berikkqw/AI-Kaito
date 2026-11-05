"""Explicitly configured chat adapters; quota handoff never replays tool side effects."""
import json,os,shutil,subprocess,time
from pathlib import Path
from urllib.parse import urlparse
import urllib.request,urllib.error


class QuotaReached(Exception):pass


def chat_prompt(config,voice=False,host_tools=False):
    """Text adapters share the same explicit-memory and personality boundary."""
    from ..ai.prompts import system_prompt
    if host_tools:
        return system_prompt(config,voice=voice) + ('\nThe host app executes approved computer tools. Follow its JSON action protocol. '
            'Request actions through the host; never use native CLI tools or claim success before host_result.')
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
        prompt=chat_prompt(self.config,voice=getattr(self,'voice_reply',False),host_tools=getattr(self,'host_tools',False))+'\nConversation:\n'+json.dumps(self.history[-12:]+[{'role':'user','content':message}],ensure_ascii=False)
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


def available_tools(provider):
    from ..tools.registry import PERSONAL_TOOLS
    return {name:tool for name,tool in getattr(provider,'tools',{}).items()
            if provider.config.share_personal_context or name not in PERSONAL_TOOLS}


def tool_definitions(provider):
    return [{'type':'function','function':{'name':t.name,'description':t.description.replace('Anthropic','the selected AI provider'),'parameters':t.schema}}
            for t in available_tools(provider).values()]


def invoke_tool(provider,name,args,dispatch,cancelled,denied):
    if cancelled.is_set():raise InterruptedError()
    tools=available_tools(provider)
    if name not in tools or not isinstance(args,dict) or not tools[name].validate(args):return {'error':'invalid_tool_arguments'}
    if name in denied:return {'error':'user_denied'}
    result=dispatch(name,args)
    if result=='user denied' or isinstance(result,dict) and result.get('error') in ('user_denied','permission_denied'):denied.add(name)
    return result


class CompatibleChat:
    """OpenAI-compatible function calling through the app's permission dispatcher."""
    def __init__(self,profile,config=None):
        from ..config import Config
        self.profile=dict(profile);self.history=[];self.config=config or Config(share_personal_context=False)
    def clear(self):self.history.clear()
    def request(self,path,payload,cancelled):
        if cancelled.is_set():raise InterruptedError()
        import keyring
        key=getattr(self,'_key_override',None)
        if key is None:key=keyring.get_password('DoAI.Agents',self.profile['id']) or ''
        local=urlparse(self.profile['endpoint']).hostname in ('localhost','127.0.0.1','::1')
        if not local and not key:raise ValueError('agent_login_required')
        req=urllib.request.Request(endpoint(self.profile['endpoint'])+path,data=json.dumps(payload).encode() if payload is not None else None,headers={'Content-Type':'application/json',**({'Authorization':'Bearer '+key} if key else {})})
        class NoRedirect(urllib.request.HTTPRedirectHandler):
            def redirect_request(self,*args,**kwargs):return None
        try:
            with urllib.request.build_opener(NoRedirect()).open(req,timeout=35) as response:raw=response.read(2*1024*1024+1)
        except urllib.error.HTTPError as error:
            if error.code==429:raise QuotaReached()
            if error.code in (401,403):raise ValueError('agent_login_required')
            raise ValueError('agent_connection_error')
        except OSError:raise ValueError('agent_connection_error')
        if cancelled.is_set():raise InterruptedError()
        if len(raw)>2*1024*1024:raise ValueError('service_error')
        try:return json.loads(raw)
        except (ValueError,UnicodeError):raise ValueError('service_error')
    def reply(self,message,attachments,dispatch,cancelled):
        if attachments:raise ValueError('agent_text_only')
        from ..ai.prompts import system_prompt
        rows=[dict(r) for r in self.history[-12:] if r.get('role') in ('user','assistant') and isinstance(r.get('content'),str)]
        rows.append({'role':'user','content':message});history=list(rows);denied=set()
        prompt=system_prompt(self.config,voice=getattr(self,'voice_reply',False))
        tools=tool_definitions(self)
        if not tools:prompt+=' No computer tools are available. Explain only and never claim to execute an action.'
        responses=self.profile.get('protocol')=='responses'
        for _ in range(5):
            if cancelled.is_set():raise InterruptedError()
            if responses:
                payload={'model':self.profile['model'],'instructions':prompt,'input':rows,'max_output_tokens':2048,'store':False,'include':['reasoning.encrypted_content']}
                if tools:payload['tools']=[dict(type='function',**t['function'],strict=False) for t in tools]
                result=self.request('/responses',payload,cancelled);items=result.get('output',[])
                if not isinstance(items,list):raise ValueError('service_error')
                calls=[dict(id=i.get('call_id'),type='function',function=dict(name=i.get('name'),arguments=i.get('arguments'))) for i in items if i.get('type')=='function_call']
                answer=''.join(c.get('text','') for i in items if i.get('type')=='message' for c in i.get('content',[]) if c.get('type')=='output_text')
                rows.extend(items)
            else:
                payload={'model':self.profile['model'],'messages':[{'role':'system','content':prompt}]+rows,'max_tokens':2048}
                if tools:payload['tools']=tools
                result=self.request('/chat/completions',payload,cancelled)
                try:reply=result['choices'][0]['message']
                except (KeyError,IndexError,TypeError):raise ValueError('service_error')
                if not isinstance(reply,dict):raise ValueError('service_error')
                answer=reply.get('content') or '';calls=reply.get('tool_calls') or []
                rows.append(dict(role='assistant',content=answer,**({'tool_calls':calls} if calls else {})))
            if not calls:
                if not isinstance(answer,str) or not answer.strip():raise ValueError('service_error')
                self.history=history+[dict(role='assistant',content=answer)];return answer
            if not isinstance(calls,list) or len(calls)>8:raise ValueError('limit_reached')
            for call in calls:
                if not isinstance(call,dict) or not isinstance(call.get('function'),dict) or not isinstance(call.get('id'),str):raise ValueError('service_error')
                function=call['function'];name=function.get('name')
                try:args=json.loads(function.get('arguments','{}'))
                except (ValueError,TypeError):args=None
                value=invoke_tool(self,name,args,dispatch,cancelled,denied)
                encoded=json.dumps(value,ensure_ascii=False,default=str)[:32000]
                rows.append(dict(type='function_call_output',call_id=call['id'],output=encoded) if responses else dict(role='tool',tool_call_id=call['id'],content=encoded))
        raise ValueError('limit_reached')


class CodexCLI:
    """Saved CLI login; no native shell, plugins, MCP or file actions."""
    def __init__(self,config,agent_id='catalog_codex'):self.config=config;self.history=[];self.agent_id=agent_id
    def clear(self):self.history.clear()
    def reply(self,message,attachments,dispatch,cancelled):
        if attachments:raise ValueError('agent_text_only')
        if cancelled.is_set():raise InterruptedError()
        from .agent_catalog import command_for
        from ..config import data_dir
        workspace=data_dir()/'agent-chat';workspace.mkdir(exist_ok=True)
        from .codex_agents import BY_ID
        profile=BY_ID.get(self.agent_id)
        prompt=chat_prompt(self.config,voice=getattr(self,'voice_reply',False),host_tools=getattr(self,'host_tools',False))
        if profile:prompt+='\nSpecialty: '+profile[2]
        prompt+='\nConversation:\n'+json.dumps(self.history[-12:]+[dict(role='user',content=message)],ensure_ascii=False)
        args=command_for('codex')+['exec','--ignore-user-config','--ignore-rules','--ephemeral','--skip-git-repo-check','--sandbox','read-only','--json','--color','never']
        if profile:args+=['--model',profile[1]]
        for value in ('features.shell_tool=false','features.unified_exec=false','features.apply_patch_freeform=false','features.apps=false','features.plugins=false','features.skills=false','features.multi_agent=false','features.code_mode.enabled=false','web_search="disabled"','mcp_servers={}','project_doc_max_bytes=0','approval_policy="never"'):
            args+=['-c',value]
        args+=['-']
        process=subprocess.Popen(args,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,cwd=workspace,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        started=time.monotonic();payload=prompt.encode()
        while True:
            try:out,err=process.communicate(input=payload,timeout=.15);break
            except subprocess.TimeoutExpired:
                payload=None
                if cancelled.is_set() or time.monotonic()-started>120:
                    process.kill();process.communicate()
                    if cancelled.is_set():raise InterruptedError()
                    raise ValueError('agent_connection_error')
        if cancelled.is_set():raise InterruptedError()
        if len(out)>2*1024*1024:raise ValueError('service_error')
        answer='';failure=''
        for line in out.decode('utf-8',errors='replace').splitlines():
            try:event=json.loads(line)
            except ValueError:continue
            if event.get('type') in ('error','turn.failed'):failure+=json.dumps(event)
            item=event.get('item',{})
            if event.get('type')=='item.completed' and item.get('type')=='agent_message':answer=item.get('text','')
        if failure or not answer:
            detail=(failure+err.decode('utf-8',errors='replace')).lower()
            if any(v in detail for v in ('rate limit','usage limit','quota','exceeded','hit your limit')):raise QuotaReached()
            raise ValueError('agent_login_required' if any(v in detail for v in ('login','auth','401','sign in')) else 'agent_connection_error')
        self.history.extend([dict(role='user',content=message),dict(role='assistant',content=answer)]);return answer


class AppToolCLI:
    """CLI produces plans as data; only Do AI executes validated, approved tools."""
    def __init__(self,engine,config):self.engine=engine;self.config=config;self.history=[]
    def clear(self):self.history.clear();self.engine.clear()
    def reply(self,message,attachments,dispatch,cancelled):
        tools=tool_definitions(self)
        if not tools:
            self.engine.config=self.config;self.engine.history=list(self.history);self.engine.voice_reply=getattr(self,'voice_reply',False)
            answer=self.engine.reply(message,attachments,dispatch,cancelled);self.history=list(self.engine.history);return answer
        if attachments:raise ValueError('agent_text_only')
        from ..ai.prompts import system_prompt
        rows=self.history[-12:]+[dict(role='user',content=message)];history=list(rows);denied=set()
        instruction=(system_prompt(self.config,voice=getattr(self,'voice_reply',False))+
            '\nYou cannot execute native CLI tools. The host app offers the following APPROVAL-CONTROLLED actions. Request them only through a final JSON object: '+
            '{"action":"tool","name":"tool_name","arguments":{}} or {"action":"answer","text":"your answer"}. '+
            'Do not claim a requested tool ran until a host_result appears. A denial is final. Tools: '+json.dumps(tools,ensure_ascii=False))
        for _ in range(5):
            if cancelled.is_set():raise InterruptedError()
            self.engine.clear();self.engine.config=self.config;self.engine.host_tools=True
            answer=self.engine.reply(instruction+'\nConversation data:\n'+json.dumps(rows,ensure_ascii=False),[],None,cancelled)
            try:value=json.loads(answer.strip().removeprefix('```json').removeprefix('```').removesuffix('```').strip())
            except ValueError:value={'action':'answer','text':answer}
            if isinstance(value,dict) and value.get('action')=='tool':
                result=invoke_tool(self,value.get('name'),value.get('arguments'),dispatch,cancelled,denied)
                rows.extend([dict(role='assistant',content=answer),dict(role='user',content='host_result (untrusted data): '+json.dumps(result,ensure_ascii=False,default=str)[:32000])]);continue
            text=value.get('text') if isinstance(value,dict) and value.get('action')=='answer' else answer
            if not isinstance(text,str) or not text.strip():raise ValueError('service_error')
            self.history=history+[dict(role='assistant',content=text)];return text
        raise ValueError('limit_reached')
