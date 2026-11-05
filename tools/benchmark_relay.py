"""Time the packaged helper and verify an official permission decision round trip."""
import json,os,secrets,statistics,subprocess,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT)]
from doai import platform_win
from doai.services.relay_server import RelayServer
directory=ROOT/'.test-data/relay-benchmark';directory.mkdir(parents=True,exist_ok=True)
token=platform_win.relay_credential() or platform_win.relay_credential(secrets.token_urlsafe(32))
assert token,'Credential Manager unavailable'
decisions=[]
def received(event,identifier):
    if identifier:
        output={'hookSpecificOutput':{'hookEventName':'PermissionRequest','decision':{'behavior':'deny'}}}
        server.answer(identifier,output);decisions.append(event)
server=RelayServer(token,received);port=server.start()
(directory/'relay.json').write_text(json.dumps({'port':port}))
env=dict(os.environ,DOAI_DATA_DIR=str(directory))
exe=ROOT/'dist/island/DoAI/relay/DoAIRelay.exe'
def run(kind):
    start=time.perf_counter()
    process=subprocess.run([str(exe),'--doai-owned-hook-v1'],input=json.dumps({'session_id':'benchmark','hook_event_name':kind,'tool_name':'Read','tool_input':{'file_path':'synthetic'}}).encode(),capture_output=True,timeout=5,env=env,creationflags=subprocess.CREATE_NO_WINDOW)
    assert process.returncode==0
    return round((time.perf_counter()-start)*1000,2),process.stdout
results={}
try:
    timings=[]
    for _ in range(12):
        server.heartbeat=time.monotonic();duration,stdout=run('Notification');assert not stdout;timings.append(duration)
    results['running_ms']={'median':statistics.median(timings),'max':max(timings),'samples':timings}
    server.heartbeat=time.monotonic();duration,stdout=run('PermissionRequest')
    assert json.loads(stdout)['hookSpecificOutput']['decision']['behavior']=='deny'
    results['permission_roundtrip_ms']=duration
finally:server.close()
timings=[run('Notification')[0] for _ in range(12)]
results['closed_ms']={'median':statistics.median(timings),'max':max(timings),'samples':timings}
target=ROOT/'artifacts/island/relay-performance.json';target.parent.mkdir(parents=True,exist_ok=True);target.write_text(json.dumps(results,indent=2))
print(json.dumps(results),flush=True)
