import json
import sys
import time
import subprocess
import pytest
from doai.services import plan_usage as usage
from doai.services import agent_catalog as agents


def test_codex_preserves_each_bucket_and_real_duration():
    raw={'rateLimits':{'primary':{'usedPercent':99}},'rateLimitsByLimitId':{
        'review':{'limitName':'Reviews','primary':{'usedPercent':10,'windowDurationMins':60}},
        'codex':{'planType':'plus','primary':{'usedPercent':22,'windowDurationMins':300,'resetsAt':time.time()+3600},'secondary':{'usedPercent':47,'windowDurationMins':10080}}}}
    result=usage.codex_plan(raw,updated=123)
    assert [b['id'] for b in result['buckets']]==['codex','review']
    assert result['buckets'][0]['windows'][0]['remaining']==78
    assert result['buckets'][1]['windows'][0]['minutes']==60
    assert result['updated']==123


@pytest.mark.parametrize('value',[None,True,float('nan'),float('inf'),-1,'22'])
def test_unknown_values_never_look_like_unused_quota(value):
    with pytest.raises(ValueError,match='quota_unavailable'):
        usage.codex_plan({'rateLimits':{'primary':{'usedPercent':value}}})


def test_reset_is_preserved_without_inventing_restored_allowance():
    result=usage.codex_plan({'rateLimits':{'primary':{'usedPercent':100,'resetsAt':time.time()-60,'windowDurationMins':300}}})
    window=result['buckets'][0]['windows'][0]
    assert window['remaining']==0 and window['resets']<time.time()
    assert usage.claude_plan(None)['buckets']==[]
    assert usage.claude_plan({'five_hour':None})['buckets']==[]


def test_statusline_handles_null_and_carries_reset_times(tmp_path):
    from doai.services.sessions import SessionStore
    store=SessionStore(tmp_path/'history.db')
    event=dict(session_id='test',hook_event_name='StatusLine')
    assert store.consume(dict(event,rate_limits=None))['usage']==-1
    result=store.consume(dict(event,rate_limits={'five_hour':{'used_percentage':36,'resets_at':time.time()+3600}}))
    assert result['plan']['buckets'][0]['windows'][0]['remaining']==64
    assert result['weekly_usage']==-1


def fake_server(tmp_path,body):
    path=tmp_path/'server.py';path.write_text(body,encoding='utf-8')
    return [sys.executable,str(path)]


def test_stdio_handshake_reads_only_usage_and_exits(tmp_path,monkeypatch):
    script="""import json,sys
request=json.loads(sys.stdin.readline())
assert request['method']=='initialize'
print(json.dumps({'id':request['id'],'result':{}}),flush=True)
assert json.loads(sys.stdin.readline())['method']=='initialized'
request=json.loads(sys.stdin.readline())
assert request['method']=='account/rateLimits/read'
print(json.dumps({'id':request['id'],'result':{'rateLimits':{'primary':{'usedPercent':25,'windowDurationMins':300}}}}),flush=True)
sys.stdin.read()
"""
    spawned=[];original=subprocess.Popen
    def popen(*args,**kwargs):
        process=original(*args,**kwargs);spawned.append(process);return process
    monkeypatch.setattr(usage.subprocess,'Popen',popen)
    assert usage.read_codex(timeout=5,command=fake_server(tmp_path,script))['buckets'][0]['windows'][0]['remaining']==75
    assert all(p.poll() is not None for p in spawned)


def test_timeout_kills_only_owned_process(tmp_path,monkeypatch):
    spawned=[];original=subprocess.Popen
    def popen(*args,**kwargs):
        process=original(*args,**kwargs);spawned.append(process);return process
    monkeypatch.setattr(usage.subprocess,'Popen',popen)
    with pytest.raises(ValueError,match='quota_timeout'):
        usage.read_codex(timeout=.15,command=fake_server(tmp_path,'import time;time.sleep(10)'))
    assert spawned[0].poll() is not None


def test_unknown_agent_and_escaping_package_bin_are_rejected(tmp_path,monkeypatch):
    monkeypatch.setenv('APPDATA',str(tmp_path))
    monkeypatch.setenv('LOCALAPPDATA',str(tmp_path/'local'))
    monkeypatch.setattr(agents.Path,'home',lambda:tmp_path)
    monkeypatch.setattr(agents.shutil,'which',lambda command:str(tmp_path/'node.exe') if command=='node.exe' else None)
    base=tmp_path/'npm/node_modules/@google/gemini-cli';base.mkdir(parents=True)
    script=tmp_path/'outside.js';script.write_text('')
    (base/'package.json').write_text(json.dumps({'bin':{'gemini':str(script)}}))
    with pytest.raises(ValueError):agents.command_for('gemini')
    with pytest.raises(ValueError):agents.command_for('powershell;bad')
    (base/'package.json').write_text('[]')
    with pytest.raises(ValueError):agents.command_for('gemini')


def test_catalog_config_and_launcher_do_not_replace_chat(qt_app,tmp_path):
    from doai.config import load_config
    from doai.island import IslandController
    path=tmp_path/'config.json';path.write_text(json.dumps({'catalog_agents':['codex','bad','codex',{}],'monitor_codex':'true'}))
    config=load_config(path)
    assert config.catalog_agents==['codex'] and not config.monitor_codex
    bridge=IslandController(qt_app,integration=False)
    try:
        before=bridge.config.active_agent
        bridge.action('catalog_toggle',json.dumps({'id':'gemini'}))
        bridge.action('select_agent',json.dumps({'id':'catalog_gemini'}))
        assert bridge.config.active_agent==before
        bridge.action('pin');assert bridge.state['pinned']
        bridge.action('collapse');assert not bridge.state['pinned']
        assert any(a['id']=='catalog_gemini' for a in bridge.agent_cards())
        bridge.action('cycle_tab',json.dumps({'direction':1}))
        assert bridge.level==3 and bridge.tab in bridge.config.dock_tabs
    finally:
        bridge.clock.stop();bridge.pool.waitForDone(5000);qt_app.processEvents()


def test_latest_plan_and_expired_windows_do_not_show_available_quota(qt_app):
    from doai.island import IslandController
    bridge=IslandController(qt_app,integration=False)
    try:
        old=usage.claude_plan({'five_hour':{'used_percentage':10,'resets_at':time.time()+3600}},updated=100)
        new=usage.claude_plan({'five_hour':{'used_percentage':80,'resets_at':time.time()-1}},updated=200)
        bridge.sessions=[dict(agent='Claude Code',updated=100,plan=old),dict(agent='Claude Code',updated=200,plan=new)]
        assert bridge.plan_data()['claude']==new
        assert bridge.agent_cards()[0]['usage']==-1
        bridge.sessions.append(dict(agent='Claude Code',updated=300,plan=usage.claude_plan(None,updated=300)))
        assert bridge.plan_data()['claude']['buckets']==[]
    finally:
        bridge.clock.stop();bridge.pool.waitForDone(5000);qt_app.processEvents()
