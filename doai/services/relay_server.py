"""Authenticated loopback transport. HTTP threads never wait for human decisions."""
import json
import queue
import secrets
import threading
import time
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


class RelayServer:
    def __init__(self,token,on_event,timeout=60):
        self.token,self.on_event,self.timeout=token,on_event,timeout
        self.heartbeat=time.monotonic()
        self.pending={}
        self.lock=threading.Lock()
        self.events=queue.Queue(maxsize=512)
        owner=self
        class Handler(BaseHTTPRequestHandler):
            def log_message(self,*args):pass
            def respond(self,value,status=200):
                body=json.dumps(value).encode()
                self.send_response(status);self.send_header('Content-Type','application/json');self.send_header('Content-Length',str(len(body)));self.end_headers()
                try:self.wfile.write(body)
                except OSError:pass
            def authorized(self):
                return secrets.compare_digest(self.headers.get('Authorization',''),'Bearer '+owner.token)
            def do_POST(self):
                if not self.authorized():self.respond({},403);return
                if self.path!='/event' or time.monotonic()-owner.heartbeat>1.5:self.respond({});return
                try:
                    length=int(self.headers.get('Content-Length','0'))
                    if not 0<length<=2*1024*1024:raise ValueError()
                    self.connection.settimeout(.25)
                    event=json.loads(self.rfile.read(length))
                    if not isinstance(event,dict):raise ValueError()
                    if event.get('adapter_event'):
                        from .adapters import GenericAgentAdapter
                        event=GenericAgentAdapter().normalize(event)
                    identifier=''
                    with owner.lock:
                        owner.pending={k:v for k,v in owner.pending.items() if v['deadline']>time.monotonic()}
                        if len(owner.pending)>=128:raise ValueError()
                    if event.get('hook_event_name')=='PermissionRequest' or (event.get('hook_event_name')=='PreToolUse' and event.get('tool_name')=='AskUserQuestion'):
                        identifier=str(uuid.uuid4())
                        with owner.lock:owner.pending[identifier]={'deadline':time.monotonic()+owner.timeout,'result':None}
                    owner.events.put_nowait((event,identifier))
                    self.respond({'pending':identifier,'timeout':owner.timeout} if identifier else {})
                except (ValueError,queue.Full,OSError):
                    if 'identifier' in locals():
                        with owner.lock:owner.pending.pop(identifier,None)
                    self.respond({})
            def do_GET(self):
                if not self.authorized():self.respond({},403);return
                identifier=self.path.removeprefix('/decision/')
                with owner.lock:
                    item=owner.pending.get(identifier)
                    if not item or time.monotonic()>=item['deadline'] or time.monotonic()-owner.heartbeat>1.5:
                        owner.pending.pop(identifier,None);value={}
                    elif item['result'] is not None:
                        value=item['result'];owner.pending.pop(identifier,None)
                    else:value={'pending':identifier}
                self.respond(value)
        self.http=ThreadingHTTPServer(('127.0.0.1',0),Handler)
        self.http.daemon_threads=True
        self.stopped=threading.Event()

    def start(self):
        threading.Thread(target=self.http.serve_forever,daemon=True,name='DoAI-relay').start()
        threading.Thread(target=self.consume,daemon=True,name='DoAI-events').start()
        return self.http.server_port

    def consume(self):
        while not self.stopped.is_set():
            try:event,identifier=self.events.get(timeout=.25)
            except queue.Empty:continue
            try:self.on_event(event,identifier)
            except Exception:
                if identifier:self.answer(identifier,{})

    def answer(self,identifier,output):
        with self.lock:
            item=self.pending.get(identifier)
            if item and time.monotonic()<item['deadline']:item['result']=output

    def close(self):
        self.stopped.set()
        self.http.shutdown();self.http.server_close()
