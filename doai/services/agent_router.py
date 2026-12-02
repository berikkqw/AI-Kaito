"""Retry only before any tool dispatch, and never cross a local vision boundary."""
import copy
import json,urllib.request
from .agent_chat import QuotaReached,CompatibleChat,ClaudeCLI,CodexCLI,AppToolCLI,executable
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
    rows=[]
    # Local vision stays local. Cloud adapters are only considered for text.
    if not attachments:
        rows += [('anthropic',None),('claude_cli',None)]
        if 'codex' in config.catalog_agents:
            from .codex_agents import PROFILES
            rows += [('catalog_codex',None)]+[(identifier,None) for identifier,_,_,_ in PROFILES]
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
            yield identifier,lambda p=dict(p):CompatibleChat(p,copy.deepcopy(config)),config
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
            yield identifier,lambda:AppToolCLI(ClaudeCLI(copy.deepcopy(config)),copy.deepcopy(config)),config
        elif identifier=='catalog_codex' or identifier.startswith('codex_'):
            from .codex_agents import is_codex_agent
            if not is_codex_agent(identifier):continue
            from .agent_catalog import command_for
            try:command_for('codex')
            except ValueError:continue
            yield identifier,lambda identifier=identifier:AppToolCLI(CodexCLI(copy.deepcopy(config),identifier),copy.deepcopy(config)),config


def readonly_reply(provider,message,attachments,cancelled,config,key,blocked=()):
    """Read-only jobs use the same connected pool; attachment boundaries stay local."""
    active=config.active_agent or config.provider
    def call(candidate):
        candidate.tools={};candidate.tool_names=set()
        return checked(candidate,lambda:candidate.reply(message,attachments,lambda *_:{'error':'study_read_only'},cancelled))
    try:return call(provider),active,[]
    except InterruptedError:raise
    except (QuotaReached,Unavailable,ValueError) as error:
        if isinstance(error,ValueError) and str(error) not in RETRYABLE:raise
        if not config.auto_fallback or attachments:raise
        limited=[active] if isinstance(error,QuotaReached) else []
    from .agent_preferences import effective_config
    for identifier,factory,_ in candidates(config,key,attachments,blocked=blocked):
        if identifier==active:continue
        if cancelled.is_set():raise InterruptedError()
        candidate=factory();candidate.config=effective_config(config,identifier);candidate.config.share_personal_context=False
        try:return call(candidate),identifier,limited
        except InterruptedError:raise
        except QuotaReached:limited.append(identifier)
        except (Unavailable,ValueError):continue
    raise Unavailable('agents_unavailable')
