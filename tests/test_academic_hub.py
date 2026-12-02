import time
from types import SimpleNamespace
from threading import Event
from unittest.mock import patch
import pytest
from PySide6.QtCore import QObject, Signal
from doai.services.academic_hub import AcademicHub
from doai.services.academic_store import intelligent_search, rank_agents

class Bridge(QObject):
    changed=Signal()
    config=SimpleNamespace(language='en')

@pytest.fixture
def hub(qt_app,tmp_path):
    b=Bridge();h=AcademicHub(b,tmp_path/'academic.sqlite3')
    h.uid=h.store.register('Test','test@example.test','Strong-pass-123','Strong-pass-123')
    yield h
    h.cancelled.set();h.pool.waitForDone(5000);qt_app.processEvents()

def test_logout_discards_inflight_result(hub,qt_app):
    release=Event()
    hub.job(lambda:(release.wait(3),{'secret':'old account'})[1],lambda value:setattr(hub,'result',value))
    hub.query='private';hub.semantic=True;hub.logout();release.set()
    hub.pool.waitForDone(5000);qt_app.processEvents()
    assert not hub.result and not hub.uid and not hub.query and not hub.semantic
    hub.action('save',dict(name='denied'))
    assert hub.error=='Sign in first.'

def test_reset_mail_failure_never_activates_code(hub):
    hub.store.set_preference(hub.uid,'smtp',dict(host='smtp.example.test',port=587,user='test@example.test',sender='test@example.test'))
    with patch.object(hub,'password',return_value='test'),patch('doai.services.academic_hub.send_mail',side_effect=OSError('offline')):
        with pytest.raises(ValueError,match='mail_failed'):hub.reset_request('test@example.test')
    with hub.store.connect() as db:assert db.execute('SELECT active FROM resets').fetchone()['active']==0

def test_reset_mail_success_activates_only_emailed_code(hub):
    hub.store.set_preference(hub.uid,'smtp',dict(host='smtp.example.test',port=587,user='test@example.test',sender='test@example.test'))
    with patch.object(hub,'password',return_value='test'),patch('doai.services.academic_hub.send_mail') as mail:
        hub.reset_request('test@example.test')
        assert mail.call_args.args[2]=='test@example.test'
        code=mail.call_args.args[4].splitlines()[0].split(': ')[1]
    hub.store.reset_password('test@example.test',code,'New-password-123','New-password-123')
    assert hub.store.login('test@example.test','New-password-123')==hub.uid

@pytest.mark.parametrize('rows,query,expected',[
    ([dict(name='Coder',notes='python debugging'),dict(name='Writer',notes='poetry')],'python','Coder'),
    ([dict(name='Аудармашы',notes='қазақша аударма'),dict(name='Суретші',notes='сурет')],'аударма','Аудармашы'),
    ([dict(name='Аналитик',notes='таблицы статистика'),dict(name='Музыкант',notes='песня')],'статистика','Аналитик'),
])
def test_search_three_distinct_datasets(rows,query,expected):
    assert intelligent_search(rows,query)[0]['name']==expected

@pytest.mark.parametrize('weights',[None,{'price':None},{'price':'oops'},{'price':1e308,'quality':1e308}])
def test_invalid_weights_are_user_errors(weights):
    with pytest.raises(ValueError,match='weights_invalid'):rank_agents([],weights)
