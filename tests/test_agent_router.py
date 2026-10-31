from unittest.mock import Mock,patch
from test_voice_commands import bridge


def model_response(models):
    import json
    response=Mock()
    response.__enter__=Mock(return_value=response)
    response.__exit__=Mock(return_value=False)
    response.read.return_value=json.dumps({'models':[{'name':model} for model in models]}).encode()
    return response


def test_selected_cloud_is_ready_without_scanning_other_agents():
    from doai.config import Config
    from doai.services.agent_router import choose_voice_agent
    config=Config(active_agent='anthropic',agent_profiles=[
        {'id':'other','kind':'compatible','endpoint':'https://example.com/v1'}])
    with patch('doai.services.agent_router.executable') as cli,patch('keyring.get_password') as credentials,patch('urllib.request.build_opener') as local:
        assert choose_voice_agent(config,'configured-key')=='anthropic'
    cli.assert_not_called()
    credentials.assert_not_called()
    local.assert_not_called()


def test_selected_profile_checks_only_its_credential():
    from doai.config import Config
    from doai.services.agent_router import choose_voice_agent
    config=Config(active_agent='selected',agent_profiles=[
        {'id':'other','kind':'compatible','endpoint':'https://example.com/v1'},
        {'id':'selected','kind':'compatible','endpoint':'https://example.org/v1'}])
    with patch('doai.services.agent_router.executable') as cli,patch('keyring.get_password',return_value='configured-key') as credentials,patch('urllib.request.build_opener') as local:
        assert choose_voice_agent(config,'')=='selected'
    credentials.assert_called_once_with('DoAI.Agents','selected')
    cli.assert_not_called()
    local.assert_not_called()


def test_blocked_selected_profile_is_skipped_before_reading_credential():
    from doai.config import Config
    from doai.services.agent_router import choose_voice_agent
    config=Config(active_agent='selected',agent_profiles=[
        {'id':'selected','kind':'compatible','endpoint':'https://example.org/v1'}])
    with patch('doai.services.agent_router.executable') as cli,patch('keyring.get_password') as credentials,patch('urllib.request.build_opener') as local:
        local.return_value.open.return_value=model_response([config.local_model+':latest'])
        assert choose_voice_agent(config,'',{'selected'})=='ollama'
    credentials.assert_not_called()
    cli.assert_not_called()


def test_missing_selected_local_model_falls_back_to_configured_cloud():
    from doai.config import Config
    from doai.services.agent_router import choose_voice_agent
    config=Config(active_agent='ollama')
    with patch('doai.services.agent_router.executable') as cli,patch('urllib.request.build_opener') as local:
        local.return_value.open.return_value=model_response([])
        assert choose_voice_agent(config,'configured-key')=='anthropic'
    cli.assert_not_called()


def test_prioritizing_cloud_does_not_cross_local_attachment_boundary():
    from doai.config import Config
    from doai.services.agent_router import candidates
    config=Config(active_agent='anthropic')
    with patch('doai.services.agent_router.executable') as cli,patch('keyring.get_password') as credentials:
        rows=list(candidates(config,'configured-key',[{'type':'image'}],preferred='anthropic'))
    assert [row[0] for row in rows]==['ollama']
    cli.assert_not_called()
    credentials.assert_not_called()

def test_unavailable_agent_hands_off_and_keeps_tool_approvals(bridge):
    b=bridge;jobs=[];b.run_job=lambda *args:jobs.append(args);b.config.auto_fallback=True;b.config.active_agent='claude_cli'
    b.provider=Mock(last_error_type='',supports_stream=False);b.provider.reply.side_effect=ValueError('agent_login_required')
    alternative=Mock(last_error_type='');alternative.reply.return_value='Ready locally'
    b.send('Please explain this task')
    with patch('doai.services.agent_router.candidates',return_value=[('ollama',lambda:alternative,b.config)]):
        work,done=jobs.pop(0)[:2];done(work())
    assert b.config.active_agent=='ollama' and b.messages[-1]['text']=='Ready locally'
    assert 'type_text' in alternative.tools and not b.agent_limits.get('claude_cli')
    assert b.agent_connections['ollama']=='ready'

def test_no_replay_after_tool_dispatch_then_agent_failure(bridge):
    b=bridge;jobs=[];b.run_job=lambda *args:jobs.append(args);b.config.auto_fallback=True
    def reply(text,attachments,dispatch,cancelled):
        dispatch('list_notes',{})
        raise ValueError('agent_connection_error')
    b.provider=Mock(last_error_type='',supports_stream=False);b.provider.reply.side_effect=reply
    b.send('Review notes')
    with patch('doai.services.agent_router.candidates') as fallback:
        work,done=jobs.pop(0)[:2];done(work())
    fallback.assert_not_called()

def test_no_available_agent_reports_failure_instead_of_success(bridge):
    b=bridge;jobs=[];b.run_job=lambda *args:jobs.append(args);b.config.auto_fallback=True
    b.provider=Mock(last_error_type='',supports_stream=False);b.provider.reply.side_effect=ValueError('agent_not_installed')
    b.send('Answer a question')
    with patch('doai.services.agent_router.candidates',return_value=[]):
        work,done=jobs.pop(0)[:2];done(work())
    assert b.messages[-1]['text']==b.text('agents_unavailable')
    assert b.agent_connections[b.config.active_agent or b.config.provider]=='offline'


def test_login_exception_without_error_attribute_never_turns_dot_green(bridge):
    from types import SimpleNamespace
    b=bridge;jobs=[];b.run_job=lambda *args:jobs.append(args);b.config.auto_fallback=False;b.config.active_agent='claude_cli'
    b.provider=SimpleNamespace(history=[],supports_stream=False,reply=Mock(side_effect=ValueError('agent_login_required')))
    b.send('Explain the assignment')
    work,done=jobs.pop(0)[:2];done(work())
    assert b.agent_connections['claude_cli']=='offline'
    assert next(r for r in b.agent_cards() if r['id']=='claude_cli')['status']=='offline'
