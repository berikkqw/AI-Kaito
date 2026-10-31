import json
from unittest.mock import Mock

import pytest

from doai.services.chat_sessions import ChatSessions, MAX_CHAT_CHARS, MAX_CHATS
from test_voice_commands import bridge


def test_independent_chats_close_and_reopen_preserve_agent_mode_and_turns(tmp_path):
    store=ChatSessions(tmp_path/'chats.json',True)
    study=store.new('ollama','study')
    store.update([dict(role='user',text='Explain derivatives'),dict(role='assistant',text='Rate of change')],'ollama')
    work=store.new('anthropic','work')
    store.update([dict(role='user',text='Draft a proposal')],'anthropic')
    assert store.close(work['id'])['id']==study['id']
    assert store.rows(closed=True)[0]['id']==work['id']
    loaded=ChatSessions(store.path,True)
    assert loaded.selected()['messages'][-1]['text']=='Rate of change'
    opened=loaded.select(work['id'])
    assert opened['agent']=='anthropic' and opened['mode']=='work'
    assert opened['messages']==[dict(role='user',text='Draft a proposal')]
    assert not loaded.rows(closed=True)


def test_history_off_neither_reads_nor_writes_existing_file(tmp_path):
    path=tmp_path/'chats.json';path.write_text('private old history',encoding='utf-8')
    store=ChatSessions(path,False)
    assert not store.rows()
    store.new('ollama');store.update([dict(role='user',text='unsaved')],'ollama')
    assert path.read_text(encoding='utf-8')=='private old history'


def test_background_persistence_keeps_latest_and_drops_private_body_and_title(tmp_path):
    store=ChatSessions(tmp_path/'chats.json',True,background=True)
    store.new('ollama')
    private=[dict(role='user',text='secret screen question',local_only=True),dict(role='assistant',text='secret visible name',local_only=True)]
    for number in range(12):store.update(private+[dict(role='user',text=f'Public {number}')],'ollama')
    assert store.flush()
    raw=store.path.read_text(encoding='utf-8')
    assert 'secret' not in raw and 'Public 11' in raw
    assert store.selected()['messages'][0]['text']=='secret screen question'
    disk=ChatSessions(store.path,True).selected()
    assert disk['title']=='Public 11' and len(disk['messages'])==1


def test_background_write_retries_windows_sharing_violation_without_stale_file(tmp_path,monkeypatch):
    from pathlib import Path
    store=ChatSessions(tmp_path/'chats.json',True);store.new('ollama');store.background=True
    original=Path.replace;attempts=[]
    def replace(source,target):
        attempts.append(source)
        if len(attempts)<=2:raise PermissionError('Synthetic Windows sharing violation')
        return original(source,target)
    monkeypatch.setattr(Path,'replace',replace)
    store.update([dict(role='user',text='Latest public message')],'ollama')
    assert store.flush() and store.written_revision==store.revision and not store.last_error
    assert len(attempts)==3 and len(set(attempts))==3
    assert 'Latest public message' in store.path.read_text(encoding='utf-8')
    assert not list(tmp_path.glob('*.tmp'))


def test_permanent_write_error_preserves_old_file_and_flush_reports_failure(tmp_path,monkeypatch):
    import errno
    from pathlib import Path
    store=ChatSessions(tmp_path/'chats.json',True);store.new('ollama');before=store.path.read_bytes();store.background=True
    attempts=[]
    def replace(source,target):
        attempts.append(source);raise OSError(errno.ENOSPC,'Synthetic full disk')
    monkeypatch.setattr(Path,'replace',replace)
    store.update([dict(role='user',text='New public message')],'ollama')
    assert not store.flush() and store.last_error=='history_write_error'
    assert store.written_revision<store.revision
    assert len(attempts)==2  # One initial write, one bounded flush retry.
    assert store.path.read_bytes()==before and not list(tmp_path.glob('*.tmp'))


def test_flush_reports_timeout_then_completes_after_writer_is_released(tmp_path,monkeypatch):
    from threading import Event
    store=ChatSessions(tmp_path/'chats.json',True);store.new('ollama');store.background=True
    entered=Event();release=Event();replace=store._replace
    def slow(encoded):
        entered.set();assert release.wait(2);return replace(encoded)
    monkeypatch.setattr(store,'_replace',slow)
    store.update([dict(role='user',text='Delayed public message')],'ollama')
    try:
        assert entered.wait(1)
        assert not store.flush(timeout=.01) and store.last_error=='history_write_timeout'
    finally:release.set()
    assert store.flush() and not store.last_error
    assert 'Delayed public message' in store.path.read_text(encoding='utf-8')


def test_updates_during_write_are_coalesced_and_private_data_never_reaches_temp_files(tmp_path,monkeypatch):
    from threading import Event
    store=ChatSessions(tmp_path/'chats.json',True);store.new('ollama');store.background=True
    entered=Event();release=Event();replace=store._replace;encoded_versions=[]
    def hold_first(encoded):
        encoded_versions.append(encoded)
        if len(encoded_versions)==1:entered.set();assert release.wait(2)
        return replace(encoded)
    monkeypatch.setattr(store,'_replace',hold_first)
    private=[dict(role='user',text='secret screen question',local_only=True),dict(role='assistant',text='secret visible name',local_only=True)]
    store.update(private+[dict(role='user',text='Public first')],'ollama')
    try:
        assert entered.wait(1)
        for number in range(12):store.update(private+[dict(role='user',text=f'Public {number}')],'ollama')
    finally:release.set()
    assert store.flush()
    assert len(encoded_versions)==2 and all('secret' not in value for value in encoded_versions)
    persisted=json.loads(store.path.read_text(encoding='utf-8'))['chats'][0]
    assert persisted['title']=='Public 11' and persisted['messages']==[dict(role='user',text='Public 11')]


def test_history_caps_payload_and_drops_provider_objects_and_empty_turns(tmp_path):
    store=ChatSessions(tmp_path/'chats.json')
    for _ in range(MAX_CHATS+4):store.new('ollama')
    store.update([dict(role='user',text='a'*40000,attachment='secret image') for _ in range(100)]+[dict(role='assistant',text='')],'ollama')
    rows=store.selected()['messages']
    assert len(store.rows())==MAX_CHATS
    assert sum(len(r['text']) for r in rows)<=MAX_CHAT_CHARS
    assert all(set(r)=={'role','text'} for r in rows)


@pytest.mark.parametrize('raw',['[]','{"chats":3}','not json','{"chats":[null,{}]}'])
def test_corrupt_history_does_not_break_startup(tmp_path,raw):
    path=tmp_path/'chats.json';path.write_text(raw)
    store=ChatSessions(path,True)
    assert store.selected() is None
    assert store.new('ollama')['mode']=='general'


def test_controller_restores_only_current_public_history_and_mode(bridge):
    b=bridge;b.stop_speech=Mock();b.rebuild_provider=Mock(side_effect=lambda:setattr(b,'provider',Mock(history=[])))
    first=b.chat_store.current;first_agent=b.config.active_agent or b.config.provider
    b.messages=[dict(role='user',text='Study example'),dict(role='assistant',text='Private screen',local_only=True)]
    b.change_chat('new',dict(agent='anthropic',mode='work'))
    second=b.chat_store.current
    assert second!=first and b.messages==[] and b.chat_mode=='work'
    b.messages=[dict(role='user',text='Work example')]
    b.change_chat('select',dict(id=first))
    assert b.chat_mode=='general' and b.config.active_agent==first_agent
    assert b.provider.history==[dict(role='user',content='Study example')]
    b.change_chat('select',dict(id=second))
    assert b.provider.history==[dict(role='user',content='Work example')]
    assert b.chat_mode=='work' and b.effective_config().chat_mode=='work'


def test_busy_approval_and_invalid_close_cannot_switch_chat(bridge):
    b=bridge;identifier=b.chat_store.current
    b.busy=True;b.change_chat('new',{});assert b.chat_store.current==identifier
    b.busy=False;b.approval={'id':'pending'};b.change_chat('new',{});assert b.chat_store.current==identifier
    b.approval={};b.change_chat('close',{'id':'does-not-exist'})
    assert b.chat_store.current==identifier and len(b.chat_store.rows())==1


def test_manual_language_migrates_legacy_auto_and_keeps_explicit_choices(tmp_path):
    from doai.config import load_config
    path=tmp_path/'config.json'
    for value,expected in [('auto','kk'),('ui','kk'),('ru','ru'),('en','en'),('kk','kk')]:
        path.write_text(json.dumps(dict(speech_language=value)))
        assert load_config(path).speech_language==expected


def test_agent_quota_unknown_is_not_presented_as_authenticated(bridge):
    b=bridge
    assert next(r for r in b.agent_cards() if r['id']=='grok_web')['status']=='unknown'
    assert next(r for r in b.agent_cards() if r['id']=='grok_web')['usage']==-1


def test_history_write_error_is_visible_and_explicit_retry_is_available(bridge):
    b=bridge;b.chat_store.persistent=True;b.chat_store.last_error='history_write_error'
    assert b.state['chatHistoryError']=='history_write_error'
    b.chat_store.save=Mock();b.action('chat_history_retry','{}');b.chat_store.save.assert_called_once()
    b.chat_store.last_error='';assert b.state['chatHistoryError']==''
