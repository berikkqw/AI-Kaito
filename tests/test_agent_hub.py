from unittest.mock import Mock,patch
from threading import Event
import json
import pytest
from test_voice_commands import bridge
from doai.config import Config
from doai.services.agent_chat import CompatibleChat,CodexCLI,AppToolCLI,ClaudeCLI,QuotaReached
from doai.tools.registry import TOOLS


def test_manual_agent_switch_keeps_current_chat_and_stops_idle_voice_override(bridge):
    b=bridge;b.run_job=Mock();b.config.active_agent='ollama';b.messages=[dict(role='user',text='Our assignment'),dict(role='assistant',text='Let us start')]
    previous=b.chat_store.current;b.select_agent('claude_cli')
    assert b.config.active_agent=='claude_cli' and b.tab=='chat' and b.chat_store.current==previous
    assert b.messages[0]['text']=='Our assignment' and b.provider.history[0]['content']=='Our assignment'
    b.wake_cancel=Event();b.voice_agent_chosen((b.wake_cancel,'ollama'))
    assert b.config.active_agent=='claude_cli'
    b.select_agent('catalog_codex');assert isinstance(b.provider,AppToolCLI) and isinstance(b.provider.engine,CodexCLI)
    assert b.chat_store.selected()['agent']=='catalog_codex'


def test_setup_is_not_misrepresented_as_connected_and_launchers_cannot_be_selected(bridge):
    b=bridge;b.config.active_agent='ollama';b.run_job=Mock()
    b.select_agent('openai_api')
    assert b.agent_setup['protocol']=='responses' and b.tab=='agents' and b.config.active_agent=='ollama'
    assert next(r for r in b.agent_cards() if r['id']=='openai_api')['status']=='offline'
    b.select_agent('grok_web');assert b.config.active_agent=='ollama'


def test_profile_update_reuses_id_and_never_exposes_key(bridge):
    b=bridge;jobs=[];b.run_job=lambda *args:jobs.append(args)
    data=dict(id='openai_api',name='OpenAI / ChatGPT',kind='compatible',brand='openai',protocol='responses',model='test-model',endpoint='https://api.openai.com/v1',key='synthetic-secret')
    with patch('keyring.set_password') as keys:
        b.add_agent(data);work,done=jobs.pop(0)[:2];done(work())
        keys.assert_called_once_with('DoAI.Agents','openai_api','synthetic-secret')
    assert b.config.active_agent=='openai_api' and len(b.config.agent_profiles)==1
    assert 'synthetic-secret' not in json.dumps(b.state)
    jobs.clear();data.update(model='other-model',key='');b.add_agent(data);work,done=jobs.pop(0)[:2];done(work())
    assert len(b.config.agent_profiles)==1 and b.config.agent_profiles[0]['model']=='other-model'


def adapter(protocol='compatible'):
    p=CompatibleChat(dict(id='fake',endpoint='http://localhost:1234/v1',model='test',protocol=protocol),Config(share_personal_context=False))
    p.tools={'list_notes':TOOLS['list_notes']};return p


def test_compatible_tool_loop_dispatches_once_and_returns_verified_answer():
    p=adapter();p.request=Mock(side_effect=[{'choices':[{'message':{'content':None,'tool_calls':[dict(id='c1',type='function',function=dict(name='list_notes',arguments='{}'))]}}]}, {'choices':[{'message':{'content':'You have two notes.'}}]}])
    dispatch=Mock(return_value=['one','two'])
    assert p.reply('List notes',[],dispatch,Event())=='You have two notes.'
    dispatch.assert_called_once_with('list_notes',{})
    payload=p.request.call_args.args[1];assert payload['messages'][-1]['tool_call_id']=='c1'
    assert 'one' in payload['messages'][-1]['content'] and len(p.history)==2


def test_responses_tool_loop_preserves_reasoning_items_and_disables_storage():
    p=adapter('responses');p.request=Mock(side_effect=[dict(output=[dict(type='reasoning',id='r',summary=[]),dict(type='function_call',call_id='c',name='list_notes',arguments='{}')]),dict(output=[dict(type='message',content=[dict(type='output_text',text='Done')])])])
    dispatch=Mock(return_value=[]);assert p.reply('List notes',[],dispatch,Event())=='Done'
    payload=p.request.call_args.args[1]
    assert payload['store'] is False and any(r.get('type')=='reasoning' for r in payload['input'])
    assert any(r.get('type')=='function_call_output' and r['call_id']=='c' for r in payload['input'])
    dispatch.assert_called_once()


def test_tools_disabled_for_readonly_or_private_memory_and_denials_not_replayed():
    p=adapter();p.tools['list_memory']=TOOLS['list_memory']
    call=dict(id='c',type='function',function=dict(name='list_notes',arguments='{}'))
    p.request=Mock(side_effect=[{'choices':[{'message':dict(tool_calls=[call])}]},{'choices':[{'message':dict(tool_calls=[dict(call,id='c2')])}]},{'choices':[{'message':dict(content='Denied')}]}])
    dispatch=Mock(return_value='user denied');p.reply('List notes',[],dispatch,Event());dispatch.assert_called_once()
    tools=p.request.call_args.args[1]['tools'];assert all(t['function']['name']!='list_memory' for t in tools)
    p.tools={};p.request=Mock(return_value={'choices':[{'message':dict(content='Only explanation')}]});p.reply('Explain',[],dispatch,Event())
    assert 'tools' not in p.request.call_args.args[1]


def test_cli_tools_are_only_host_requests_and_native_cli_stays_tool_free():
    engine=Mock();engine.reply.side_effect=['{"action":"tool","name":"list_notes","arguments":{}}','{"action":"answer","text":"Two notes"}']
    p=AppToolCLI(engine,Config(share_personal_context=False));p.tools={'list_notes':TOOLS['list_notes']}
    dispatch=Mock(return_value=['one','two']);assert p.reply('List notes',[],dispatch,Event())=='Two notes'
    dispatch.assert_called_once_with('list_notes',{})
    assert 'host_result' in engine.reply.call_args.args[0]


def test_codex_uses_ephemeral_saved_login_without_native_tools_or_prompt_in_argv():
    process=Mock();process.communicate.return_value=(b'{"type":"item.completed","item":{"type":"agent_message","text":"OK"}}\n',b'')
    with patch('doai.services.agent_catalog.command_for',return_value=['codex.exe']),patch('doai.services.agent_chat.subprocess.Popen',return_value=process) as popen:
        assert CodexCLI(Config()).reply('private test',[],None,Event())=='OK'
    args=popen.call_args.args[0]
    assert '--ignore-user-config' in args and '--ephemeral' in args and 'read-only' in args
    assert 'features.shell_tool=false' in args and 'mcp_servers={}' in args and 'private test' not in args


def test_readonly_fallback_uses_no_tools_and_returns_used_provider():
    from doai.services.agent_router import readonly_reply
    config=Config(active_agent='claude_cli',auto_fallback=True)
    first=Mock();first.reply.side_effect=QuotaReached();second=Mock(last_error_type='');second.reply.return_value='A lesson'
    with patch('doai.services.agent_router.candidates',return_value=[('ollama',lambda:second,config)]):
        answer,used,limited=readonly_reply(first,'Teach',[],Event(),config,'')
    assert answer=='A lesson' and used=='ollama' and limited==['claude_cli'] and second.tools=={}


def test_study_local_fallback_does_not_silently_upload_document(bridge):
    b=bridge;b.config.active_agent='ollama';b.config.auto_fallback=True;jobs=[];b.run_job=lambda *args:jobs.append(args)
    b.study_document=dict(name='private',parts=[dict(label='p. 1',text='Private')]);provider=Mock();provider.reply.side_effect=QuotaReached();b.readonly_provider=Mock(return_value=provider)
    b.study_run(dict(operation='summary'));work=jobs[0][0]
    with patch('doai.services.agent_router.candidates') as candidates,pytest.raises(QuotaReached):work()
    candidates.assert_not_called()


def test_endpoint_edit_never_reuses_saved_secret(bridge):
    b=bridge;jobs=[];b.run_job=lambda *args:jobs.append(args)
    b.config.agent_profiles=[dict(id='custom',name='Custom',kind='compatible',endpoint='https://old.example/v1',model='model')]
    data=dict(id='custom',name='Custom',kind='compatible',endpoint='https://new.example/v1',model='model',key='')
    b.add_agent(data);assert not jobs
    b.fetch_agent_models(data)
    seen=[]
    def request(provider,*args):
        seen.append(provider._key_override);return {'data':[]}
    with patch.object(CompatibleChat,'request',request):jobs.pop()[0]()
    assert seen==['']
