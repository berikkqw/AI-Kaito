"""Send a synthetic read/edit/test/done session through the installed local relay."""
import argparse,json,os,subprocess,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser();parser.add_argument('--relay',default=str(ROOT/'dist/island/DoAI/relay/DoAIRelay.exe'));parser.add_argument('--permission',action='store_true');args=parser.parse_args()
directory=ROOT/'.test-data'/'fake-agent';directory.mkdir(parents=True,exist_ok=True)
file=directory/'example.txt';file.write_text('before\n',encoding='utf-8')
base={'session_id':'doai-fixture-'+str(int(time.time())),'cwd':str(directory)}
def send(event,**values):
    payload=dict(base,hook_event_name=event,**values)
    result=subprocess.run([args.relay,'--doai-owned-hook-v1'],input=json.dumps(payload).encode(),capture_output=True,timeout=65,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    if result.stdout:print(result.stdout.decode())
    time.sleep(.4)
send('SessionStart')
send('PreToolUse',tool_name='Read',tool_use_id='read',tool_input={'file_path':str(file)})
if args.permission:send('PermissionRequest',tool_name='Read',tool_input={'file_path':str(file)})
send('PreToolUse',tool_name='Edit',tool_use_id='edit',tool_input={'file_path':str(file),'old_string':'before','new_string':'after'})
file.write_text('after\n',encoding='utf-8')
send('PostToolUse',tool_name='Edit',tool_use_id='edit',tool_input={'file_path':str(file),'old_string':'before','new_string':'after'})
send('PreToolUse',tool_name='Bash',tool_use_id='test',tool_input={'command':'pytest','description':'Synthetic test status — no command executed'})
send('PostToolUse',tool_name='Bash',tool_use_id='test',tool_input={'command':'pytest'})
send('Stop',last_assistant_message='Synthetic session completed. One example file changed, tests step reached.')
