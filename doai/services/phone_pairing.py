"""Explicit, temporary HTTPS phone link; every pairing and transfer is approved.

No cloud relay, auto-start, firewall changes, file execution or remote shell.
Tokens and sessions are RAM-only. The local self-signed certificate fingerprint
is shown on the desktop so the user can verify the browser's certificate.
"""
from __future__ import annotations
import base64
from collections import defaultdict, deque
from datetime import datetime, timedelta, timezone
import hashlib
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import io
import ipaddress
import json
import os
from pathlib import Path
import re
import secrets
import socket
import ssl
import tempfile
import threading
import time

from PySide6.QtCore import QObject, Property, Signal, Slot, QTimer
from ..config import data_dir

PAIR_SECONDS = 300
REQUEST_SECONDS = 180
SESSION_SECONDS = 8 * 3600
MAX_FILE = 5 * 1024 * 1024
MAX_BODY = 4 * ((MAX_FILE + 2) // 3) + 4096
SAFE_EXTENSIONS = {'.txt', '.md', '.pdf', '.docx', '.xlsx', '.csv', '.json', '.png', '.jpg',
                   '.jpeg', '.webp', '.gif', '.mp3', '.wav', '.m4a', '.mp4', '.zip', '.7z'}


class PhoneError(Exception):
    def __init__(self, code, status=400):
        self.code, self.status = code, status
        super().__init__(code)


def local_addresses():
    """Inventory only: do not contact a public discovery service."""
    import psutil
    rows = []
    stats = psutil.net_if_stats()
    for interface, addresses in psutil.net_if_addrs().items():
        if not stats.get(interface) or not stats[interface].isup:
            continue
        for value in addresses:
            if value.family != socket.AF_INET:
                continue
            address = ipaddress.ip_address(value.address)
            if address.is_private and not address.is_loopback and not address.is_link_local:
                rows.append(value.address)
    return sorted(set(rows),key=lambda value:(not value.startswith('192.168.'),value))


def clean_name(value):
    if not isinstance(value, str):
        raise PhoneError('invalid_name')
    name = re.sub(r'[\x00-\x1f\x7f]', '', value).strip()
    if not name or len(name) > 120 or '/' in name or '\\' in name or ':' in name:
        raise PhoneError('invalid_name')
    return name


class PhoneCore:
    """Bounded, thread-safe approval protocol independent of Qt and sockets."""
    def __init__(self, notify=lambda: None, now=time.monotonic):
        self.lock = threading.RLock()
        self.notify, self.now = notify, now
        self.closed = False
        self.pair_token = secrets.token_urlsafe(32)
        self.pair_code = f'{secrets.randbelow(1000000):06d}'
        self.pair_deadline = now() + PAIR_SECONDS
        self.requests = {}
        self.sessions = {}
        self.poll_tokens = {}
        self.attempts = defaultdict(deque)

    def _expire(self):
        now = self.now()
        for identifier, row in list(self.sessions.items()):
            if row['expires'] <= now:
                del self.sessions[identifier]
        for row in self.requests.values():
            if row['expires'] <= now and row['status'] in ('pending', 'processing'):
                row['status'] = 'expired'; row.pop('data', None)
        # Finished requests exist only long enough for the phone to read a result.
        for identifier, row in list(self.requests.items()):
            if row['expires'] + 120 <= now:
                del self.requests[identifier]
        for token, identifier in list(self.poll_tokens.items()):
            if identifier not in self.requests:
                del self.poll_tokens[token]

    def _rate(self, peer):
        now=self.now()
        if len(self.attempts)>=128:
            for key in list(self.attempts):
                if not self.attempts[key] or self.attempts[key][-1]<now-60:del self.attempts[key]
        if peer not in self.attempts and len(self.attempts)>=128:
            raise PhoneError('slow_down',429)
        queue = self.attempts[peer]
        while queue and queue[0] < now - 60:
            queue.popleft()
        if len(queue) >= 12:
            raise PhoneError('slow_down', 429)
        queue.append(now)
        if len(self.attempts) > 64:
            for key in list(self.attempts):
                if not self.attempts[key] or self.attempts[key][-1] < now - 60:
                    del self.attempts[key]

    def pair(self, token, name, peer, platform='phone'):
        with self.lock:
            self._expire(); self._rate(peer)
            if self.closed or not self.pair_token or self.now() >= self.pair_deadline:
                raise PhoneError('pair_expired', 403)
            manual=isinstance(token,str) and bool(re.fullmatch(r'\d{6}',token))
            if manual:self._rate('manual-pair-global')
            expected=self.pair_code if manual else self.pair_token
            if not isinstance(token, str) or not expected or not secrets.compare_digest(token, expected):
                raise PhoneError('pair_invalid', 403)
            if len(self.sessions) >= 4:
                raise PhoneError('device_limit', 409)
            if sum(row['status'] in ('pending','processing') for row in self.requests.values())>=8:
                raise PhoneError('queue_full',409)
            name = clean_name(name)[:64]
            self.pair_token = ''  # One use, even if the desktop subsequently declines.
            self.pair_code = ''
            identifier = secrets.token_hex(16)
            poll = secrets.token_urlsafe(32)
            code = f'{secrets.randbelow(1000000):06d}'
            self.requests[identifier] = dict(id=identifier, kind='pair', name=name, peer=peer,
                platform=platform if platform in ('iphone','ipad','android') else 'phone',
                code=code, status='pending', expires=self.now()+REQUEST_SECONDS)
            self.poll_tokens[poll] = identifier
            self.notify()
            return dict(id=identifier, poll=poll, code=code, status='pending')

    def pair_result(self, poll):
        with self.lock:
            self._expire()
            row = self.requests.get(self.poll_tokens.get(poll, ''))
            if self.closed or row is None:
                raise PhoneError('pair_expired', 403)
            if row['status'] == 'approved':
                session = self.sessions.get(row['session'])
                if session is None:
                    raise PhoneError('pair_expired', 403)
                self.poll_tokens.pop(poll, None)
                return dict(status='connected', csrf=session['csrf']), row['session']
            return dict(status=row['status']), ''

    def authenticate(self, cookie, csrf=None):
        with self.lock:
            self._expire()
            session = self.sessions.get(cookie)
            if self.closed or session is None:
                raise PhoneError('not_connected', 401)
            if csrf is not None and (not isinstance(csrf, str) or not secrets.compare_digest(csrf, session['csrf'])):
                raise PhoneError('invalid_request', 403)
            return session

    def submit(self, session_id, csrf, payload):
        with self.lock:
            if not isinstance(csrf,str):raise PhoneError('invalid_request',403)
            session = self.authenticate(session_id, csrf)
            self._rate(session_id)
            if sum(row['status'] in ('pending', 'processing') for row in self.requests.values()) >= 8:
                raise PhoneError('queue_full', 409)
            kind = payload.get('kind')
            if kind in ('text', 'command'):
                text = payload.get('text')
                maximum = 2000 if kind == 'text' else 500
                if not isinstance(text, str) or not text.strip() or len(text) > maximum or '\x00' in text:
                    raise PhoneError('invalid_text')
                details = dict(text=text.strip())
            elif kind == 'file':
                name = clean_name(payload.get('name'))
                encoded = payload.get('data')
                if not isinstance(encoded, str) or len(encoded) > MAX_BODY:
                    raise PhoneError('file_too_large', 413)
                try:
                    data = base64.b64decode(encoded, validate=True)
                except (ValueError, TypeError):
                    raise PhoneError('invalid_file') from None
                if not data or len(data) > MAX_FILE:
                    raise PhoneError('file_too_large', 413)
                if sum(len(row.get('data', b'')) for row in self.requests.values()) + len(data) > 10 * 1024 * 1024:
                    raise PhoneError('queue_full', 409)
                details = dict(name=name, size=len(data), data=data)
            else:
                raise PhoneError('invalid_request')
            identifier = secrets.token_hex(16)
            self.requests[identifier] = dict(id=identifier, kind=kind, device=session['name'],
                session=session_id, status='pending', expires=self.now()+REQUEST_SECONDS, **details)
            self.notify()
            return dict(id=identifier, status='pending')

    def decide(self, identifier, allow):
        with self.lock:
            self._expire()
            row = self.requests.get(identifier)
            if self.closed or row is None or row['status'] != 'pending':
                return None
            if not allow:
                row['status'] = 'declined'; row.pop('data', None); self.notify(); return None
            if row['kind'] == 'pair':
                if len(self.sessions)>=4:
                    row['status']='declined';self.notify();return None
                session_id = secrets.token_urlsafe(32)
                self.sessions[session_id] = dict(id=secrets.token_hex(12), name=row['name'], peer=row['peer'],
                    platform=row.get('platform','phone'),last_seen=self.now(),
                    csrf=secrets.token_urlsafe(32), expires=self.now()+SESSION_SECONDS)
                row.update(status='approved', session=session_id)
                self.notify(); return None
            if row['session'] not in self.sessions:
                row['status'] = 'expired'; row.pop('data', None); self.notify(); return None
            row['status'] = 'processing'
            self.notify()
            return {key:value for key,value in row.items() if key not in ('session', 'expires')}

    def current(self, identifier):
        with self.lock:
            self._expire()
            row = self.requests.get(identifier)
            return bool(not self.closed and row and row['status'] == 'processing' and row.get('session') in self.sessions)

    def complete(self, identifier, ok, text):
        with self.lock:
            if not self.current(identifier):
                return
            row = self.requests[identifier]
            row.update(status='done' if ok else 'failed', result=str(text)[:2000], expires=self.now()+REQUEST_SECONDS)
            row.pop('data', None)
            self.notify()

    def status(self, cookie):
        with self.lock:
            session = self.authenticate(cookie)
            session['last_seen']=self.now()
            rows = [dict(id=row['id'], kind=row['kind'], status=row['status'], result=row.get('result',''))
                    for row in self.requests.values() if row.get('session') == cookie and row['kind'] != 'pair']
            return dict(connected=True, name=session['name'], csrf=session['csrf'], requests=rows[-20:])

    def revoke(self, device_id):
        with self.lock:
            for key, row in list(self.sessions.items()):
                if row['id'] == device_id:
                    del self.sessions[key]
                    for request in self.requests.values():
                        if request.get('session') == key:
                            request['status'] = 'expired'; request.pop('data', None)
            self.notify()

    def refresh_pair(self):
        with self.lock:
            for row in self.requests.values():
                if row['kind']=='pair' and row['status']=='pending':row['status']='expired'
            self.pair_token=secrets.token_urlsafe(32);self.pair_deadline=self.now()+PAIR_SECONDS
            self.pair_code=f'{secrets.randbelow(1000000):06d}'
            self.notify()

    def snapshot(self):
        with self.lock:
            self._expire()
            pending = [{key:value for key,value in row.items() if key in ('id','kind','name','peer','code','device','text','size')}
                       for row in self.requests.values() if row['status'] == 'pending']
            devices = [dict(**{key:row[key] for key in ('id','name','peer')},platform=row.get('platform','phone'),
                            online=self.now()-row.get('last_seen',0)<12,
                            lastSeen=max(0,int(self.now()-row.get('last_seen',0)))) for row in self.sessions.values()]
            expires=max(0, int(self.pair_deadline-self.now())) if self.pair_token else 0
            return dict(pending=pending, devices=devices, expires=expires,
                        pairCode=self.pair_code if expires else '',onlineCount=sum(row['online'] for row in devices))

    def close(self):
        with self.lock:
            self.closed=True;self.pair_token='';self.pair_code='';self.sessions.clear();self.requests.clear();self.poll_tokens.clear();self.attempts.clear()


def save_received_file(directory, request):
    """Only an approved payload; no client path is used as a filesystem path."""
    base=Path(directory).resolve();target_dir=base/'phone-inbox'
    target_dir.mkdir(exist_ok=True)
    info=target_dir.stat(follow_symlinks=False)
    if target_dir.is_symlink() or getattr(info,'st_file_attributes',0) & 0x400 or target_dir.resolve().parent != base:
        raise PhoneError('invalid_inbox')
    name=clean_name(request['name']);suffix=Path(name).suffix.lower()
    suffix=suffix if suffix in SAFE_EXTENSIONS else '.upload'
    target=target_dir/(secrets.token_hex(16)+suffix)
    data=request['data']
    if not isinstance(data,bytes) or not data or len(data)>MAX_FILE:
        raise PhoneError('invalid_file')
    with target.open('xb') as output:
        output.write(data)
    return str(target)


def tls_context(directory, address):
    from cryptography import x509
    from cryptography.x509.oid import NameOID, ExtendedKeyUsageOID
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import ec
    key=ec.generate_private_key(ec.SECP256R1())
    name=x509.Name([x509.NameAttribute(NameOID.COMMON_NAME,'Do AI local phone link')])
    now=datetime.now(timezone.utc)
    certificate=(x509.CertificateBuilder().subject_name(name).issuer_name(name).public_key(key.public_key())
        .serial_number(x509.random_serial_number()).not_valid_before(now-timedelta(minutes=5)).not_valid_after(now+timedelta(days=1))
        .add_extension(x509.SubjectAlternativeName([x509.IPAddress(ipaddress.ip_address(address))]),critical=False)
        .add_extension(x509.BasicConstraints(ca=False,path_length=None),critical=True)
        .add_extension(x509.ExtendedKeyUsage([ExtendedKeyUsageOID.SERVER_AUTH]),critical=False).sign(key,hashes.SHA256()))
    context=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.minimum_version=ssl.TLSVersion.TLSv1_2
    Path(directory).mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='phone-tls-',dir=directory) as folder:
        cert_path=Path(folder)/'certificate.pem';key_path=Path(folder)/'private.pem'
        cert_path.write_bytes(certificate.public_bytes(serialization.Encoding.PEM))
        key_path.write_bytes(key.private_bytes(serialization.Encoding.PEM,serialization.PrivateFormat.PKCS8,serialization.NoEncryption()))
        context.load_cert_chain(str(cert_path),str(key_path))
    fingerprint=certificate.fingerprint(hashes.SHA256()).hex().upper()
    return context, ':'.join(fingerprint[i:i+2] for i in range(0,len(fingerprint),2))


def qr_data(url):
    import qrcode
    image=qrcode.make(url,box_size=5,border=4)
    data=io.BytesIO();image.save(data,format='PNG')
    return 'data:image/png;base64,'+base64.b64encode(data.getvalue()).decode('ascii')


class PhoneServer(ThreadingHTTPServer):
    daemon_threads=True
    allow_reuse_address=False
    def __init__(self,address,core,context):
        self.core=core
        self.connections=threading.BoundedSemaphore(16)
        super().__init__((address,0),PhoneHandler)
        self.origin=f'https://{address}:{self.server_port}'
        self.socket=context.wrap_socket(self.socket,server_side=True,do_handshake_on_connect=False)
    def get_request(self):
        client,address=super().get_request();client.settimeout(5);return client,address
    def process_request(self,request,client_address):
        if not self.connections.acquire(blocking=False):
            self.shutdown_request(request);return
        try:super().process_request(request,client_address)
        except Exception:self.connections.release();raise
    def process_request_thread(self,request,client_address):
        try:super().process_request_thread(request,client_address)
        finally:self.connections.release()


class PhoneHandler(BaseHTTPRequestHandler):
    server_version='DoAI';sys_version='';protocol_version='HTTP/1.0'
    def log_message(self,*args):pass
    def _reply(self,status,payload,content_type='application/json; charset=utf-8',cookie=''):
        raw=payload if isinstance(payload,bytes) else json.dumps(payload,ensure_ascii=False).encode('utf-8')
        self.send_response(status);self.send_header('Content-Type',content_type);self.send_header('Content-Length',str(len(raw)))
        self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Referrer-Policy','no-referrer');self.send_header('X-Frame-Options','DENY')
        self.send_header('Content-Security-Policy',"default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; img-src 'self'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'")
        if cookie:self.send_header('Set-Cookie',f'__Host-doai={cookie}; Path=/; Secure; HttpOnly; SameSite=Strict; Max-Age={SESSION_SECONDS}')
        self.end_headers();self.wfile.write(raw)
    def _check(self,post=False):
        if self.headers.get('Host')!=self.server.origin[8:]:raise PhoneError('invalid_host',421)
        if self.headers.get('Origin') not in (None,self.server.origin):raise PhoneError('invalid_origin',403)
        if post and self.headers.get('Origin')!=self.server.origin:raise PhoneError('invalid_origin',403)
    def _cookie(self):
        cookie=SimpleCookie()
        try:cookie.load(self.headers.get('Cookie',''))
        except Exception:return ''
        return cookie['__Host-doai'].value if '__Host-doai' in cookie else ''
    def do_GET(self):
        try:
            self._check()
            if self.path=='/':self._reply(200,PHONE_HTML.encode(),'text/html; charset=utf-8')
            elif self.path=='/app.js':self._reply(200,PHONE_JS.encode(),'application/javascript; charset=utf-8')
            elif self.path=='/app.css':self._reply(200,PHONE_CSS.encode(),'text/css; charset=utf-8')
            elif self.path=='/status':self._reply(200,self.server.core.status(self._cookie()))
            else:raise PhoneError('not_found',404)
        except PhoneError as error:self._reply(error.status,dict(error=error.code))
        except (OSError,ValueError):pass
    def do_POST(self):
        try:
            self._check(True)
            if self.path=='/request':self.server.core.authenticate(self._cookie(),self.headers.get('X-DoAI-CSRF',''))
            if self.headers.get('Content-Type','').split(';')[0]!='application/json' or self.headers.get('Transfer-Encoding'):
                raise PhoneError('invalid_request',400)
            try:length=int(self.headers.get('Content-Length','0'))
            except ValueError:raise PhoneError('invalid_request') from None
            maximum=MAX_BODY if self.path=='/request' else 4096
            if not 0<length<=maximum:raise PhoneError('file_too_large',413)
            payload=json.loads(self.rfile.read(length))
            if not isinstance(payload,dict):raise PhoneError('invalid_request')
            core=self.server.core
            if self.path=='/pair':result=core.pair(payload.get('token'),payload.get('name'),self.client_address[0],payload.get('platform','phone'));cookie=''
            elif self.path=='/pair-status':result,cookie=core.pair_result(payload.get('poll'))
            elif self.path=='/request':result=core.submit(self._cookie(),self.headers.get('X-DoAI-CSRF'),payload);cookie=''
            else:raise PhoneError('not_found',404)
            self._reply(200,result,cookie=cookie)
        except PhoneError as error:self._reply(error.status,dict(error=error.code))
        except (ValueError,TypeError,KeyError):self._reply(400,dict(error='invalid_request'))
        except (OSError,ssl.SSLError):pass


class PhonePairing(QObject):
    changed=Signal();requested=Signal(object);approved=Signal(object)
    _updated=Signal();_ready=Signal(int,object);_failed=Signal(int);_file_ready=Signal(int,object)
    def __init__(self,parent=None):
        super().__init__(parent)
        self.core=None;self.server=None;self.generation=0;self.starting=False;self.error=''
        self.url='';self.qr='';self.fingerprint='';self.addresses=[];self._shown=set()
        self.received=[]
        self._updated.connect(self._refresh);self._ready.connect(self._started);self._failed.connect(self._start_failed);self._file_ready.connect(self._received_file)
        self.timer=QTimer(self);self.timer.setInterval(1000);self.timer.timeout.connect(self._refresh)
    @Property('QVariantMap',notify=changed)
    def state(self):
        snapshot=self.core.snapshot() if self.core else dict(pending=[],devices=[],expires=0,pairCode='',onlineCount=0)
        return dict(enabled=self.core is not None,starting=self.starting,url=self.url,qr=self.qr,
                    address=self.server.origin if self.server else '',received=list(self.received),
                    fingerprint=self.fingerprint,addresses=self.addresses,error=self.error,**snapshot)
    @Slot()
    def copyAddress(self):
        if self.server:
            from PySide6.QtWidgets import QApplication
            QApplication.clipboard().setText(self.server.origin)
    @Slot(str)
    def openReceived(self,identifier):
        from PySide6.QtCore import QUrl
        from PySide6.QtGui import QDesktopServices
        row=next((item for item in self.received if item['id']==identifier),None)
        if not row:return
        path=Path(row['path']).resolve()
        if path.parent==(data_dir()/'phone-inbox').resolve() and path.is_file() and path.suffix.lower() in SAFE_EXTENSIONS:
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(path)))
    @Slot(str)
    def start(self,address=''):
        self.stop();self.starting=True;self.error='';self.generation+=1;generation=self.generation
        directory=data_dir()
        def work():
            server=None
            try:
                addresses=local_addresses()
                chosen=address or (addresses[0] if addresses else '')
                if chosen not in addresses:raise ValueError('phone_network')
                context,fingerprint=tls_context(directory,chosen)
                core=PhoneCore(self._updated.emit)
                server=PhoneServer(chosen,core,context)
                url=server.origin+'/#'+core.pair_token
                qr=qr_data(url)
                thread=threading.Thread(target=server.serve_forever,kwargs={'poll_interval':.1},daemon=True,name='DoAI local phone HTTPS')
                thread.start()
                self._ready.emit(generation,dict(core=core,server=server,url=url,qr=qr,fingerprint=fingerprint,addresses=addresses))
            except Exception:
                if server:server.server_close()
                self._failed.emit(generation)
        threading.Thread(target=work,daemon=True,name='DoAI phone start').start();self.changed.emit()
    @Slot(int,object)
    def _started(self,generation,value):
        if generation!=self.generation:
            value['core'].close();threading.Thread(target=self._close_server,args=(value['server'],),daemon=True).start();return
        self.core=value['core'];self.server=value['server'];self.url=value['url'];self.qr=value['qr'];self.fingerprint=value['fingerprint'];self.addresses=value['addresses']
        self.starting=False;self.timer.start();self.changed.emit()
    @Slot(int)
    def _start_failed(self,generation):
        if generation==self.generation:self.starting=False;self.error='phone_network';self.changed.emit()
    @staticmethod
    def _close_server(server):
        server.shutdown();server.server_close()
    @Slot()
    def stop(self):
        self.generation+=1;self.timer.stop();self.starting=False
        if self.core:self.core.close()
        if self.server:threading.Thread(target=self._close_server,args=(self.server,),daemon=True).start()
        self.core=None;self.server=None;self.url='';self.qr='';self.fingerprint='';self.received=[];self._shown.clear();self.changed.emit()
    @Slot()
    def refreshPair(self):
        if self.core and self.server:
            self.core.refresh_pair();self.url=self.server.origin+'/#'+self.core.pair_token;self.qr=qr_data(self.url);self.changed.emit()
    @Slot(str)
    def revoke(self,identifier):
        if self.core:self.core.revoke(identifier)
    @Slot(str,bool)
    def decide(self,identifier,allow):
        if not self.core:return
        request=self.core.decide(identifier,allow)
        if request is None:return
        if request['kind']!='file':self.approved.emit(request);return
        generation=self.generation;core=self.core;directory=data_dir()
        def write():
            try:
                if not core.current(identifier):return
                path=save_received_file(directory,request)
                value=dict(id=identifier,kind='file',name=request['name'],size=request['size'],path=path)
                value['preview']=''
                if Path(path).suffix.lower() in ('.png','.jpg','.jpeg','.webp'):
                    from PySide6.QtCore import QUrl
                    from PySide6.QtGui import QImageReader
                    dimensions=QImageReader(path).size()
                    if dimensions.isValid() and 0<dimensions.width()*dimensions.height()<=25_000_000:
                        value['preview']=QUrl.fromLocalFile(path).toString()
                self._file_ready.emit(generation,value)
            except Exception:core.complete(identifier,False,'File could not be saved.')
        threading.Thread(target=write,daemon=True,name='DoAI approved phone file').start()
    @Slot(int,object)
    def _received_file(self,generation,value):
        if generation==self.generation and self.is_current(value['id']):
            self.received=(self.received+[value])[-10:];self.changed.emit();self.approved.emit(value)
    def is_current(self,identifier):return bool(self.core and self.core.current(identifier))
    def complete(self,identifier,ok,text):
        if self.core:self.core.complete(identifier,ok,text)
    @Slot()
    def _refresh(self):
        if self.core:
            for row in self.core.snapshot()['pending']:
                if row['id'] not in self._shown:
                    self._shown.add(row['id']);self.requested.emit(row)
        self.changed.emit()


PHONE_HTML='''<!doctype html><html lang="kk"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Kaito · Phone</title><link rel="stylesheet" href="/app.css"><body><main>
<header><span class="face"><svg viewBox="0 0 32 32" aria-hidden="true"><rect x="8" y="3" width="16" height="26" rx="5"/><path d="M13 7h6M14 25h4"/></svg></span><h1>Kaito <small>Phone link</small></h1><select id="language" aria-label="Language"><option value="kk">Қазақша</option><option value="ru">Русский</option><option value="en">English</option></select></header>
<p id="status" role="status"></p><section id="pair"><input id="name" maxlength="64" placeholder="Phone" aria-label="Device name"><input id="pairCode" inputmode="numeric" pattern="[0-9]*" maxlength="6" autocomplete="one-time-code" aria-label="Pairing code"><button id="connect"></button><strong id="code"></strong></section>
<section id="controls" hidden><label id="textLabel" for="text"></label><textarea id="text" maxlength="2000" rows="4"></textarea><div class="row"><button id="sendText"></button><button id="sendCommand" class="secondary"></button></div><label class="file"><span id="fileLabel"></span><input id="file" type="file"></label><button id="sendFile"></button><small id="hint"></small><ul id="requests"></ul></section></main><script src="/app.js"></script></body></html>'''
PHONE_CSS='''*{box-sizing:border-box}body{margin:0;background:#000;color:#fff;font:16px system-ui,sans-serif}main{max-width:520px;margin:auto;padding:28px 20px}header{display:flex;align-items:center;gap:12px}h1{font-size:23px;flex:1;line-height:1.25}h1 small{font-size:12px;font-weight:400;color:#75baff}.face{width:50px;height:50px;display:grid;place-items:center;border-radius:18px;background:linear-gradient(145deg,#19364e,#0b1522);border:1px solid #244361}.face svg{width:34px;fill:none;stroke:#a5d7ff;stroke-width:1.8;stroke-linecap:round}input,textarea,select,button{font:inherit;border:1px solid #303a43;border-radius:16px;background:#10151a;color:#fff;padding:13px;width:100%}input:focus,textarea:focus,select:focus{outline:2px solid #75baff;outline-offset:2px}select{width:auto;max-width:115px;font-size:13px}textarea{resize:vertical;margin:9px 0}button{background:#b8ddff;border-color:transparent;color:#071827;font-weight:600;cursor:pointer;margin:10px 0;transition:background .15s,transform .15s}button:active{transform:scale(.98)}button.secondary{background:#142737;color:#c1e2ff;border-color:#27445c}button:disabled{opacity:.45}section{margin-top:24px}.row{display:flex;gap:10px}.row button{flex:1}.file{display:block;border:1px solid #263641;border-radius:18px;padding:14px;margin-top:20px}.file input{border:0;padding:10px 0}#pairCode{margin-top:12px;text-align:center;letter-spacing:6px;font-size:25px}#code{display:block;font-size:34px;letter-spacing:6px;text-align:center;margin:20px;color:#b8ddff}#code:empty{display:none}small{display:block;color:#9badbb;line-height:1.6}#status{line-height:1.6;color:#a9bbca}ul{list-style:none;padding:0}li{background:#10181e;border-radius:16px;padding:12px;margin:8px 0;white-space:pre-wrap;overflow-wrap:anywhere}[hidden]{display:none!important}@media(prefers-reduced-motion:reduce){button{transition:none}}'''
PHONE_JS=r'''"use strict";
const $=id=>document.getElementById(id);let language="kk",csrf="",poll="",connected=false;
let token=location.hash.slice(1);history.replaceState(null,"","/");
const platform=/iPhone/i.test(navigator.userAgent)?"iphone":/iPad/i.test(navigator.userAgent)?"ipad":/Android/i.test(navigator.userAgent)?"android":"phone";
$("name").value=platform==="iphone"?"iPhone":platform==="ipad"?"iPad":"Phone";$("pairCode").hidden=!!token;
const words={kk:{connect:"Қосылу",ready:"QR арқылы қосылыңыз. Компьютерде рұқсат беріңіз.",waiting:"Кодты компьютердегі кодпен салыстырып, қосылуды растаңыз.",connected:"Телефон қосылды.",text:"Мәтін немесе бұйрық",sendText:"Мәтін жіберу",sendCommand:"Бұйрық жіберу",file:"Файл · 5 МБ дейін",sendFile:"Файл жіберу",hint:"Әр жіберілім компьютерде бөлек расталады. Файлдар өздігінен ашылмайды.",pending:"Растауды күтуде",processing:"Орындалуда",done:"Дайын",failed:"Орындалмады",declined:"Қабылданбады",expired:"Мерзімі өтті",error:"Қосылмады. Компьютерде жаңа QR ашыңыз.",large:"Файл 5 МБ-тан аспауы керек.",empty:"Мәтінді немесе файлды таңдаңыз."},ru:{connect:"Подключить",ready:"Откройте QR и разрешите подключение на компьютере.",waiting:"Сравните код с компьютером и подтвердите подключение.",connected:"Телефон подключён.",text:"Текст или команда",sendText:"Отправить текст",sendCommand:"Отправить команду",file:"Файл · до 5 МБ",sendFile:"Отправить файл",hint:"Каждая отправка подтверждается на компьютере. Файлы не открываются автоматически.",pending:"Ожидает подтверждения",processing:"Выполняется",done:"Готово",failed:"Не выполнено",declined:"Отклонено",expired:"Истёк срок",error:"Нет соединения. Откройте новый QR на компьютере.",large:"Файл должен быть не больше 5 МБ.",empty:"Введите текст или выберите файл."},en:{connect:"Connect",ready:"Open the QR and approve pairing on your computer.",waiting:"Compare this code with your computer and approve pairing.",connected:"Phone connected.",text:"Text or command",sendText:"Send text",sendCommand:"Send command",file:"File · up to 5 MB",sendFile:"Send file",hint:"Each transfer requires approval on your computer. Files never open automatically.",pending:"Awaiting approval",processing:"Processing",done:"Done",failed:"Failed",declined:"Declined",expired:"Expired",error:"Disconnected. Open a new QR on your computer.",large:"Choose a file no larger than 5 MB.",empty:"Enter text or choose a file."}};
const pairingWords={kk:{ready:"Компьютердегі 6 таңбалы кодты енгізіп, қосылуды компьютерде растаңыз.",code:"6 таңбалы код",error:"Байланысты тексеріңіз. Қажет болса, компьютерде жаңа қосылу кодын алыңыз.",pair_invalid:"Код сәйкес емес. Компьютердегі 6 цифрды тексеріңіз.",pair_expired:"Кодтың мерзімі өтті. Компьютерде жаңа код алыңыз.",slow_down:"Бір минуттан кейін қайта көріңіз.",hint:"Фото, скриншот немесе файлды өзіңіз таңдаңыз. Әр жіберілім компьютерде расталады. Байланыс белгісі осы бет ашық кезде жанады."},ru:{ready:"Введите 6 цифр с компьютера и подтвердите подключение на нём.",code:"Код из 6 цифр",error:"Проверьте связь. При необходимости получите новый код подключения на компьютере.",pair_invalid:"Код не совпал. Проверьте 6 цифр на компьютере.",pair_expired:"Код истёк. Получите новый код на компьютере.",slow_down:"Повторите через минуту.",hint:"Выберите фото, скриншот или файл. Каждая передача подтверждается на компьютере. Индикатор связи активен, пока эта страница открыта."},en:{ready:"Enter the six-digit code shown on your computer, then approve pairing there.",code:"Six-digit code",error:"Check the connection. Get a new pairing code on your computer if needed.",pair_invalid:"The code does not match. Check the six digits on your computer.",pair_expired:"The code expired. Get a new one on your computer.",slow_down:"Try again in one minute.",hint:"Choose a photo, screenshot or file to share. Approve each transfer on your computer. The connection indicator stays active while this page is open."}};
for(const key of Object.keys(words))Object.assign(words[key],pairingWords[key]);
function t(k){return words[language][k]||k}function message(key){$("status").textContent=t(key)}
function translate(){document.documentElement.lang=language;for(const id of ["connect","sendText","sendCommand","sendFile"])$(id).textContent=t(id);$("pairCode").placeholder=t("code");$("textLabel").textContent=t("text");$("fileLabel").textContent=t("file");$("hint").textContent=t("hint");message(connected?"connected":poll?"waiting":"ready")}
$("language").onchange=()=>{language=$("language").value;translate()};translate();
async function api(path,payload){let options={credentials:"same-origin",cache:"no-store"};if(payload){options.method="POST";options.headers={"Content-Type":"application/json","X-DoAI-CSRF":csrf};options.body=JSON.stringify(payload)}let response=await fetch(path,options);let body=await response.json();if(!response.ok)throw new Error(body.error||"request_failed");return body}
function joined(){connected=true;$("pair").hidden=true;$("controls").hidden=false;message("connected")}
$("connect").onclick=async()=>{const key=token||$("pairCode").value.trim();if(!token&&!/^\d{6}$/.test(key))return message("pair_invalid");$("connect").disabled=true;try{const r=await api("/pair",{token:key,name:$("name").value.trim()||"Phone",platform});token="";poll=r.poll;$("pairCode").hidden=true;$("pairCode").value="";$("code").textContent=r.code;message("waiting")}catch(e){$("connect").disabled=false;message(["pair_invalid","pair_expired","slow_down"].includes(e.message)?e.message:"error")}};
async function submit(payload,button){button.disabled=true;try{await api("/request",payload);message("pending");if(payload.kind!=="file")$("text").value="";else $("file").value=""}catch(e){message(e.message==="file_too_large"?"large":"error")}finally{button.disabled=false}}
$("sendText").onclick=()=>{let text=$("text").value.trim();if(!text)return message("empty");submit({kind:"text",text},$("sendText"))};
$("sendCommand").onclick=()=>{let text=$("text").value.trim();if(!text)return message("empty");if(text.length>500)return message("empty");submit({kind:"command",text},$("sendCommand"))};
$("sendFile").onclick=()=>{let file=$("file").files[0];if(!file)return message("empty");if(file.size>5242880)return message("large");let reader=new FileReader();reader.onload=()=>submit({kind:"file",name:file.name,data:String(reader.result).split(",")[1]},$("sendFile"));reader.readAsDataURL(file)};
function resetPair(){connected=false;csrf="";poll="";token="";$("controls").hidden=true;$("pair").hidden=false;$("pairCode").hidden=false;$("code").textContent="";$("connect").disabled=false}
async function update(){try{if(poll){let r=await api("/pair-status",{poll});if(r.status==="connected"){csrf=r.csrf;poll="";joined()}else if(r.status!=="pending"){resetPair();message(r.status)}}else{let r=await api("/status");csrf=r.csrf;if(!connected)joined();let list=$("requests");list.replaceChildren();for(const row of r.requests){let li=document.createElement("li");li.textContent=t(row.status)+(row.result?" · "+row.result:"");list.appendChild(li)}}}catch(e){if(connected||poll){resetPair();message("error")}}finally{setTimeout(update,1800)}}update();
'''


def smoke_test():
    """Frozen HTTPS/QR/approval test: loopback only, no desktop action or phone."""
    import http.cookiejar
    import urllib.request
    import urllib.error
    core=PhoneCore();server=None;thread=None
    result=dict(passed=False,loopback_only=True,desktop_actions_executed=False,account_access=False)
    try:
        context,fingerprint=tls_context(data_dir(),'127.0.0.1')
        server=PhoneServer('127.0.0.1',core,context)
        thread=threading.Thread(target=server.serve_forever,kwargs={'poll_interval':.05},daemon=True)
        thread.start()
        # Verify the freshly generated fingerprint before trusting the fixture's
        # self-signed certificate. Application HTTP requests use full validation.
        certificate=ssl.get_server_certificate(('127.0.0.1',server.server_port),timeout=3)
        digest=hashlib.sha256(ssl.PEM_cert_to_DER_cert(certificate)).hexdigest().upper()
        assert digest==fingerprint.replace(':','')
        result['certificate_pinned']=True
        client_context=ssl.create_default_context(cadata=certificate)
        client=urllib.request.build_opener(urllib.request.ProxyHandler({}),
            urllib.request.HTTPSHandler(context=client_context),
            urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
        def call(path,payload,csrf=''):
            request=urllib.request.Request(server.origin+path,data=json.dumps(payload).encode(),headers={
                'Origin':server.origin,'Content-Type':'application/json','X-DoAI-CSRF':csrf})
            with client.open(request,timeout=3) as response:
                return json.load(response),response.headers
        pending,_=call('/pair',dict(token=core.pair_token,name='Synthetic phone'))
        assert not core.sessions
        core.decide(pending['id'],True)
        paired,headers=call('/pair-status',dict(poll=pending['poll']))
        assert all(flag in headers['Set-Cookie'] for flag in ('Secure','HttpOnly','SameSite=Strict'))
        try:call('/request',dict(kind='text',text='Synthetic test'))
        except urllib.error.HTTPError as denied:assert denied.code==403
        else:raise AssertionError('missing CSRF accepted')
        request,_=call('/request',dict(kind='text',text='Synthetic test'),paired['csrf'])
        approved=core.decide(request['id'],True)
        assert approved['text']=='Synthetic test' and approved['kind']=='text'
        core.complete(request['id'],True,'Synthetic receipt')
        png=base64.b64decode(qr_data(server.origin+'/#synthetic').split(',')[1])
        assert png.startswith(b'\x89PNG\r\n\x1a\n')
        result.update(passed=True,https=True,qr_png=True,approval_required=True,csrf_required=True)
    except Exception as error:
        result['error_type']=type(error).__name__
    finally:
        core.close()
        if server:server.shutdown();server.server_close()
        if thread:thread.join(2)
    (data_dir()/'phone-smoke.json').write_text(json.dumps(result),encoding='utf-8')
    return 0 if result['passed'] else 2
