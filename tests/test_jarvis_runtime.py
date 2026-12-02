"""No network, microphone recording or real desktop mutations."""
from threading import Event
from unittest.mock import Mock
import pytest
from doai.config import Config
from doai.services.agent_chat import AppToolCLI
from doai.tools.registry import TOOLS


def adapter(*replies):
    engine = Mock()
    engine.reply.side_effect = replies
    provider = AppToolCLI(engine, Config(share_personal_context=False))
    provider.tools = {'list_notes': TOOLS['list_notes']}
    return provider


def test_batch_preserves_execution_order_and_returns_observations():
    p = adapter('{"action":"tools","calls":[{"name":"list_notes","arguments":{}},{"name":"list_notes","arguments":{}}]}',
                '{"action":"answer","text":"Done"}')
    dispatch = Mock(side_effect=[['first'], ['second']])
    assert p.reply('two actions', [], dispatch, Event()) == 'Done'
    assert dispatch.call_count == 2
    prompt = p.engine.reply.call_args.args[0]
    assert prompt.index('first') < prompt.index('second')


def test_denial_skips_remaining_batch_and_is_not_retried():
    p = adapter('{"action":"tools","calls":[{"name":"list_notes","arguments":{}},{"name":"list_notes","arguments":{}}]}',
                '{"action":"tool","name":"list_notes","arguments":{}}',
                '{"action":"answer","text":"Denied"}')
    dispatch = Mock(return_value={'error':'permission_denied'})
    assert p.reply('read', [], dispatch, Event()) == 'Denied'
    dispatch.assert_called_once()


def test_cancel_between_actions_stops_dispatch():
    stop = Event()
    p = adapter('{"action":"tools","calls":[{"name":"list_notes","arguments":{}},{"name":"list_notes","arguments":{}}]}')
    def execute(*args):
        stop.set()
        return []
    dispatch = Mock(side_effect=execute)
    with pytest.raises(InterruptedError):
        p.reply('read', [], dispatch, stop)
    dispatch.assert_called_once()


@pytest.mark.parametrize('reply', [
    '{"action":"tool","name":"shell","arguments":{"cmd":"anything"}}',
    '{"action":"tool","name":"list_notes","arguments":[]}',
    'THOUGHT: use tool\nTOOL: list_notes\nINPUT: not-json',
])
def test_invalid_requests_never_reach_desktop(reply):
    p = adapter(reply, '{"action":"answer","text":"Cannot execute"}')
    dispatch = Mock()
    assert p.reply('test', [], dispatch, Event()) == 'Cannot execute'
    dispatch.assert_not_called()


def test_upstream_structured_protocol_is_supported():
    p = adapter('THOUGHT: inspect\nTOOL: list_notes\nINPUT: {}', 'FINAL_ANSWER: Ready')
    dispatch = Mock(return_value=[])
    assert p.reply('notes', [], dispatch, Event()) == 'Ready'
    dispatch.assert_called_once_with('list_notes', {})


def test_turn_budget_stops_loop_without_claiming_success():
    p = adapter(*(['{"action":"tool","name":"list_notes","arguments":{}}']*12))
    with pytest.raises(ValueError, match='limit_reached'):
        p.reply('notes', [], Mock(return_value=[]), Event())
    assert p.history == []


def test_speech_load_is_cached_local_and_preserves_confidence(monkeypatch):
    from doai.vendor.openjarvis import faster_whisper as upstream
    from doai.services.jarvis_speech import load_model
    model = Mock()
    model.transcribe.return_value = (iter([object()]), object())
    factory = Mock(return_value=model)
    monkeypatch.setattr(upstream, 'WhisperModel', factory)
    monkeypatch.setattr(upstream, 'ctranslate2', Mock(get_supported_compute_types=lambda device:{'int8'}))
    backend = load_model('local-model', 'cpu')
    audio = object()
    result = backend.transcribe(audio, language='kk', vad_filter=False)
    backend.transcribe(audio, language='ru')
    factory.assert_called_once_with('local-model', device='cpu', compute_type='int8', cpu_threads=2, local_files_only=True)
    assert result is model.transcribe.return_value
    assert model.transcribe.call_args.args[0] is audio


def test_compute_type_falls_back_on_unsupported_hardware(monkeypatch):
    from doai.vendor.openjarvis import faster_whisper as upstream
    monkeypatch.setattr(upstream, 'ctranslate2', Mock(get_supported_compute_types=lambda device:{'int8'}))
    assert upstream.FasterWhisperBackend(device='cpu',compute_type='float16')._resolve_compute_type() == 'int8'


def test_ollama_rejects_malformed_arguments_then_continues():
    from test_local_provider import local
    p, calls = local([
        {'role':'assistant','content':'','tool_calls':[{'function':{'name':'list_notes','arguments':'{bad'}}]},
        {'role':'assistant','content':'Could not execute'},
    ])
    dispatch = Mock()
    assert p.reply('notes', [], dispatch, Event()) == 'Could not execute'
    dispatch.assert_not_called()
    assert 'invalid_tool_arguments' in calls[-1][1]['messages'][-1]['content']


def test_ollama_uses_upstream_orchestrator(monkeypatch):
    from test_local_provider import local
    from doai.vendor.openjarvis.orchestrator import OrchestratorAgent
    original = OrchestratorAgent._run_function_calling
    invoked = []
    def run(self, *args, **kwargs):
        invoked.append(self._parallel_tools)
        return original(self, *args, **kwargs)
    monkeypatch.setattr(OrchestratorAgent, '_run_function_calling', run)
    p, _ = local([{'role':'assistant','content':'Ready'}])
    assert p.reply('hello', [], Mock(), Event()) == 'Ready'
    assert invoked == [False]

