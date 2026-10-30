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
    def __init__(self, stage='login', qr=''):
        self.stage, self.qr = stage, qr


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
    def __init__(self): self.client=None

    def connect(self, fields):
        from instagrapi import Client
        from instagrapi.exceptions import TwoFactorRequired, ChallengeRequired
        settings=load('instagram')
        if not self.client:
            self.client=Client(request_timeout=1, session_retry_total=0)
            self.client.read_timeout=15
            self.client.logger.disabled=True
            # Never attempt to solve an Instagram security challenge automatically.
            self.client.handle_exception=lambda client, exc: (_ for _ in ()).throw(exc)
            if settings: self.client.set_settings(settings)
        if not fields.get('username'):
            if not settings: raise LoginRequired()
            self.client.direct_threads(amount=1)
            return
        try:
            self.client.login(fields['username'], fields.get('password',''), verification_code=fields.get('code',''))
        except TwoFactorRequired: raise LoginRequired('twofactor') from None
        except ChallengeRequired: raise LoginRequired('challenge') from None
        save('instagram', self.client.get_settings())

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
        if self.client:
            self.client.private.close();self.client.public.close()


class WhatsAppClient:
    def __init__(self):
        self.process=None
        self.http=requests.Session();self.http.trust_env=False
        self.base='';self.device='doai'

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
            if fields.get('resume'): raise LoginRequired('qr')
            result=self.request('GET','/devices/'+self.device+'/login')
            path=urlsplit(result.get('qr_link','')).path
            if not path.startswith('/statics/'): raise RuntimeError('qr_missing')
            response=self.http.get(self.base+path,timeout=10,allow_redirects=False);response.raise_for_status()
            png=response.content
            if len(png)>2_000_000 or not png.startswith(b'\x89PNG'): raise RuntimeError('qr_invalid')
            raise LoginRequired('qr','data:image/png;base64,'+base64.b64encode(png).decode())

    def chats(self):
        data=self.request('GET','/chats?limit=30')
        entries=data if isinstance(data,list) else (data.get('data',data.get('chats',[])) or [])
        return [dict(row(c.get('jid',c.get('id','')),c.get('name') or c.get('jid',''),c.get('last_message_time','') or '',0), activity=c.get('last_message_time','')) for c in entries]

    def messages(self, chat):
        data=self.request('GET','/chat/'+quote(chat,safe='')+'/messages?limit=40')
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
