import copy
import json
from threading import Event
from unittest.mock import Mock
from types import SimpleNamespace

from doai.config import Config, load_config, save_config
from doai.ai.ollama_provider import OllamaProvider
from doai.ui.settings import SettingsForm
from test_ui import configure, wait_until


def local(responses, **values):
    calls = []
    replies = iter(responses)
    def transport(route, payload, cancelled):
        calls.append((route, copy.deepcopy(payload)))
        if route == 'show':
            return {'capabilities': ['completion', 'tools', 'thinking']}
        return next(replies)
    return OllamaProvider(Config(language='en', **values), transport=transport, starter=lambda _: None), calls


def test_local_default_without_any_key_and_history(window):
    configure(window)
    assert isinstance(window.provider, OllamaProvider)
    assert not window.key
    window.provider.history = [{'role':'user','content':'hello'}]
    window.rebuild_provider()
    assert window.provider.history[0]['content'] == 'hello'
    window.config.local_model = 'other:4b'
    window.rebuild_provider()
    assert not window.provider.history


def test_local_reply_tools_go_through_approval_and_denial_is_not_retried():
    tool = {'role': 'assistant', 'content': '', 'tool_calls': [{'function': {'name': 'open_application', 'arguments': {'app_name': 'notepad'}}}]}
    p, calls = local([tool, tool, {'role': 'assistant', 'content': 'Cancelled.'}])
    execute = Mock(return_value='user denied')
    assert p.reply('Open Notepad', [], execute, Event()) == 'Cancelled.'
    assert execute.call_count == 1
    assert json.loads(p.history[2]['content']) == 'user denied'
    assert calls[1][1]['think'] is False
    assert calls[1][1]['options']['num_ctx'] == 4096


def test_local_privacy_filter_and_invalid_calls():
    tool = {'role': 'assistant', 'tool_calls': [{'function': {'name': 'list_memory', 'arguments': {}}}, {'function': {'name': 'delete_everything', 'arguments': {}}}]}
    p, calls = local([tool, {'role':'assistant','content':'Done'}], share_personal_context=False)
    execute = Mock()
    p.reply('Test', [], execute, Event())
    execute.assert_not_called()
    assert 'list_memory' not in [t['function']['name'] for t in calls[1][1]['tools']]


def test_local_cloud_and_unsupported_attachments_never_sent():
    p, calls = local([], local_model='model:cloud')
    assert 'only accepts local' in p.reply('secret', [], Mock(), Event())
    assert not calls
    p, calls = local([])
    assert 'does not read images' in p.reply('look', [{'type':'image','source':{'data':'secret'}}], Mock(), Event())
    assert [c[0] for c in calls] == ['show']
    assert not p.history
    p.transport = Mock(return_value={'remote_host': 'https://remote.example', 'capabilities':['completion']})
    assert 'only accepts local' in p.reply('secret', [], Mock(), Event())
    assert p.transport.call_count == 1


def test_local_cancel_discards_partial_turn_and_does_not_execute():
    cancelled = Event()
    def transport(route,payload,event):
        if route == 'show':
            return {'capabilities':['completion','tools']}
        event.set()
        return {'role':'assistant','tool_calls':[{'function':{'name':'list_notes','arguments':{}}}]}
    p=OllamaProvider(Config(language='en'), transport, lambda _:None)
    execute=Mock()
    p.reply('test', [], execute, cancelled)
    execute.assert_not_called()
    assert not p.history


def test_local_settings_switch_preserves_both_models(window):
    configure(window)
    window.show_settings()
    form = window.card.content
    assert isinstance(form, SettingsForm)
    assert not form.key.isVisible()
    assert form.model.text() == 'qwen3:4b-local'
    form.provider.setCurrentIndex(form.provider.findData('anthropic'))
    assert form.key.isVisible()
    assert form.model.text() == 'claude-sonnet-5-5'
    form.provider.setCurrentIndex(form.provider.findData('ollama'))
    assert form.model.text() == 'qwen3:4b-local'
    form.commit()
    wait_until(lambda: not window.busy)
    assert load_config().provider == 'ollama'


def test_old_config_defaults_to_free_mode(tmp_path):
    path = tmp_path / 'config.json'
    path.write_text('{"name":"Old","model":"claude-sonnet-5-5"}')
    assert load_config(path).provider == 'ollama'
