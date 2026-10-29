import copy
import json
import time
from datetime import datetime,timezone
import pytest
from doai.services.hooks import merge,plan,MARKER
from doai.services.sessions import SessionStore,weekly_recap
from doai.services.relay_server import RelayServer


def test_hook_install_uninstall_preserves_user_entries_and_statusline(tmp_path):
    existing={'theme':'dark','hooks':{'PreToolUse':[{'matcher':'Read','hooks':[{'type':'command','command':'python.exe','args':['mine.py']}]}]},'statusLine':{'type':'command','command':'my-status'}}
    original=copy.deepcopy(existing)
    args=['relay.py',MARKER]
    installed=merge(existing,'python.exe',True,args)
    assert existing==original
    assert merge(installed,'python.exe',True,args)==installed
    assert merge(installed,'python.exe',False,args)==original
    path=tmp_path/'settings.json';path.write_text(json.dumps(existing))
    proposal=plan(path,'python.exe',True,args)
    assert MARKER in proposal.diff
    path.write_text('{}')
    with pytest.raises(ValueError,match='hooks_conflict'):proposal.apply()
    path.write_bytes(proposal.original);proposal.apply()
    assert list(tmp_path.glob('*.doai-backup-*'))


def test_events_track_diff_steps_and_duplicate_post_is_ignored(tmp_path):
    store=SessionStore(tmp_path/'sessions.db')
    target=tmp_path/'a.py';target.write_text('old\n')
    base=dict(session_id='s',cwd=str(tmp_path),tool_name='Edit',tool_use_id='one',tool_input={'file_path':str(target),'old_string':'old','new_string':'new'})
    store.consume(dict(base,hook_event_name='SessionStart'),100)
    store.consume(dict(base,hook_event_name='PreToolUse'),101)
    target.write_text('new\n')
    row=store.consume(dict(base,hook_event_name='PostToolUse'),102)
    assert row['step']==1 and row['added']==1 and row['removed']==1
    assert '-old' in row['diff'] and '+new' in row['diff']
    again=store.consume(dict(base,hook_event_name='PostToolUse'),103)
    assert again['added']==1
    done=store.consume(dict(base,hook_event_name='Stop',last_assistant_message='Finished'),110)
    assert done['step']==3 and done['periods']==[[100,110]]
    assert not done['active']


def test_recap_clips_intervals_to_week_and_counts_unique_files():
    now=datetime(2026,10,26,8,tzinfo=timezone.utc)
    monday=datetime(2026,10,19,tzinfo=timezone.utc).timestamp()
    sessions=[dict(periods=[[monday-60,monday+120]],metrics=[dict(time=monday+30,files=['a'],added=2,removed=1,commands=3),dict(time=monday-30,files=['outside'],commands=99)],agent='Claude Code',project='P')]
    recap=weekly_recap(sessions,now)
    assert recap['seconds']==120 and recap['files']==1 and recap['sessions']==1
    assert recap['topProject']=='P'
    assert recap['commands']==3 and recap['lines']==3


def test_relay_authentication_decisions_and_stale_ui_fail_open():
    import http.client
    events=[]
    server=RelayServer('test-token',lambda e,i:events.append((e,i)),timeout=1)
    port=server.start()
    def request(method,path,payload=None,token='test-token'):
        client=http.client.HTTPConnection('127.0.0.1',port,timeout=1)
        client.request(method,path,json.dumps(payload).encode() if payload else None,{'Authorization':'Bearer '+token})
        response=client.getresponse();result=(response.status,json.loads(response.read()));client.close();return result
    try:
        event={'session_id':'s','hook_event_name':'PermissionRequest','tool_name':'Bash','tool_input':{'command':'echo test'}}
        assert request('POST','/event',event,'wrong')[0]==403
        pending=request('POST','/event',event)[1]['pending']
        server.answer(pending,{'hookSpecificOutput':{'hookEventName':'PermissionRequest','decision':{'behavior':'deny'}}})
        assert request('GET','/decision/'+pending)[1]['hookSpecificOutput']['decision']['behavior']=='deny'
        server.heartbeat=time.monotonic()-5
        assert request('POST','/event',event)[1]=={}
    finally:server.close()
