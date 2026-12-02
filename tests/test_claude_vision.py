import base64,json
from threading import Event
from unittest.mock import Mock,patch
from doai.config import Config
from doai.services.agent_chat import ClaudeCLI,AppToolCLI
from test_camera_conversation import bridge

IMAGE={'type':'image','source':{'type':'base64','media_type':'image/png','data':'YQ=='}}

def test_image_uses_structured_input_never_history_or_commandline(monkeypatch):
    from doai.services import agent_chat
    proc=Mock();proc.communicate.return_value=(b'{"type":"system"}\n{"type":"result","result":"read it"}\n',b'')
    launch=Mock(return_value=proc);monkeypatch.setattr(agent_chat.subprocess,'Popen',launch)
    monkeypatch.setattr(agent_chat,'executable',lambda _:'claude.exe')
    p=ClaudeCLI(Config());assert p.reply('explain',[IMAGE],None,Event())=='read it'
    args=launch.call_args.args[0];assert args[args.index('--input-format')+1]=='stream-json'
    payload=json.loads(proc.communicate.call_args.kwargs['input'])
    assert payload['message']['content'][1]==IMAGE
    assert 'YQ==' not in json.dumps(p.history) and 'YQ==' not in str(args)

def test_screen_explanation_cannot_invoke_desktop_tools():
    engine=ClaudeCLI(Config());engine.reply=Mock(return_value='explanation')
    p=AppToolCLI(engine,Config());dispatch=Mock()
    with patch('doai.services.agent_chat.tool_definitions',return_value=[{'name':'open_application'}]):
        assert p.reply('explain',[IMAGE],dispatch,Event())=='explanation'
    dispatch.assert_not_called();assert engine.host_tools is False

def test_voice_screen_requires_confirmation_before_capture(bridge):
    bridge.config.name='Kaito';bridge.config.active_agent='claude_cli'
    bridge.capture_claude_request=Mock();bridge.confirm=Mock()
    bridge.send('Экранда не болып жатыр?',spoken=True)
    bridge.capture_claude_request.assert_not_called();bridge.confirm.assert_called_once()
    bridge.confirm.call_args.args[1]()
    bridge.capture_claude_request.assert_called_once_with('Экранда не болып жатыр?',True)

def test_claude_is_used_for_vision_without_ollama(bridge):
    bridge.config.active_agent='claude_cli'
    p=bridge.readonly_provider(vision=True)
    assert isinstance(p,AppToolCLI) and isinstance(p.engine,ClaudeCLI) and p.tools=={}
