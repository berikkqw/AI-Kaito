import json
from threading import Event
from unittest.mock import patch
import pytest
from doai.config import Config,load_config
from doai.ai import local_runtime
from doai.services.agent_router import candidates

def test_saved_ollama_selection_migrates_without_erasing_settings(tmp_path):
    path=tmp_path/'config.json'
    path.write_text(json.dumps(dict(provider='ollama',active_agent='ollama',name='Kaito',home_agents=['ollama','anthropic'])))
    c=load_config(path)
    assert c.provider==c.active_agent=='claude_cli'
    assert c.name=='Kaito' and c.home_agents==['anthropic']

def test_default_and_fallback_never_start_ollama():
    assert Config().provider=='claude_cli'
    with patch('doai.services.agent_router.executable',return_value='claude.exe'):
        assert 'ollama' not in [r[0] for r in candidates(Config(catalog_agents=[]),'',[])]
    assert local_runtime.running() is False
    with pytest.raises(local_runtime.LocalError,match='ollama_removed'):
        local_runtime.ensure_running(Event())

def test_local_camera_does_not_silently_upload_to_claude():
    from unittest.mock import Mock
    from doai.services.conversation import Conversation
    call=Mock();call.bridge=Mock();call.camera.requested=True;call.active=True
    call.bridge.recognition_language.return_value='kk'
    Conversation.ask(call,'what is on screen',0)
    call.fail.assert_called_once_with('ollama_removed',0)
    call.bridge.run_job.assert_not_called()

def test_claude_passes_valid_empty_mcp_config_and_selected_model(tmp_path,monkeypatch):
    from unittest.mock import Mock
    from doai.services import agent_chat
    monkeypatch.setenv('DOAI_DATA_DIR',str(tmp_path))
    monkeypatch.setattr(agent_chat,'executable',lambda _: 'claude.exe')
    process=Mock();process.communicate.return_value=(b'{"result":"OK"}',b'')
    launch=Mock(return_value=process);monkeypatch.setattr(agent_chat.subprocess,'Popen',launch)
    assert agent_chat.ClaudeCLI(Config(claude_model='opus')).reply('hello',[],None,Event())=='OK'
    args=launch.call_args.args[0]
    assert json.loads(args[args.index('--mcp-config')+1])=={'mcpServers':{}}
    assert args[args.index('--model')+1]=='opus'
    assert args[args.index('--tools')+1]==''
