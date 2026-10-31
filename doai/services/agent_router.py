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
    active=config.active_agent or config.provider
    # Do not enumerate keyring entries or locate other CLIs before checking an
    # already selected agent. Each candidate is resolved only when reached.
    for identifier,_,_ in candidates(config,key,[],preferred=active,blocked=blocked):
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

def candidates(config,key,attachments,*,preferred='',blocked=()):
    rows=[('ollama',None)]
    # Local vision stays local. Cloud adapters are only considered for text.
    if not attachments:
        rows += [('anthropic',None),('claude_cli',None)]
        rows += [(p['id'],p) for p in config.agent_profiles if p.get('kind')=='compatible']
    if preferred:rows.sort(key=lambda row:row[0]!=preferred)
    for identifier,p in rows:
        if identifier in blocked:continue
        if p is not None:
            from urllib.parse import urlparse
            if urlparse(p.get('endpoint','')).hostname not in ('localhost','127.0.0.1','::1'):
                import keyring
                try:present=bool(keyring.get_password('DoAI.Agents',identifier))
                except Exception:present=False
                if not present:continue
            yield identifier,lambda p=dict(p):CompatibleChat(p),config
        elif identifier=='ollama':
            local=copy.deepcopy(config);local.provider='ollama'
            yield identifier,lambda:OllamaProvider(local),local
        elif identifier=='anthropic':
            if not key:continue
            from ..ai.anthropic_provider import AnthropicProvider
            cloud=copy.deepcopy(config);cloud.provider='anthropic'
            yield identifier,lambda:AnthropicProvider(key,cloud),cloud
        elif identifier=='claude_cli':
            try:executable('claude')
            except ValueError:continue
            yield identifier,lambda:ClaudeCLI(copy.deepcopy(config)),config
