from datetime import datetime, timedelta, timezone
from threading import Event
from types import SimpleNamespace
from unittest.mock import Mock, patch

import pytest

from doai import database, platform_win
from doai.ai.anthropic_provider import AnthropicProvider
from doai.ai.prompts import system_prompt
from doai.commands import local_reply
from doai.config import Config
from doai.permissions import PermissionManager
from doai.tools.dispatcher import ToolDispatcher
from doai.tools.registry import TOOLS


def test_planner_persistence_priority_completion_and_reminders():
    low = database.create_task('Later', priority='low')
    deadline = (datetime.now(timezone.utc) + timedelta(minutes=30)).isoformat()
    high = database.create_task('Presentation', priority='high', deadline=deadline, duration='60')
    assert database.list_tasks()[0]['id'] == high['id']
    assert len(database.due_reminders()) == 1
    database.update_task(high['id'], status='done')
    assert database.due_reminders() == []
    assert database.list_tasks('done')[0]['title'] == 'Presentation'
    database.update_task(high['id'], status='todo')
    assert len(database.due_reminders()) == 1
    database.delete_task(high['id'])
    assert database.list_reminders() == []
    assert database.list_tasks()[0]['id'] == low['id']


def test_invalid_task_update_is_atomic():
    task = database.create_task('Keep me')
    with pytest.raises(ValueError):
        database.update_task(task['id'], title='Changed', status='wrong')
    assert database.list_tasks()[0]['title'] == 'Keep me'
    with pytest.raises(ValueError):
        database.create_task('Bad date', deadline='tomorrow-ish')
    assert len(database.list_tasks()) == 1


def test_reminders_deliver_once_and_dates_normalize():
    reminder = database.create_reminder('Review', '2020-01-01T10:00:00+05:00')
    assert reminder['due_at'].startswith('2020-01-01T05:00:00')
    assert len(database.due_reminders()) == 1
    database.mark_delivered([reminder['id']])
    assert database.due_reminders() == []
    assert database.list_reminders()[0]['delivered_at']


def test_memory_upsert_delete_and_context_opt_out():
    database.remember_fact('Project', 'Original')
    database.remember_fact('Project', 'Current project')
    assert len(database.list_memory()) == 1
    assert 'Current project' in system_prompt(Config(share_personal_context=True))
    with patch('doai.database.context', side_effect=AssertionError('Must not read local context')):
        assert 'Personal data sharing is disabled' in system_prompt(Config(share_personal_context=False))
    database.forget_fact(database.list_memory()[0]['id'])
    assert database.list_memory() == []


def test_history_is_bounded_and_clearable():
    for number in range(102):
        database.save_exchange(str(number), 'reply')
    assert len(database.history()) == 100
    assert database.history()[0]['message'] == '2'
    database.clear_history()
    assert database.history() == []


def test_local_commands_use_permission_dispatcher():
    dispatcher = ToolDispatcher(PermissionManager(Config(), Mock(return_value=(False, False))), lambda _: None)
    assert 'Task saved' in local_reply('/task Prepare demo', dispatcher, 'en')
    assert 'Prepare demo' in local_reply('бүгінгі жоспарымды көрсет', dispatcher, 'kk')
    with patch('doai.platform_win.os.startfile', create=True) as launch:
        assert local_reply('/open notepad', dispatcher, 'en') == 'user denied'
        launch.assert_not_called()


def test_cloud_cannot_request_personal_data_after_opt_out():
    class Block:
        def __init__(self, **values): self.__dict__.update(values)
        def model_dump(self): return self.__dict__
    create = Mock(side_effect=[SimpleNamespace(content=[Block(type='tool_use', id='1', name='list_tasks', input={})]), SimpleNamespace(content=[Block(type='text', text='No access')])])
    provider = AnthropicProvider('test', Config(share_personal_context=False), SimpleNamespace(messages=SimpleNamespace(create=create)))
    execute = Mock()
    assert provider.reply('Plan', [], execute, Event()) == 'No access'
    execute.assert_not_called()
    assert 'list_tasks' not in {tool['name'] for tool in create.call_args_list[0].kwargs['tools']}


def test_every_tool_has_localized_confirmation():
    from doai.i18n import tr
    for name, tool in TOOLS.items():
        args = {key: 'sample' for key in tool.schema['properties']}
        for language in ('en', 'ru', 'kk'):
            assert tr(name, language) != name
            assert tool.describe(args, language) != 'action_' + name


def test_file_copy_move_and_no_overwrite(tmp_path):
    # pytest's hidden temp parent is intentionally excluded by the production guard.
    with patch('doai.platform_win.hidden_or_system', return_value=False):
        source, copied, moved = [tmp_path / value for value in ('source.txt', 'copy.txt', 'renamed.txt')]
        source.write_text('preserve me', encoding='utf-8')
        assert platform_win.copy_file(str(source), str(copied))['verified']
        with pytest.raises(FileExistsError):
            platform_win.copy_file(str(source), str(copied))
        assert copied.read_text() == 'preserve me'
        assert platform_win.move_file(str(copied), str(moved))['verified']
        assert source.exists() and moved.exists() and not copied.exists()


def test_protected_paths_and_wrong_window_never_execute(tmp_path):
    with pytest.raises(ValueError):
        platform_win.editable_path('relative.txt')
    with pytest.raises(ValueError):
        platform_win.editable_path(r'C:\Windows\example.txt')
    with patch('doai.platform_win.target_window', side_effect=ValueError('window_changed')), patch('doai.platform_win.send_keys') as send:
        with pytest.raises(ValueError):
            platform_win.type_text('1:1', 'Old title', 'Hello')
        send.assert_not_called()


def test_typing_disallows_control_characters_before_focus():
    with patch('doai.platform_win.target_window') as focus:
        with pytest.raises(ValueError):
            platform_win.type_text('1:1', 'Test', 'line\nexecute')
        focus.assert_not_called()


def test_wake_name_only_at_start_and_preserves_command():
    from doai.voice import wake_command
    assert wake_command('Kaito, open Chrome', 'Kaito') == 'open Chrome'
    assert wake_command('I mentioned Kaito earlier', 'Kaito') is None
    assert wake_command('Kaitoon open Chrome', 'Kaito') is None
    assert wake_command('KAITO', 'Kaito') == ''


def test_wake_loop_stops_on_cancel_without_action():
    from doai.voice import wait_for_wake
    cancelled = Event()
    def listen(*_):
        cancelled.set()
        return 'Kaito delete something'
    with patch('doai.voice.recognize_speech', side_effect=listen):
        assert wait_for_wake('Kaito', 'en', cancelled) is None


def test_local_microphone_cancel_closes_stream_and_skips_transcription():
    import numpy as np
    from doai import local_voice
    cancelled = Event()
    class Stream:
        closed = False
        def __enter__(self): return self
        def __exit__(self, *args): self.closed = True
        def read(self, frames):
            cancelled.set()
            return np.ones((frames, 1), dtype=np.float32), False
    stream = Stream()
    with patch('sounddevice.InputStream', return_value=stream), patch('doai.local_voice.transcribe') as transcribe:
        assert local_voice.recognize('kk', cancelled) == ''
        assert stream.closed
        transcribe.assert_not_called()


def test_focusing_maximized_window_preserves_size():
    api = Mock()
    api.GetWindowThreadProcessId.side_effect = lambda handle, result: setattr(result._obj, 'value', 123456)
    api.GetWindowTextW.side_effect = lambda handle, result, count: setattr(result, 'value', 'Test window')
    api.GetForegroundWindow.return_value = 100
    api.IsIconic.return_value = False
    with patch('doai.platform_win.desktop_api', return_value=api):
        platform_win.target_window('100:123456', 'Test window', focus=True)
    api.ShowWindow.assert_not_called()
