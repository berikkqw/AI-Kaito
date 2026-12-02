import json,math
from pathlib import Path
from unittest.mock import patch,MagicMock
import pytest
from doai.services.academic_store import AcademicStore,rank_agents,intelligent_search
from doai.services.academic_reports import export_report,send_mail

@pytest.fixture
def store(tmp_path):return AcademicStore(tmp_path/'academic.sqlite3')

@pytest.fixture
def uid(store):return store.register('Арман','arman@example.test','Strong-pass-123','Strong-pass-123')

def record(name='A',**extra):return dict(name=name,price=1,latency=2,quality=80,notes='coding қазақша',category='code',**extra)

def test_registration_hash_normalized_unique(store,uid):
    assert store.login('ARMAN@EXAMPLE.TEST','Strong-pass-123')==uid
    with store.connect() as db:
        row=db.execute('SELECT * FROM users').fetchone()
        assert row['digest']!='Strong-pass-123' and len(row['salt'])==32
    with pytest.raises(ValueError,match='email_exists'):store.register('Other','arman@example.test','Strong-pass-123','Strong-pass-123')

def test_login_lockout(store,uid):
    for _ in range(5):
        with pytest.raises(ValueError,match='login_invalid'):store.login('arman@example.test','wrong-password',now=1000)
    with pytest.raises(ValueError,match='login_locked'):store.login('arman@example.test','Strong-pass-123',now=1001)
    assert store.login('arman@example.test','Strong-pass-123',now=1301)==uid

def test_owner_isolation_crud_profile(store,uid):
    other=store.register('Other','other@example.test','Other-pass-123','Other-pass-123')
    store.save_agent(uid,record());item=store.agents(uid)[0]
    assert not store.agents(other)
    with pytest.raises(ValueError,match='record_missing'):store.delete_agent(other,item['id'])
    with pytest.raises(ValueError,match='record_missing'):store.save_agent(other,dict(item,name='Changed'))
    with pytest.raises(ValueError,match='login_invalid'):store.update_profile(uid,'Арман','new@example.test','bio','wrong')
    store.update_profile(uid,'Арман 2','arman@example.test','Қазақша','')
    assert store.profile(uid)['bio']=='Қазақша'
    store.save_agent(uid,dict(item,name='Edited'));assert store.agents(uid,'edited')[0]['name']=='Edited'
    store.delete_agent(uid,item['id']);assert not store.agents(uid)

def test_password_and_reset_expiry_single_use_attempts(store,uid):
    store.change_password(uid,'Strong-pass-123','Another-pass-123','Another-pass-123')
    with pytest.raises(ValueError):store.login('arman@example.test','Strong-pass-123')
    req=store.prepare_reset('arman@example.test',now=1000)
    with pytest.raises(ValueError,match='reset_invalid'):store.reset_password('arman@example.test',req['code'],'Reset-pass-123','Reset-pass-123',now=1001)
    store.activate_reset(uid,req['salt'])
    store.reset_password('arman@example.test',req['code'],'Reset-pass-123','Reset-pass-123',now=1002)
    assert store.login('arman@example.test','Reset-pass-123')==uid
    with pytest.raises(ValueError,match='reset_invalid'):store.reset_password('arman@example.test',req['code'],'Reset-pass-456','Reset-pass-456',now=1003)
    req=store.prepare_reset('arman@example.test',now=2000);store.activate_reset(uid,req['salt'])
    with pytest.raises(ValueError,match='reset_invalid'):store.reset_password('arman@example.test',req['code'],'Reset-pass-456','Reset-pass-456',now=2601)
    for _ in range(5):
        with pytest.raises(ValueError):store.reset_password('arman@example.test','000','Reset-pass-456','Reset-pass-456',now=2001)
    with pytest.raises(ValueError):store.reset_password('arman@example.test',req['code'],'Reset-pass-456','Reset-pass-456',now=2002)

def test_reset_cooldown_and_unknown(store,uid):
    assert store.prepare_reset('unknown@example.test') is None
    store.prepare_reset('arman@example.test',now=100)
    with pytest.raises(ValueError,match='reset_wait'):store.prepare_reset('arman@example.test',now=101)

@pytest.mark.parametrize('field,value',[('price',-1),('latency','nan'),('quality',101),('quality','inf')])
def test_invalid_measurements(store,uid,field,value):
    item=record();item[field]=value
    with pytest.raises(ValueError,match='number_invalid'):store.save_agent(uid,item)

@pytest.mark.parametrize('weights,expected',[({'price':1,'latency':0,'quality':0},'Budget'),({'price':0,'latency':1,'quality':0},'Fast'),({'price':0,'latency':0,'quality':1},'Quality')])
def test_three_decision_datasets(weights,expected):
    rows=[dict(id=1,name='Budget',price=1,latency=5,quality=60,notes='cheap'),dict(id=2,name='Fast',price=3,latency=1,quality=70,notes='fast'),dict(id=3,name='Quality',price=5,latency=3,quality=95,notes='best')]
    result=rank_agents(rows,weights)
    assert result['rows'][0]['name']==expected and result['rows'][0]['score']==100
    assert all(0<=r['score']<=100 for r in result['rows'])

def test_ties_weights_and_search():
    rows=[dict(id=1,**record('Қазақша code')),dict(id=2,**record('Russian'))]
    result=rank_agents(rows,dict(price=1,latency=1,quality=1));assert set(result['winners'])=={1,2}
    with pytest.raises(ValueError):rank_agents(rows,dict(price=0,latency=0,quality=0))
    assert intelligent_search(rows,'Қазақша')[0]['id']==1
    assert not intelligent_search(rows,'unfindable')

def test_export_safety_and_history(store,uid,tmp_path):
    rows=[dict(id=1,**record('=SUM(A1)'))]
    result=rank_agents(rows,dict(price=1,latency=1,quality=1))
    for suffix in ('txt','html','json','csv'):assert Path(export_report(result,tmp_path/('report.'+suffix))).is_file()
    assert "'=SUM(A1)" in (tmp_path/'report.csv').read_text('utf-8-sig')
    store.audit(uid,'comparison','Result',result)
    assert store.history(uid,'SUM','comparison')[0]['payload']['rows'][0]['name']=='=SUM(A1)'

def test_email_tls_and_recipient_validation():
    cfg=dict(host='smtp.example.test',port=587,sender='from@example.test',user='from@example.test')
    client=MagicMock();client.__enter__.return_value=client;client.send_message.return_value={}
    with patch('smtplib.SMTP',return_value=client):
        send_mail(cfg,'app-password','to@example.test','Report','body',b'{}')
        client.starttls.assert_called_once();client.login.assert_called_once();client.send_message.assert_called_once()
    with pytest.raises(ValueError):send_mail(cfg,'secret','x@example.test\r\nBcc: evil@example.test','Report','body')
