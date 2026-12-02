"""Native compact chat controller; all network work runs off the Qt thread."""
from concurrent.futures import ThreadPoolExecutor
import time
from PySide6.QtCore import QObject, Signal, QTimer
from ..config import save_config
from .messenger_clients import CLIENTS, LoginRequired, MessengerFailure, instagram_failure, secret_path

SERVICES=tuple(CLIENTS)

def connection_help(key,language):
    index={'kk':0,'ru':1,'en':2}.get(language,0)
    rows={
        'messenger_twofactor':('Аутентификатордағы немесе Instagram жіберген 6 таңбалы кодты енгізіңіз.','Введите шестизначный код из приложения-аутентификатора или от Instagram.','Enter the six-digit code from your authenticator or Instagram.'),
        'messenger_invalid_code':('Код 6–8 цифрдан тұруы керек.','Код должен содержать 6–8 цифр.','The code must contain 6–8 digits.'),
        'messenger_code_rejected':('Код қабылданбады. Жаңа кодты тексеріп қайта енгізіңіз.','Код не принят. Проверьте и введите новый код.','The code was rejected. Check and enter a fresh code.'),
        'messenger_bad_credentials':('Логин немесе құпиясөз қабылданбады. Деректерді тексеріп қайта кіріңіз.','Instagram не принял логин или пароль. Проверьте данные и войдите снова.','Instagram rejected the username or password. Check them and sign in again.'),
        'messenger_session_expired':('Сессия аяқталды. Instagram-ға қайта кіріңіз.','Сессия истекла. Войдите в Instagram снова.','The session expired. Sign in to Instagram again.'),
        'messenger_challenge':('Instagram қосымшасын телефонда ашып, кіруді өзіңіз растаңыз. Содан кейін «Қайталау» басыңыз. Код не хабарлама міндетті түрде жіберілмейді.','Откройте Instagram на телефоне и подтвердите вход. Затем нажмите «Повторить». Instagram не всегда присылает код или уведомление.','Open Instagram on your phone and approve the login, then press Retry. Instagram may not send a code or notification.'),
        'messenger_rate_limited':('Instagram уақытша шектеу қойды. 5 минут күтіп, қайта көріңіз.','Instagram временно ограничил запросы. Подождите 5 минут и повторите.','Instagram temporarily limited requests. Wait five minutes before retrying.'),
        'messenger_network_timeout':('Сервиске қосылу уақыты өтті. Интернетті тексеріп, қайта көріңіз.','Сервис не ответил вовремя. Проверьте интернет и повторите.','The service timed out. Check your connection and retry.'),
        'messenger_connection_error':('Қосылмады. Интернетті және Instagram қосымшасындағы кіру ескертуін тексеріңіз.','Не удалось подключиться. Проверьте интернет и предупреждения о входе в Instagram.','Could not connect. Check your internet and any login notices in Instagram.'),
    }
    return rows.get(key,('','',''))[index]

class MessengerHub(QObject):
    completed=Signal(str,object)
    def __init__(self,bridge):
        super().__init__();self.bridge=bridge;self.closed=False
        from .social_browser import SocialBrowser
        self.web=SocialBrowser(bridge)
        self.enabled=list(bridge.config.messenger_services);self.selected='whatsapp'
        self.clients={};self.workers={};self.states={};self.next_poll={};self.voice_callbacks={}
        for service in SERVICES:
            self.states[service]=dict(status='off',stage='login',busy=False,operation='',error='',qr='',chats=[],chat='',title='',messages=[],draft='',sent=0,retry_until=0.)
            self.workers[service]=ThreadPoolExecutor(max_workers=1,thread_name_prefix='DoAI-'+service)
        self.completed.connect(self.finish)
        self.timer=QTimer(self);self.timer.setInterval(3000);self.timer.timeout.connect(self.poll)
        if bridge.integration:self.timer.start();QTimer.singleShot(1500,self.restore)

    def snapshot(self):
        service=self.bridge.tab if self.bridge.tab in SERVICES else self.selected
        state=dict(self.states[service])
        session=self.web.sessions.get(service)
        if service=='telegram' and session and session.chat_ready and state['status']!='connected':
            if session.sent!=state.get('webSent',0):
                self.states[service].update(webSent=session.sent,draft='');state['draft']=''
            state.update(chat=session.selected_chat,messages=session.messages,busy=session.sending,sent=session.sent,error=session.error,title=next((c['name'] for c in session.chats if c['id']==session.selected_chat),''))
        return dict(service=service,web=self.web.snapshot(),help=connection_help(state['error'],self.bridge.config.language),retryAfter=max(0,int(state['retry_until']-time.monotonic())),**state)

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
        if operation!='disconnect' and time.monotonic()<state['retry_until']:return False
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
                elif operation=='voice_read':
                    lines=[]
                    for chat in fields['chats'][:3]:
                        incoming=[m['text'] for m in client.messages(chat['id']) if not m.get('mine')][-3:]
                        lines.append(chat['name']+': '+(' '.join(incoming)[:2000] or fields['empty']))
                    result['speech']='\n'.join(lines) or fields['empty']
                elif operation=='read':result['messages']=client.messages(fields['chat'])
                elif operation=='send':result['message']=client.send(fields['chat'],fields['text'])
            except LoginRequired as exc:result.update(stage=exc.stage,qr=exc.qr,error=exc.error,retry_after=exc.retry_after)
            except MessengerFailure as exc:result.update(error='messenger_send_unknown' if operation=='send' else exc.code,retry_after=exc.retry_after)
            except Exception as exc:
                # Do not expose request URLs, tokens, message bodies or passwords in errors/logs.
                result['error']='messenger_send_unknown' if operation=='send' else 'messenger_connection_error'
                if service=='instagram' and operation!='send':
                    failure=instagram_failure(exc)
                    result['error']=failure.error if isinstance(failure,LoginRequired) else failure.code
                    result['retry_after']=failure.retry_after
                    if isinstance(failure,LoginRequired):result['stage']=failure.stage
                elif type(exc).__name__ in ('LoginRequired','ClientLoginRequired'):result['stage']='login'
            self.completed.emit(service,result)
        self.workers[service].submit(work)
        return True

    def read_aloud(self,service,language,callback):
        state=self.states.get(service,{})
        if state.get('status')!='connected' or state.get('error') or state.get('busy'):
            callback({'kk':'Қосылым дайын емес.','ru':'Подключение не готово.','en':'Connection is not ready.'}[language]);return
        chats=[dict(c) for c in state['chats'] if c.get('unread',0)>0][:3]
        empty={'kk':'Оқылмаған хабарлама жоқ.','ru':'Нет непрочитанных сообщений.','en':'No unread messages.'}[language]
        if not chats:callback(empty);return
        self.voice_callbacks[service]=callback
        if not self.submit(service,'voice_read',{'chats':chats,'empty':empty}):self.voice_callbacks.pop(service,None);callback(empty)

    def finish(self,service,result):
        if self.closed:return
        s=self.states[service];s['busy']=False;s['error']=result.get('error','')
        s['retry_until']=time.monotonic()+max(0,min(600,int(result.get('retry_after',0))))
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
                    if hasattr(self.bridge,'important_chat_update'):self.bridge.important_chat_update(service,old,result['chats'])
                    s['chats']=result['chats']
                    selected=next((c for c in s['chats'] if c['id']==s['chat']),None)
                    if selected:s['title']=selected['name']
                if result.get('chat')==s['chat']:
                    if 'messages' in result:s['messages']=result['messages']
                    if 'message' in result:
                        s['messages']=(s['messages']+[result['message']])[-50:];s['draft']='';s['sent']+=1

            if before!=self.enabled:
                self.bridge.config.messenger_services=list(self.enabled);save_config(self.bridge.config)
        self.next_poll[service]=max(s['retry_until'],time.monotonic()+(45 if service=='instagram' else 6))
        if result.get('op')=='voice_read':
            callback=self.voice_callbacks.pop(service,None)
            if callback:callback(result.get('speech') or self.bridge.text(result.get('error','messenger_connection_error')))
        self.bridge.changed.emit()

    def poll(self):
        retry_changed=False
        for service,s in self.states.items():
            if s['retry_until']:
                retry_changed=True
                if time.monotonic()>=s['retry_until']:s['retry_until']=0.
            if time.monotonic()<self.next_poll.get(service,0):continue
            if s['status']=='connected':self.submit(service,'poll',{'chat':s['chat']})
            elif service=='whatsapp' and s['stage']=='qr' and s['status']=='login':self.submit(service,'connect',{'resume':True})
        if retry_changed:self.bridge.changed.emit()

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
        if name=='messenger_web_open':
            self.bridge.level=3;self.web.open(service,str(data.get('url','')))
        elif name=='messenger_notifications':
            session=self.web.sessions.get('instagram')
            if not session:self.web.open('instagram',show=False);session=self.web.sessions['instagram']
            session.instagram_mode='stories' if session.instagram_mode=='notifications' else 'notifications'
            from PySide6.QtCore import QUrl
            session.view.setUrl(QUrl('https://www.instagram.com/accounts/activity/' if session.instagram_mode=='notifications' else 'https://www.instagram.com/'))
            from PySide6.QtWebEngineCore import QWebEnginePage
            session.view.page().setLifecycleState(QWebEnginePage.Active)
        elif name=='messenger_story':
            session=self.web.sessions.get('instagram')
            if session:session.open_story(str(data.get('key','')))
        elif name=='messenger_web_chat':
            session=self.web.sessions.get(service)
            if session:session.open_chat(str(data.get('id','')))
        elif name=='messenger_web_more':
            session=self.web.sessions.get(service)
            if session:session.more_chats()
        elif name=='messenger_open':self.open(service)
        elif name=='messenger_connect':self.submit(service,'connect',data)
        elif name=='messenger_disconnect':self.submit(service,'disconnect')
        elif name=='messenger_chat':self.select_chat(service,str(data.get('id','')))
        elif name=='messenger_list':
            s.update(chat='',title='',messages=[],draft='')
            session=self.web.sessions.get(service)
            if session:session.selected_chat='';session.messages=[]
        elif name=='messenger_draft':s['draft']=str(data.get('text',''))[:4000]
        elif name=='messenger_send':
            session=self.web.sessions.get(service)
            if service=='telegram' and session and session.chat_ready and s['status']!='connected':session.send_text(str(data.get('text','')))
            else:self.submit(service,'send',{'chat':data.get('chat'),'text':data.get('text','')})
        elif name=='messenger_refresh':
            session=self.web.sessions.get(service)
            if service=='telegram' and session and session.chat_ready and s['status']!='connected':session.read_chats()
            else:self.submit(service,'poll',{'chat':s['chat']}) if s['status']=='connected' else self.submit(service,'connect',{'retry':True})
        self.bridge.changed.emit()

    def shutdown(self):
        self.web.close()
        self.closed=True;self.timer.stop()
        for service,worker in self.workers.items():
            def close(key=service):
                client=self.clients.pop(key,None)
                if client:
                    try:client.close()
                    except Exception:pass
            worker.submit(close);worker.shutdown(wait=False)
