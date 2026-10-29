from unittest.mock import Mock,patch
from test_voice_commands import bridge

def test_unavailable_agent_hands_off_and_keeps_tool_approvals(bridge):
    b=bridge;jobs=[];b.run_job=lambda *args:jobs.append(args);b.config.auto_fallback=True;b.config.active_agent='claude_cli'
    b.provider=Mock(last_error_type='',supports_stream=False);b.provider.reply.side_effect=ValueError('agent_login_required')
    alternative=Mock(last_error_type='');alternative.reply.return_value='Ready locally'
    b.send('Please explain this task')
    with patch('doai.services.agent_router.candidates',return_value=[('ollama',lambda:alternative,b.config)]):
        work,done=jobs.pop(0)[:2];done(work())
    assert b.config.active_agent=='ollama' and b.messages[-1]['text']=='Ready locally'
    assert 'type_text' in alternative.tools and not b.agent_limits.get('claude_cli')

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
