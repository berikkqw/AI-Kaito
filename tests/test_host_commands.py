from threading import Event
import pytest
from doai.services.voice_commands import parse_sequence, CommandService
from doai.services.agent_chat import chat_prompt, AppToolCLI
from doai.config import Config

@pytest.mark.parametrize('text',['Открой Google Chrome','хром аш','Google Chrome аш','open Google Chrome','открой гугл хром'])
def test_chrome_commands(text):
    steps=parse_sequence(text)
    assert [(s.kind,s.value) for s in steps]==[('application','chrome')]

def test_host_prompt_has_no_conflicting_denial():
    prompt=chat_prompt(Config(),host_tools=True)
    assert 'no computer tools' not in prompt
    assert 'host_result' in prompt

def test_chrome_executes_without_model(monkeypatch):
    from doai.services import voice_commands
    calls=[]
    monkeypatch.setattr(voice_commands.platform_win,'open_application',lambda name:calls.append(name))
    class Stub: pass
    stub=Stub();stub.bridge=Stub();stub.bridge.config=Config()
    answer=CommandService._execute(stub,parse_sequence('Открой Google Chrome')[0],Event(),'ru')
    assert calls==['chrome']
    assert 'chrome' in answer.lower()
