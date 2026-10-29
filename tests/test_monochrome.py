import json
from threading import Event
from unittest.mock import Mock
import pytest
from doai.services.agent_chat import endpoint,executable,ClaudeCLI,QuotaReached


def test_agent_endpoints_and_launchers_reject_unsafe_inputs(tmp_path):
    for value in ('file:///tmp','http://example.com','https://user:password@example.com'):
        with pytest.raises(ValueError):endpoint(value)
    assert endpoint('http://127.0.0.1:1234/v1/')=='http://127.0.0.1:1234/v1'
    batch=tmp_path/'agent.cmd';batch.write_text('echo no')
    with pytest.raises(ValueError):executable(str(batch))


def test_cli_chat_has_no_tools_or_discovered_customizations(monkeypatch):
    import doai.services.agent_chat as module
    monkeypatch.setattr(module,'executable',lambda value:'claude.exe')
    process=Mock();process.communicate.return_value=(b'{"result":"hello"}',b'')
    popen=Mock(return_value=process);monkeypatch.setattr(module.subprocess,'Popen',popen)
    assert ClaudeCLI(None).reply('private prompt',[],None,Event())=='hello'
    arguments=popen.call_args.args[0]
    assert '--safe-mode' in arguments and '--bare' not in arguments
    assert arguments[arguments.index('--tools')+1]==''
    assert arguments[arguments.index('--disallowedTools')+1]=='*'
    assert arguments[arguments.index('--settings')+1]=='{"disableAllHooks":true}'
    assert '--strict-mcp-config' in arguments
    assert 'private prompt' not in arguments


def test_mail_is_headers_only_and_does_not_mark_read(monkeypatch):
    from doai.services import mailbox
    client=Mock();client.select.return_value=('OK',[])
    def uid(action,*args):
        if action=='search':return 'OK',[b'1']
        assert args[1]=='(BODY.PEEK[HEADER.FIELDS (FROM SUBJECT DATE)])'
        return 'OK',[(b'1',b'From: Example <test@example.com>\r\nSubject: Example\r\nDate: today\r\n')]
    client.uid.side_effect=uid;monkeypatch.setattr(mailbox.imaplib,'IMAP4_SSL',Mock(return_value=client))
    result=mailbox.read_headers('imap.example.com','test@example.com','private')
    client.select.assert_called_once_with('INBOX',readonly=True)
    assert result['unread']==1 and result['rows'][0]['subject']=='Example'
    assert 'private' not in json.dumps(result)
    client.logout.assert_called_once()


def test_stream_updates_preserve_delegates(qt_app):
    from doai.services.list_model import ListModel
    from PySide6.QtTest import QSignalSpy
    model=ListModel();reset=QSignalSpy(model.modelReset);changed=QSignalSpy(model.dataChanged)
    model.sync([dict(role='assistant',text='A')]);model.sync([dict(role='assistant',text='AB')]);model.sync([dict(role='assistant',text='AB')])
    assert reset.count()==0 and changed.count()==1


def test_agent_quota_uses_latest_session_without_mutating_profiles(qt_app):
    from doai.island import IslandController
    bridge=IslandController(qt_app,integration=False)
    bridge.config.agent_profiles=[dict(id='example',name='Example',kind='compatible')]
    bridge.sessions=[dict(agent='Claude Code',updated=20,usage=64,weekly_usage=47),dict(agent='Claude Code',updated=10,usage=99)]
    rows=bridge.agent_cards()
    assert rows[0]['usage']==64 and rows[0]['weekly']==47
    assert 'usage' not in bridge.config.agent_profiles[0]
    bridge.clock.stop();bridge.pool.waitForDone(5000);qt_app.processEvents()


@pytest.mark.parametrize('side_effect',[False,True])
def test_quota_handoff_never_replays_tools(qt_app,monkeypatch,side_effect):
    import doai.island as module
    from PySide6.QtTest import QTest
    bridge=module.IslandController(qt_app,integration=False);bridge.config.name='Test';bridge.config.provider='anthropic';bridge.config.active_agent='anthropic';bridge.config.auto_fallback=True
    class Limited:
        def reply(self,message,attachments,dispatch,cancelled):
            if side_effect:dispatch('list_notes',{})
            raise QuotaReached()
    alternative=Mock();alternative.reply.return_value='Local answer';alternative.last_error_type=''
    monkeypatch.setattr('doai.services.agent_router.OllamaProvider',Mock(return_value=alternative))
    bridge.provider=Limited();bridge.send('hello')
    for _ in range(100):
        QTest.qWait(20)
        if not bridge.busy:break
    assert not bridge.busy
    assert alternative.reply.call_count==(0 if side_effect else 1)
    assert bridge.agent_limits['anthropic']
    assert bridge.messages[-1]['text']==(bridge.text('quota_no_replay') if side_effect else 'Local answer')
    if not side_effect:
        assert bridge.provider is alternative
        assert bridge.config.active_agent=='ollama'
    bridge.clock.stop();bridge.pool.waitForDone(5000);qt_app.processEvents()
