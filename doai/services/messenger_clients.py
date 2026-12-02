"""Native messaging adapters. Called only on each service's serial worker thread.

No browser, DOM automation, message logging or automatic outgoing messages.
"""
import asyncio
import base64
import json
import os
from pathlib import Path
import secrets
import socket
import subprocess
import sys
import time
from urllib.parse import quote, urlsplit

import requests
from ..config import data_dir
from ..platform_win import read_secret, write_secret


class LoginRequired(Exception):
    def __init__(self, stage='login', qr='', error='', retry_after=0):
        self.stage, self.qr, self.error, self.retry_after = stage, qr, error, retry_after


class MessengerFailure(Exception):
    def __init__(self, code, retry_after=0):
        self.code, self.retry_after = code, retry_after
        super().__init__(code)


def instagram_failure(error):
    """Typed failures only: never surface response bodies or account secrets."""
    name=type(error).__name__
    if name=='TwoFactorRequired':return LoginRequired('twofactor',error='messenger_twofactor')
    if name in ('BadPassword','BadCredentials'):return LoginRequired('login',error='messenger_bad_credentials')
    if name in ('LoginRequired','ClientLoginRequired'):return LoginRequired('login',error='messenger_session_expired')
    if any(value in name for value in ('Challenge','Captcha','RecoveryForm','NewPasswordForm')):
        return LoginRequired('challenge',error='messenger_challenge')
    if name in ('PleaseWaitFewMinutes','RateLimitError','FeedbackRequired'):
        return MessengerFailure('messenger_rate_limited',300)
    if name in ('ClientConnectionError','ConnectTimeout','ReadTimeout','Timeout','ConnectionError','ProxyError'):
        return MessengerFailure('messenger_network_timeout',15)
    return MessengerFailure('messenger_connection_error')


def secret_path(service):
    return data_dir()/'messenger-native'/(service+'.secret')


def load(service):
    raw = read_secret(secret_path(service))
    return json.loads(raw) if raw else {}


def save(service, value):
    write_secret(secret_path(service), json.dumps(value))


def row(identifier, name, preview='', unread=0):
    return dict(id=str(identifier), name=str(name), preview=str(preview)[:500], unread=int(unread or 0))


def message(identifier, text, mine=False):
    return dict(id=str(identifier), text=str(text)[:8000], mine=bool(mine))


class TelegramClient:
    def __init__(self):
        self.client = None
        self.loop = None
        self.settings = {}
        self.phone = ''

    def call(self, awaitable):
        return self.loop.run_until_complete(asyncio.wait_for(awaitable, 25))

    def connect(self, fields):
        from telethon import TelegramClient as Client
        from telethon.sessions import StringSession
        from telethon.errors import SessionPasswordNeededError
        if not self.loop:
            self.loop = asyncio.new_event_loop()
            asyncio.set_event_loop(self.loop)
        if not self.client:
            self.settings = load('telegram')
            if fields.get('api_id') and fields.get('api_hash'):
                self.settings = dict(api_id=int(fields['api_id']), api_hash=fields['api_hash'], session='')
            if not self.settings.get('api_id'): raise LoginRequired()
            self.client = Client(StringSession(self.settings.get('session','')), self.settings['api_id'], self.settings['api_hash'], timeout=10, request_retries=0, connection_retries=1)
            self.call(self.client.connect())
        if not self.call(self.client.is_user_authorized()):
            try:
                if fields.get('password'):
                    self.call(self.client.sign_in(password=fields['password']))
                elif fields.get('code'):
                    self.call(self.client.sign_in(self.phone, fields['code']))
                elif fields.get('phone'):
                    self.phone = fields['phone']
                    self.call(self.client.send_code_request(self.phone))
                    raise LoginRequired('code')
                else: raise LoginRequired()
            except SessionPasswordNeededError:
                raise LoginRequired('password') from None
        self.settings['session'] = self.client.session.save()
        save('telegram', self.settings)

    def chats(self):
        return [row(d.id, d.name or str(d.id), getattr(d.message,'message','') or '', d.unread_count) for d in self.call(self.client.get_dialogs(limit=30))]

    def messages(self, chat):
        return [message(m.id, m.message or '[Media]', m.out) for m in reversed(self.call(self.client.get_messages(int(chat),limit=40)))]

    def send(self, chat, text):
        m = self.call(self.client.send_message(int(chat), text, parse_mode=None, link_preview=False))
        return message(m.id, m.message, True)

    def close(self):
        if self.client:
            async def disconnect():
                await self.client.disconnect()
            self.call(disconnect())
        if self.loop: self.loop.close()


class InstagramClient:
    def __init__(self):
        self.client=None;self.pending={};self.saved_username=''

    def connect(self, fields):
        from instagrapi import Client
        saved=load('instagram')
        settings=saved.get('settings',saved)
        self.saved_username=str(saved.get('username','')) if 'settings' in saved else self.saved_username
        username=str(fields.get('username','')).strip()
        password=str(fields.get('password',''))
        code=str(fields.get('code','')).strip().replace(' ','')
        if code and (not code.isdigit() or not 6<=len(code)<=8):
            raise LoginRequired('twofactor',error='messenger_invalid_code')
        old_username=self.pending.get('username') or getattr(self.client,'username','') or self.saved_username
        fresh=bool(fields.get('reset') or (username and password and not self.pending) or (username and settings and not old_username) or (username and old_username and username.casefold()!=str(old_username).casefold()))
        if fresh:
            self.close();self.client=None;self.pending={};settings={}
        if not self.client:
            # request_timeout is the SDK's deliberate per-request sleep, not a
            # network timeout. Keep modest pacing; network retries stay bounded.
            self.client=Client(request_timeout=1, session_retry_total=0)
            self.client.read_timeout=15
            self.client.logger.disabled=True
            # Never attempt to solve an Instagram security challenge automatically.
            self.client.handle_exception=lambda client, exc: (_ for _ in ()).throw(exc)
            if settings: self.client.set_settings(settings)
        try:
            if username and password:
                self.pending=dict(username=username,password=password)
            if self.pending and (username or password or code or fields.get('retry')):
                self.client.login(self.pending['username'],self.pending['password'],verification_code=code)
            elif settings:
                # Saved cookie validation is read-only. Never guess a password
                # or silently relogin after an expired/blocked session.
                self.client.direct_threads(amount=1)
            else:
                raise LoginRequired('login')
        except LoginRequired:raise
        except Exception as error:
            failure=(LoginRequired('twofactor',error='messenger_code_rejected')
                     if code and self.pending and type(error).__name__ in ('BadCredentials','BadPassword')
                     else instagram_failure(error))
            if isinstance(failure,LoginRequired) and failure.stage=='login':self.pending={}
            raise failure from None
        current=self.pending.get('username') or username or self.saved_username
        save('instagram',dict(version=1,username=current,settings=self.client.get_settings()))
        self.saved_username=current;self.pending={}

    def chats(self):
        rows=[]
        for t in self.client.direct_threads(amount=25):
            title=t.thread_title or ', '.join(u.username for u in t.users)
            preview=t.messages[0].text if t.messages else ''
            seen=t.last_seen_at.get(str(self.client.user_id))
            unread=bool(t.messages and str(t.messages[0].user_id)!=str(self.client.user_id) and (not seen or t.messages[0].timestamp>seen.timestamp))
            rows.append(row(t.id,title,preview or '[Media]',int(unread)))
        return rows

    def messages(self, chat):
        t=self.client.direct_thread(chat,amount=40)
        return [message(m.id,m.text or '[Media]',str(m.user_id)==str(self.client.user_id)) for m in reversed(t.messages)]

    def send(self, chat, text):
        m=self.client.direct_send(text,thread_ids=[int(chat)])
        return message(m.id,m.text or text,True)

    def close(self):
        self.pending={}
        if self.client:
            self.client.private.close();self.client.public.close()


class WhatsAppClient:
    def __init__(self):
        self.process=None
        self.http=requests.Session();self.http.trust_env=False
        self.base='';self.device='doai';self.contacts={};self.saved_contacts=set();self.contacts_at=float('-inf');self.qr_at=0.
        self.groups={};self.groups_at=float('-inf')

    @staticmethod
    def contact_key(value):
        value=str(value or '').strip()
        if '@' not in value:return value
        user,server=value.rsplit('@',1)
        # Device-qualified PN JIDs identify the same saved contact. LIDs and
        # groups are separate namespaces; never turn their digits into phones.
        if server in ('s.whatsapp.net','c.us'):return user.split(':',1)[0]+'@s.whatsapp.net'
        return value

    def refresh_contacts(self):
        if time.monotonic()-self.contacts_at<60:return
        self.contacts_at=time.monotonic()
        try:
            data=self.request('GET','/user/my/contacts')
            entries=data if isinstance(data,list) else data.get('data',data.get('contacts',[])) or []
            if isinstance(entries,dict):
                entries=[dict(v,jid=k) for k,v in entries.items() if isinstance(v,dict)]
            contacts={};saved=set()
            for item in entries:
                if not isinstance(item,dict):continue
                label=str(item.get('full_name') or item.get('name') or item.get('push_name') or '').strip()
                if not label:continue
                for key in ('jid','id','lid','phone_jid'):
                    identifier=self.contact_key(item.get(key))
                    if identifier:
                        contacts[identifier]=label[:200]
                        if item.get('full_name') or item.get('name'):saved.add(identifier)
            self.contacts=contacts;self.saved_contacts=saved
        except (requests.RequestException,RuntimeError,ValueError,TypeError,AttributeError):
            # Chat sync remains usable when an older gateway lacks contacts.
            pass

    def request(self, method, path, body=None):
        r=self.http.request(method,self.base+path,json=body,timeout=45 if path.endswith('/login') else 15,allow_redirects=False)
        r.raise_for_status()
        payload=r.json()
        if payload.get('code') not in (None,'SUCCESS'): raise RuntimeError('gateway_error')
        return payload.get('results',payload) or {}

    def connect(self, fields):
        if not self.process or self.process.poll() is not None:
            root=Path(sys.executable).parent if getattr(sys,'frozen',False) else Path(__file__).resolve().parents[2]
            binary=root/'messenger-runtime/gowa.exe'
            if not binary.is_file(): raise RuntimeError('missing_gateway')
            directory=data_dir()/'messenger-native/whatsapp';directory.mkdir(parents=True,exist_ok=True)
            # Private session database directory; credentials never appear on the command line.
            with socket.socket() as s:
                s.bind(('127.0.0.1',0));port=s.getsockname()[1]
            self.base=f'http://127.0.0.1:{port}'
            self.http.auth=('doai',secrets.token_urlsafe(32))
            self.http.headers['X-Device-Id']=self.device
            env=os.environ.copy();env.update(APP_BASIC_AUTH=':'.join(self.http.auth),APP_UI_ENABLED='false')
            self.process=subprocess.Popen([str(binary),'rest','--host=127.0.0.1',f'--port={port}','--auto-download-media=false'],cwd=directory,env=env,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
            for _ in range(40):
                if self.process.poll() is not None: raise RuntimeError('gateway_start')
                try:
                    self.http.get(self.base+'/health',timeout=.5).raise_for_status();break
                except requests.RequestException: time.sleep(.2)
            devices=self.request('GET','/devices')
            entries=devices if isinstance(devices,list) else devices.get('devices',[])
            if not any(d.get('id',d.get('device_id'))==self.device for d in entries):
                self.request('POST','/devices',{'device_id':self.device})
        state=self.request('GET','/app/status')
        if not state.get('is_logged_in'):
            if fields.get('resume') and time.monotonic()-self.qr_at<45: raise LoginRequired('qr')
            result=self.request('GET','/devices/'+self.device+'/login')
            path=urlsplit(result.get('qr_link','')).path
            if not path.startswith('/statics/'): raise RuntimeError('qr_missing')
            response=self.http.get(self.base+path,timeout=10,allow_redirects=False);response.raise_for_status()
            png=response.content
            if len(png)>2_000_000 or not png.startswith(b'\x89PNG'): raise RuntimeError('qr_invalid')
            self.qr_at=time.monotonic()
            raise LoginRequired('qr','data:image/png;base64,'+base64.b64encode(png).decode())

    def chats(self):
        self.refresh_contacts()
        data=self.request('GET','/chats?limit=100')
        entries=data if isinstance(data,list) else (data.get('data',data.get('chats',[])) or [])
        if any(str(c.get('jid',c.get('id',''))).endswith('@g.us') for c in entries) and time.monotonic()-self.groups_at>300:
            self.groups_at=time.monotonic()
            try:
                groups=self.request('GET','/user/my/groups');groups=groups if isinstance(groups,list) else groups.get('data',[])
                self.groups={str(g.get('jid',g.get('JID',g.get('id','')))):str(g.get('name',g.get('Name',g.get('subject','')))) for g in groups if isinstance(g,dict) and str(g.get('jid',g.get('JID',g.get('id','')))).endswith('@g.us')}
            except (requests.RequestException,RuntimeError,ValueError,TypeError):pass
        result=[]
        for c in entries:
            identifier=c.get('jid',c.get('id',''))
            label=self.groups.get(identifier) or self.contacts.get(self.contact_key(identifier)) or c.get('name') or c.get('display_name') or identifier
            result.append(dict(row(identifier,label,c.get('last_message') or c.get('last_message_time','') or '',0),activity=c.get('last_message_time',''),contact=self.contact_key(identifier) in self.saved_contacts))
        seen={self.contact_key(r['id']) for r in result}
        for identifier,label in self.contacts.items():
            if identifier not in seen and identifier.endswith(('@s.whatsapp.net','@lid')):
                result.append(dict(row(identifier,label),activity='',contact=identifier in self.saved_contacts));seen.add(identifier)
            if len(result)>=500:break
        return result

    def messages(self, chat):
        try:data=self.request('GET','/chat/'+quote(chat,safe='')+'/messages?limit=40')
        except requests.HTTPError as error:
            # A saved contact may not have a conversation yet. It is a valid
            # empty chat, not an expired login or a connection failure.
            if error.response is not None and error.response.status_code==404:return []
            raise
        entries=data if isinstance(data,list) else (data.get('data',data.get('messages',[])) or [])
        return [message(m.get('id',''),m.get('content') or m.get('body') or '[Media]',m.get('is_from_me',False)) for m in reversed(entries)]

    def send(self, chat, text):
        r=self.request('POST','/send/message',{'phone':chat,'message':text})
        return message(r.get('message_id',''),text,True)

    def close(self):
        if self.process and self.process.poll() is None:
            self.process.terminate()
            try:self.process.wait(5)
            except subprocess.TimeoutExpired:self.process.kill()
        self.http.close()


CLIENTS={'whatsapp':WhatsAppClient,'telegram':TelegramClient,'instagram':InstagramClient}
