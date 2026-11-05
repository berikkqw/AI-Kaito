"""Fast fail-open Claude Code relay: only Python's standard library is imported."""
import http.client
import json
import os
import sys
import time
from pathlib import Path


def main():
    try:
        root=Path(os.environ.get('DOAI_DATA_DIR') or Path(os.environ.get('APPDATA',Path.home()))/'DoAI')
        runtime=json.loads((root/'relay.json').read_text())
        port=runtime['port']
        if type(port) is not int or not 1<=port<=65535:return 0
        # Credential Manager target is fixed; no token is stored in settings.json.
        if getattr(sys,'frozen',False):
            from doai.platform_win import relay_credential
        else:
            sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
            from doai.platform_win import relay_credential
        token=relay_credential()
        if not token:return 0
        raw=sys.stdin.buffer.read(2*1024*1024+1)
        if len(raw)>2*1024*1024:return 0
        event=json.loads(raw.decode('utf-8-sig'))
        # Capture only the originating foreground window identity, never keystrokes.
        from doai.platform_win import foreground_identity
        event['terminal']=foreground_identity()
        status='--statusline' in sys.argv
        if status:event['hook_event_name']='StatusLine'
        def request(method,path,body=None):
            conn=http.client.HTTPConnection('127.0.0.1',port,timeout=.18)
            try:
                conn.request(method,path,body,{'Authorization':'Bearer '+token,'Content-Type':'application/json'})
                response=conn.getresponse()
                return json.loads(response.read(1024*1024)) if response.status==200 else {}
            finally:conn.close()
        result=request('POST','/event',json.dumps(event).encode())
        deadline=time.monotonic()+min(60,max(1,result.get('timeout',60)))
        identifier=result.get('pending')
        while identifier and result.get('pending') and time.monotonic()<deadline:
            time.sleep(.1)
            result=request('GET','/decision/'+identifier)
        if status:
            print('Do AI')
        elif result and not result.get('pending'):
            print(json.dumps(result))
    except Exception:
        pass
    return 0


if __name__=='__main__':raise SystemExit(main())
