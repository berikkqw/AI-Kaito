from pathlib import Path
import sqlite3
from threading import Event, Thread
from unittest.mock import Mock, patch

import pytest

from doai import platform_win
from doai.config import Config
from doai.permissions import PermissionManager
from doai.services.action_history import ActionHistory, history_intent
from doai.tools.dispatcher import ToolDispatcher


@pytest.fixture(autouse=True)
def allow_isolated_hidden_test_directory():
    # The fixture lives under .test-data, which production correctly protects.
    # Reparse/link checks remain active in the history service itself.
    with patch.object(platform_win,'hidden_or_system',return_value=False):yield


@pytest.fixture
def history(tmp_path):
    return ActionHistory(tmp_path/'journal.sqlite3')


def moved(source,destination):
    source=Path(source);destination=Path(destination)
    if destination.exists():raise FileExistsError()
    source.rename(destination)
    return {'moved':str(destination),'verified':True}


def copied(history,tmp_path):
    source=tmp_path/'original.txt';target=tmp_path/'copy.txt'
    source.write_text('Original data',encoding='utf-8')
    args={'source':str(source),'destination':str(target)}
    history.execute('copy_file',args,lambda:platform_win.copy_file(**args))
    return source,target,history.latest_undoable()


def test_copy_undo_preserves_original_and_recycles_only_unchanged_copy(history,tmp_path):
    source,target,identifier=copied(history,tmp_path)
    prompt=history.preview_undo(identifier,'en')
    assert str(target) in prompt and 'Recycle Bin' in prompt
    with patch.object(platform_win,'recycle_file',side_effect=lambda path:Path(path).unlink()) as recycle:
        assert history.undo(identifier)['undone']
    recycle.assert_called_once_with(str(target))
    assert source.read_text()=='Original data' and not target.exists()
    assert history.snapshot('en')[0]['status']=='undone'
    with pytest.raises(ValueError):history.undo(identifier)


def test_copy_changed_after_confirmation_is_not_deleted(history,tmp_path):
    source,target,identifier=copied(history,tmp_path)
    history.preview_undo(identifier,'en')
    target.write_text('User added new work',encoding='utf-8')
    with patch.object(platform_win,'recycle_file') as recycle,pytest.raises(ValueError):history.undo(identifier)
    recycle.assert_not_called()
    assert target.read_text()=='User added new work'


def test_replaced_file_with_identical_contents_is_not_deleted(history,tmp_path):
    source,target,identifier=copied(history,tmp_path)
    substitute=tmp_path/'replacement.txt';substitute.write_bytes(target.read_bytes())
    target.unlink();substitute.rename(target)
    with patch.object(platform_win,'recycle_file') as recycle,pytest.raises(ValueError):history.undo(identifier)
    recycle.assert_not_called()


def test_move_can_be_undone_once_without_overwriting(history,tmp_path):
    source=tmp_path/'before.txt';target=tmp_path/'after.txt';source.write_text('work')
    args=dict(source=str(source),destination=str(target))
    with patch.object(platform_win,'move_file',side_effect=moved):
        history.execute('move_file',args,lambda:platform_win.move_file(**args))
        identifier=history.latest_undoable()
        assert str(source) in history.preview_undo(identifier,'kk')
        history.undo(identifier)
    assert source.read_text()=='work' and not target.exists()


def test_move_occupied_original_path_never_overwrites(history,tmp_path):
    source=tmp_path/'before.txt';target=tmp_path/'after.txt';source.write_text('first')
    args=dict(source=str(source),destination=str(target))
    with patch.object(platform_win,'move_file',side_effect=moved):
        history.execute('move_file',args,lambda:platform_win.move_file(**args))
    source.write_text('new user file')
    with patch.object(platform_win,'move_file') as move,pytest.raises(ValueError):history.undo(history.latest_undoable())
    move.assert_not_called()
    assert source.read_text()=='new user file' and target.read_text()=='first'


def test_replaced_parent_directory_blocks_move_undo(history,tmp_path):
    folder=tmp_path/'original';folder.mkdir();source=folder/'item.txt';source.write_text('keep')
    target=tmp_path/'moved.txt';args=dict(source=str(source),destination=str(target))
    with patch.object(platform_win,'move_file',side_effect=moved):
        history.execute('move_file',args,lambda:platform_win.move_file(**args))
    folder.rename(tmp_path/'old-directory');folder.mkdir()
    with patch.object(platform_win,'move_file') as move,pytest.raises(ValueError):history.undo(history.latest_undoable())
    move.assert_not_called()
    assert target.exists()


def test_created_folder_undo_requires_empty_original_directory(history,tmp_path):
    target=tmp_path/'empty'
    history.execute('create_folder',dict(path=str(target)),lambda:platform_win.create_folder(str(target)))
    identifier=history.latest_undoable();assert 'empty folder' in history.preview_undo(identifier,'en')
    (target/'later.txt').write_text('do not delete')
    with pytest.raises(ValueError):history.undo(identifier)
    assert (target/'later.txt').exists()
    (target/'later.txt').unlink()
    history.undo(identifier)
    assert not target.exists()


def test_history_persists_without_sensitive_contents(history):
    history.execute('type_text',dict(text='secret-password-123',window_id='42',title='Secret'),lambda:'typed')
    history.execute('open_website',dict(url='https://example.com/private/token?secret=yes'),lambda:'opened')
    history.execute('remember_fact',dict(title='Secret',text='private personal fact'),lambda:{'saved':True})
    rows=ActionHistory(history.path).snapshot('en')
    assert len(rows)==3 and all(not row['undoable'] for row in rows)
    data=history.path.read_bytes()
    assert b'secret-password' not in data and b'private/token' not in data and b'private personal fact' not in data
    assert next(row for row in rows if row['kind']=='open_website')['detail']=='example.com'


def test_latest_undo_never_skips_a_newer_unsupported_action(history,tmp_path):
    copied(history,tmp_path)
    assert history.latest_undoable()
    history.execute('open_website',dict(url='https://example.com'),lambda:'opened')
    assert history.latest_undoable() is None


def test_failed_and_read_only_actions_have_no_inverse(history):
    history.execute('set_timer',{},lambda:{'error':'tool_failed'})
    history.execute('list_memory',{},lambda:[{'text':'private'}])
    rows=history.snapshot('en')
    assert len(rows)==1 and rows[0]['status']=='failed' and not rows[0]['undoable']


def test_journal_storage_failure_does_not_replay_or_fail_successful_action(history):
    executor=Mock(return_value='opened')
    with patch.object(history,'append',side_effect=sqlite3.OperationalError('full')):
        assert history.execute('open_website',{},executor)=='opened'
    executor.assert_called_once()


def test_nested_recording_produces_one_history_entry(history):
    history.execute('play_music',{},lambda:history.execute('open_website',{},lambda:'opened'))
    rows=history.snapshot('en')
    assert len(rows)==1 and rows[0]['kind']=='play_music'


def test_denied_dispatcher_action_never_records_or_executes(tmp_path):
    manager=PermissionManager(Config(),Mock(return_value=(False,False)))
    target=tmp_path/'denied'
    assert ToolDispatcher(manager,lambda _:None)('create_folder',{'path':str(target)})=='user denied'
    assert not target.exists() and ActionHistory().snapshot()==[]


def test_allowed_dispatcher_file_action_is_reversible(tmp_path):
    manager=PermissionManager(Config(),Mock(return_value=(True,False)))
    target=tmp_path/'allowed'
    ToolDispatcher(manager,lambda _:None)('create_folder',{'path':str(target)})
    journal=ActionHistory();assert journal.snapshot()[0]['undoable']
    journal.undo(journal.latest_undoable());assert not target.exists()


def test_volume_undo_checks_current_value_and_restores_previous(history):
    state={'value':61,'muted':False}
    def volume(value=None,mute=None):
        if value is not None:state['value']=int(value)
        if mute is not None:state['muted']=bool(mute)
        return dict(state)
    with patch.object(platform_win,'volume_control',side_effect=volume):
        history.execute('set_volume',{'value':'20'},lambda:volume(20))
        identifier=history.latest_undoable();history.preview_undo(identifier,'en')
        state['value']=30
        with pytest.raises(ValueError):history.undo(identifier)
        assert state['value']==30
        state['value']=20;history.undo(identifier)
        assert state=={'value':61,'muted':False}


def test_two_undo_requests_execute_only_once(history,tmp_path):
    source,target,identifier=copied(history,tmp_path);results=[]
    def request():
        try:results.append(history.undo(identifier))
        except ValueError:results.append(None)
    with patch.object(platform_win,'recycle_file',side_effect=lambda path:Path(path).unlink()) as recycle:
        first,second=Thread(target=request),Thread(target=request)
        first.start();second.start();first.join();second.join()
    assert len([row for row in results if row])==1 and recycle.call_count==1


def test_reparse_point_is_rejected_before_path_resolution(tmp_path):
    from types import SimpleNamespace
    from doai.services.action_history import safe_path
    import stat
    with patch.object(Path,'lstat',return_value=SimpleNamespace(st_mode=stat.S_IFREG,st_file_attributes=0x400)),patch.object(platform_win,'editable_path') as edit:
        with pytest.raises(ValueError):safe_path(tmp_path/'linked.txt')
    edit.assert_not_called()


def test_native_command_records_once_and_cancelled_request_never_executes(qt_app):
    from PySide6.QtCore import QObject
    from doai.services.voice_commands import CommandService,Command
    bridge=QObject();bridge.config=Config(language='en')
    service=CommandService(bridge)
    with patch.object(platform_win,'open_website',return_value='opened') as opened:
        service.execute(Command('website','https://example.com'),Event())
        cancelled=Event();cancelled.set()
        with pytest.raises(InterruptedError):service.execute(Command('website','https://example.com'),cancelled)
    assert opened.call_count==1
    rows=ActionHistory().snapshot('en')
    assert len(rows)==1 and rows[0]['kind']=='open_website'


@pytest.mark.parametrize('text,result',[
    ('Кері қайтар','undo'),('Отмени последнее действие','undo'),('undo last action','undo'),
    ('Әрекеттер тарихын көрсет','show'),('Show action history','show'),
    ('Не отменяй последнее действие',None),('How do I undo last action?',None),
    ('Кері қайтарма',None),('He said undo last action',None),
])
def test_exact_local_history_intents(text,result):
    assert history_intent(text)==result
