import base64
import copy
import json
import time
import pytest
from doai.services.adapters import GenericAgentAdapter
from doai.services.updates import verify_manifest
from doai.services.sessions import SessionStore


def test_read_only_adapter_cannot_forward_permission_requests():
    adapter=GenericAgentAdapter()
    with pytest.raises(ValueError):adapter.normalize({'session_id':'s','event':'PermissionRequest'})
    event=adapter.normalize({'session_id':'s','event':'action','step':'edit','tool_name':'Edit','tool_input':{'file_path':'secret'},'agent':'Example'})
    assert event['tool_name']=='ObservedEdit' and 'file_path' not in event['tool_input']
    assert event['session_id']=='generic:s'


def test_signed_manifest_rejects_tampering_and_non_https():
    from pathlib import Path
    fixture=json.loads((Path(__file__).parent/'fixtures/release_signatures.json').read_text())
    modulus=fixture['modulus'];envelope,insecure=fixture['envelopes'];payload=envelope['payload']
    assert verify_manifest(envelope,modulus)==payload
    tampered=copy.deepcopy(envelope);tampered['payload']['version']='9.0.0'
    with pytest.raises(ValueError):verify_manifest(tampered,modulus)
    with pytest.raises(ValueError):verify_manifest(insecure,modulus)


def test_secret_files_never_snapshotted(tmp_path):
    file=tmp_path/'.env';file.write_text('EXAMPLE_SECRET=private\n')
    store=SessionStore(tmp_path/'history.db')
    store.consume(dict(session_id='s',cwd=str(tmp_path),hook_event_name='PreToolUse',tool_name='Edit',tool_use_id='e',tool_input={'file_path':str(file)}))
    assert not store.snapshots


def test_question_action_reaches_relay(qt_app):
    from doai.island import IslandController
    from threading import Event
    bridge=IslandController(qt_app,integration=False)
    class Relay:
        def __init__(self):self.answers=[]
        def answer(self,*values):self.answers.append(values)
    relay=Relay();bridge.relay=relay
    bridge.present_request(dict(id='q',relay_id='relay-q',text='Choose',questions=[{'question':'Which?'}],hook_event={'session_id':'s','tool_input':{'questions':[{'question':'Which?'}],'extra':'preserved'}},event=Event(),deadline=time.monotonic()+60))
    bridge.action('question_answer',json.dumps({'id':'q','answers':{'Which?':'Compact'}}))
    output=relay.answers[0][1]['hookSpecificOutput']
    assert output['updatedInput']['extra']=='preserved' and output['updatedInput']['answers']=={'Which?':'Compact'}
    assert not bridge.approval
    bridge.clock.stop();bridge.pool.waitForDone(5000);qt_app.processEvents()


def test_weekly_files_count_repeat_edits_in_the_correct_week(tmp_path):
    from datetime import datetime,timezone
    from doai.services.sessions import weekly_recap
    start=datetime(2026,10,19,tzinfo=timezone.utc).timestamp()
    store=SessionStore(tmp_path/'sessions.db')
    base={'session_id':'long','cwd':str(tmp_path)}
    store.consume(dict(base,hook_event_name='SessionStart'),start-100)
    for token,when in [('before',start-50),('inside',start+50)]:
        store.consume(dict(base,hook_event_name='PostToolUse',tool_name='Edit',tool_use_id=token,tool_input={'file_path':str(tmp_path/'repeated.txt'),'old_string':'a','new_string':'b'}),when)
    row=store.consume(dict(base,hook_event_name='Stop'),start+100)
    recap=weekly_recap([row],datetime(2026,10,26,8,tzinfo=timezone.utc))
    assert recap['files']==1 and recap['lines']==2
