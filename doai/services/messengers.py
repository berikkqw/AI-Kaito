"""Native compact chat controller; all network work runs off the Qt thread."""
from concurrent.futures import ThreadPoolExecutor
import time
from PySide6.QtCore import QObject, Signal, QTimer
from ..config import save_config
from .messenger_clients import CLIENTS, LoginRequired, secret_path

SERVICES=tuple(CLIENTS)

class MessengerHub(QObject):
    completed=Signal(str,object)
    def __init__(self,bridge):
        super().__init__();self.bridge=bridge;self.closed=False
        self.enabled=list(bridge.config.messenger_services);self.selected='whatsapp'
        self.clients={};self.workers={};self.states={};self.next_poll={}
        for service in SERVICES:
            self.states[service]=dict(status='off',stage='login',busy=False,operation='',error='',qr='',chats=[],chat='',title='',messages=[],draft='',sent=0)
            self.workers[service]=ThreadPoolExecutor(max_workers=1,thread_name_prefix='DoAI-'+service)
        self.completed.connect(self.finish)
        self.timer=QTimer(self);self.timer.setInterval(3000);self.timer.timeout.connect(self.poll)
        if bridge.integration:self.timer.start();QTimer.singleShot(1500,self.restore)

    def snapshot(self):
        service=self.bridge.tab if self.bridge.tab in SERVICES else self.selected
        return dict(service=service,**self.states[service])

    def open(self,service):
        if service not in SERVICES:return
        self.selected=service;self.bridge.tab=service;self.bridge.page='';self.bridge.level=3
        self.bridge.changed.emit()

    def restore(self):
        if self.closed:return
        for service in self.enabled:self.submit(service,'connect',{'resume':True})

    def submit(self,service,operation,fields=None):
        if service not in SERVICES or self.closed:return False
        state=self.states[service]
        if state['busy']:return False
        fields=dict(fields or {})
        if operation in ('read','send'):
            if state['status']!='connected' or fields.get('chat') not in {r['id'] for r in state['chats']}:return False
        if operation=='send' and (not fields.get('text','').strip() or len(fields['text'])>4000):return False
        state['busy']=True;state['operation']=operation;state['error']='';self.bridge.changed.emit()
        def work():
            result={'op':operation,'chat':fields.get('chat','')}
            try:
                client=self.clients.get(service)
                if client is None:client=self.clients[service]=CLIENTS[service]()
                if operation=='disconnect':
                    client.close();self.clients.pop(service,None);secret_path(service).unlink(missing_ok=True)
                elif operation=='connect':
                    client.connect(fields);result['chats']=client.chats()
                elif operation=='poll':
                    result['chats']=client.chats()
                    if fields.get('chat'):result['messages']=client.messages(fields['chat'])
                elif operation=='read':result['messages']=client.messages(fields['chat'])
                elif operation=='send':result['message']=client.send(fields['chat'],fields['text'])
            except LoginRequired as exc:result.update(stage=exc.stage,qr=exc.qr)
            except Exception as exc:
                # Do not expose request URLs, tokens, message bodies or passwords in errors/logs.
                result['error']='messenger_send_unknown' if operation=='send' else 'messenger_connection_error'
                if type(exc).__name__ in ('ChallengeRequired','LoginRequired','ClientLoginRequired'):
                    result['stage']='challenge' if service=='instagram' else 'login'
            self.completed.emit(service,result)
        self.workers[service].submit(work)
        return True

    def finish(self,service,result):
        if self.closed:return
        s=self.states[service];s['busy']=False;s['error']=result.get('error','')
        if 'stage' in result:
            s['stage']=result['stage'];s['status']='login'
            if result.get('qr'):s['qr']=result['qr']
        elif not s['error']:
            before=list(self.enabled)
            if result['op']=='disconnect':
                s.update(status='off',stage='login',chats=[],messages=[],chat='',title='',qr='',draft='')
                if service in self.enabled:self.enabled.remove(service)
            else:
                s.update(status='connected',qr='')
                if service not in self.enabled:self.enabled.append(service)
                if 'chats' in result:
                    old={c['id']:c for c in s['chats']}
                    for c in result['chats']:
                        if service=='whatsapp' and c['id'] in old:
                            previous=old[c['id']]
                            c['unread']=previous['unread']+int(c.get('activity')!=previous.get('activity') and c['id']!=s['chat'])
                    s['chats']=result['chats']
                if result.get('chat')==s['chat']:
                    if 'messages' in result:s['messages']=result['messages']
                    if 'message' in result:
                        s['messages']=(s['messages']+[result['message']])[-50:];s['draft']='';s['sent']+=1

            if before!=self.enabled:
                self.bridge.config.messenger_services=list(self.enabled);save_config(self.bridge.config)
        self.next_poll[service]=time.monotonic()+(45 if service=='instagram' else 6)
        self.bridge.changed.emit()

    def poll(self):
        for service,s in self.states.items():
            if time.monotonic()<self.next_poll.get(service,0):continue
            if s['status']=='connected':self.submit(service,'poll',{'chat':s['chat']})
            elif service=='whatsapp' and s['stage']=='qr' and s['status']=='login':self.submit(service,'connect',{'resume':True})

    def select_chat(self,service,identifier):
        s=self.states.get(service)
        if not s or s['busy']:return
        chat=next((c for c in s['chats'] if c['id']==identifier),None)
        if not chat:return
        chat['unread']=0
        s.update(chat=identifier,title=chat['name'],messages=[],draft='')
        self.submit(service,'read',{'chat':identifier})

    def action(self,name,data):
        service=data.get('service') or self.snapshot()['service']
        if service not in SERVICES:return
        s=self.states[service]
        if name=='messenger_open':self.open(service)
        elif name=='messenger_connect':self.submit(service,'connect',data)
        elif name=='messenger_disconnect':self.submit(service,'disconnect')
        elif name=='messenger_chat':self.select_chat(service,str(data.get('id','')))
        elif name=='messenger_list':s.update(chat='',title='',messages=[],draft='')
        elif name=='messenger_draft':s['draft']=str(data.get('text',''))[:4000]
        elif name=='messenger_send':self.submit(service,'send',{'chat':data.get('chat'),'text':data.get('text','')})
        elif name=='messenger_refresh':self.submit(service,'poll',{'chat':s['chat']}) if s['status']=='connected' else self.submit(service,'connect',{})
        self.bridge.changed.emit()

    def shutdown(self):
        self.closed=True;self.timer.stop()
        for service,worker in self.workers.items():
            def close(key=service):
                client=self.clients.pop(key,None)
                if client:
                    try:client.close()
                    except Exception:pass
            worker.submit(close);worker.shutdown(wait=False)
