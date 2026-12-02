from datetime import datetime
import pytest
from doai.services.utility_hub import AlarmStore

def test_weekly_alarm_fires_once_and_survives_restart(tmp_path):
    path=tmp_path/'alarms.json';store=AlarmStore(path)
    store.save(dict(title='Meeting',time='09:30',days=[0,2]),datetime(2026,11,15,12))
    assert not store.due(datetime(2026,11,16,9,29))
    assert len(store.due(datetime(2026,11,16,9,30)))==1
    assert not AlarmStore(path).due(datetime(2026,11,16,9,30,25))
    assert not store.due(datetime(2026,11,17,9,30))
    assert len(store.due(datetime(2026,11,18,9,30)))==1

def test_one_shot_alarm_rolls_to_tomorrow_and_disables(tmp_path):
    store=AlarmStore(tmp_path/'alarms.json');row=store.save(dict(title='One time',time='08:00'),datetime(2026,11,16,9))
    assert row['date']=='2026-11-17'
    assert len(store.due(datetime(2026,11,17,8)))==1
    assert not store.rows[0]['enabled']

def test_invalid_alarm_does_not_replace_valid_data(tmp_path):
    store=AlarmStore(tmp_path/'alarms.json')
    with pytest.raises(ValueError):store.save(dict(title='Bad',time='24:00'))
    assert store.rows==[]

def test_edit_preserves_plan_link(tmp_path):
    store=AlarmStore(tmp_path/'alarms.json');row=store.save(dict(title='A',time='08:00',days=[1]))
    row.update(taskId='plan-id',taskTitle='Study')
    changed=store.save(dict(id=row['id'],title='B',time='10:00',days=[3]))
    assert changed['taskId']=='plan-id' and changed['taskTitle']=='Study'

def test_translation_fallback_is_read_only_and_journal_has_no_image(qt_app,monkeypatch):
    from PySide6.QtCore import QObject,Signal
    from doai.config import Config
    from doai.services.utility_hub import UtilityHub,read_rows
    from doai.services import agent_router
    class Bridge(QObject):
        changed=Signal()
        def run_job(self,work,done,key,failed):
            try:done(work())
            except Exception:failed(key)
        def text(self,key):return key
    class Provider:
        last_error_type=''
        def __init__(self,fail):self.fail=fail
        def reply(self,prompt,attachments,dispatch,cancelled):
            assert self.tools=={} and 'ONLY the translation' in prompt
            assert dispatch('anything')=={'error':'read_only'}
            if self.fail:raise ValueError('rate_error')
            return 'Сәлем әлем'
    bridge=Bridge();bridge.config=Config();bridge.key='';bridge.integration=False
    hub=UtilityHub(bridge)
    monkeypatch.setattr(agent_router,'candidates',lambda *a,**k:iter([('first',lambda:Provider(True),None),('second',lambda:Provider(False),None)]))
    attachments=[{'type':'image','source':{'data':'synthetic'}}];hub.translate(attachments)
    from PySide6.QtTest import QTest
    for _ in range(40):
        if not hub.trans['busy']:break
        QTest.qWait(50)
    assert hub.trans['text']=='Сәлем әлем' and hub.trans['agent']=='second' and not hub.trans['busy']
    rows=read_rows(hub.journal_path);assert len(rows)==1 and rows[0]['text']=='Сәлем әлем'
    assert 'synthetic' not in hub.journal_path.read_text(encoding='utf-8') and attachments==[]

def test_codex_image_tempfile_is_removed_even_after_failure(monkeypatch):
    import base64
    from pathlib import Path
    from threading import Event
    from doai.config import Config
    from doai.services.agent_chat import CodexCLI
    adapter=CodexCLI(Config());paths=[]
    def fail(message,dispatch,cancelled,images):
        paths.extend(images);assert Path(images[0]).read_bytes()==b'\x89PNGfixture'
        raise ValueError('synthetic failure')
    monkeypatch.setattr(adapter,'_reply',fail)
    with pytest.raises(ValueError):adapter.reply('translate',[dict(type='image',source=dict(type='base64',media_type='image/png',data=base64.b64encode(b'\x89PNGfixture').decode()))],lambda *_:None,Event())
    assert paths and all(not Path(p).exists() for p in paths)
