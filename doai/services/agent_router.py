"""Retry only before any tool dispatch, and never cross a local vision boundary."""
import copy
import json,urllib.request
from .agent_chat import QuotaReached,CompatibleChat,ClaudeCLI,executable
from ..ai.ollama_provider import OllamaProvider
from ..ai.demo_provider import DemoProvider

RETRYABLE={'rate_error','auth_error','model_error','service_error','local_error','local_unavailable','local_model_missing','agent_login_required','agent_connection_error','agent_not_installed'}

class Unavailable(Exception):pass


def choose_voice_agent(config,key,blocked=()):
    """Read-only readiness check. Unknown remote balances are never invented."""
    rows=list(candidates(config,key,[]))
    active=config.active_agent or config.provider
    rows.sort(key=lambda row:row[0]!=active)
    for identifier,_,_ in rows:
        if identifier in blocked:continue
        if identifier=='ollama':
            try:
                opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
                with opener.open('http://127.0.0.1:11434/api/tags',timeout=.8) as response:
                    models=json.loads(response.read(1024*1024))['models']
                wanted=config.local_model.removesuffix(':latest')
                if not any(m.get('name','').removesuffix(':latest')==wanted for m in models):continue
            except (OSError,ValueError,KeyError,TypeError):continue
        return identifier
    return ''

def checked(provider,call):
    if isinstance(provider,DemoProvider):raise Unavailable('agent_login_required')
    result=call()
    error=getattr(provider,'last_error_type','')
    if error=='rate_error':raise QuotaReached()
    if isinstance(error,str) and error and error!='cancelled':raise Unavailable(error)
    return result

def candidates(config,key,attachments):
    local=copy.deepcopy(config);local.provider='ollama'
    yield 'ollama',lambda:OllamaProvider(local),local
    # Local vision stays local. Cloud adapters are only considered for text.
    if attachments:return
    if key:
        from ..ai.anthropic_provider import AnthropicProvider
        cloud=copy.deepcopy(config);cloud.provider='anthropic'
        yield 'anthropic',lambda:AnthropicProvider(key,cloud),cloud
    try:executable('claude')
    except ValueError:pass
    else:yield 'claude_cli',lambda:ClaudeCLI(copy.deepcopy(config)),config
    import keyring
    for p in config.agent_profiles:
        if p.get('kind')!='compatible':continue
        from urllib.parse import urlparse
        if urlparse(p.get('endpoint','')).hostname not in ('localhost','127.0.0.1','::1'):
            try:present=bool(keyring.get_password('DoAI.Agents',p['id']))
            except Exception:present=False
            if not present:continue
        yield p['id'],lambda p=dict(p):CompatibleChat(p),config
