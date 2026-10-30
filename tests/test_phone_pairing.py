"""Phone protocol tests use a synthetic loopback HTTPS server, never the LAN."""
import base64
import hashlib
import http.cookiejar
import json
from pathlib import Path
import ssl
import threading
import urllib.error
import urllib.request

import pytest

from doai.services.phone_pairing import (PhoneCore, PhoneError, PhonePairing, PhoneServer,
    MAX_FILE, SESSION_SECONDS, clean_name, save_received_file, tls_context, qr_data)


def pair(core):
    request=core.pair(core.pair_token,'Test phone','127.0.0.1')
    assert request['status']=='pending'
    assert core.decide(request['id'],True) is None
    status,cookie=core.pair_result(request['poll'])
    return cookie,status['csrf']


def test_pair_is_one_use_and_requires_fresh_desktop_approval():
    core=PhoneCore();token=core.pair_token
    pending=core.pair(token,'My phone','192.168.1.2')
    assert not core.sessions
    assert core.pair_result(pending['poll'])==({'status':'pending'},'')
    with pytest.raises(PhoneError):core.pair(token,'Other phone','192.168.1.3')
    core.decide(pending['id'],False)
    assert core.pair_result(pending['poll'])==({'status':'declined'},'')
    assert not core.sessions


def test_token_expiry_cannot_be_bypassed_with_a_delayed_approval():
    now=[0];core=PhoneCore(now=lambda:now[0]);token=core.pair_token
    now[0]=301
    with pytest.raises(PhoneError,match='pair_expired'):core.pair(token,'Phone','127.0.0.1')
    core.refresh_pair();pending=core.pair(core.pair_token,'Phone','127.0.0.1')
    now[0]+=181
    core.decide(pending['id'],True)
    assert not core.sessions
    assert core.pair_result(pending['poll'])[0]['status']=='expired'


def test_commands_never_execute_before_approval_and_cannot_be_approved_twice():
    core=PhoneCore();cookie,csrf=pair(core)
    row=core.submit(cookie,csrf,dict(kind='command',text='YouTube аш'))
    assert not core.current(row['id'])
    action=core.decide(row['id'],True)
    assert action['text']=='YouTube аш' and action['kind']=='command'
    assert 'session' not in action
    assert core.current(row['id'])
    assert core.decide(row['id'],True) is None
    core.complete(row['id'],True,'Command accepted.')
    assert core.status(cookie)['requests'][0]['status']=='done'
    assert not core.current(row['id'])


def test_cookie_and_csrf_are_both_required():
    core=PhoneCore();cookie,csrf=pair(core)
    for bad_cookie,bad_csrf in [('',csrf),(cookie,''),(cookie,'wrong'),(cookie,None)]:
        with pytest.raises(PhoneError):core.submit(bad_cookie,bad_csrf,dict(kind='text',text='hello'))
    assert core.snapshot()['pending']==[]


def test_revoke_and_stop_invalidate_pending_actions_and_sessions():
    core=PhoneCore();cookie,csrf=pair(core)
    row=core.submit(cookie,csrf,dict(kind='command',text='Open YouTube'))
    core.decide(row['id'],True)
    core.revoke(core.snapshot()['devices'][0]['id'])
    assert not core.current(row['id'])
    with pytest.raises(PhoneError):core.status(cookie)
    core.refresh_pair();cookie,csrf=pair(core);core.close()
    with pytest.raises(PhoneError):core.submit(cookie,csrf,dict(kind='text',text='hello'))
    assert core.snapshot()['devices']==[]


def test_sessions_expire_even_when_the_phone_stays_open():
    now=[0];core=PhoneCore(now=lambda:now[0]);cookie,_=pair(core)
    now[0]=SESSION_SECONDS+1
    with pytest.raises(PhoneError,match='not_connected'):core.status(cookie)


@pytest.mark.parametrize('name',['../x','C:\\x','x/y','x:y','', 'a'*121])
def test_phone_filenames_cannot_be_paths(name):
    with pytest.raises(PhoneError):clean_name(name)


def test_upload_only_saves_after_approval_and_unknown_types_are_quarantined(tmp_path):
    core=PhoneCore();cookie,csrf=pair(core);content=b'plain synthetic content'
    request=core.submit(cookie,csrf,dict(kind='file',name='script.exe',data=base64.b64encode(content).decode()))
    assert not list(tmp_path.iterdir())
    action=core.decide(request['id'],True)
    path=Path(save_received_file(tmp_path,action))
    assert path.parent==tmp_path/'phone-inbox' and path.suffix=='.upload'
    assert path.read_bytes()==content
    second=Path(save_received_file(tmp_path,dict(name='document.pdf',data=b'synthetic PDF')))
    assert second.suffix=='.pdf' and second!=path
    assert path.read_bytes()==content


def test_declined_upload_is_discarded_and_never_returns_a_write_action():
    core=PhoneCore();cookie,csrf=pair(core)
    request=core.submit(cookie,csrf,dict(kind='file',name='file.txt',data=base64.b64encode(b'test').decode()))
    assert core.decide(request['id'],False) is None
    assert 'data' not in core.requests[request['id']]
    assert core.status(cookie)['requests'][0]['status']=='declined'


def test_oversized_file_and_unknown_request_kind_are_rejected():
    core=PhoneCore();cookie,csrf=pair(core)
    with pytest.raises(PhoneError,match='file_too_large'):
        core.submit(cookie,csrf,dict(kind='file',name='big.bin',data=base64.b64encode(b'a'*(MAX_FILE+1)).decode()))
    with pytest.raises(PhoneError,match='invalid_request'):
        core.submit(cookie,csrf,dict(kind='shell',text='anything'))


def test_snapshots_expose_neither_bearer_credentials_nor_file_contents():
    core=PhoneCore();cookie,csrf=pair(core)
    encoded=base64.b64encode(b'private synthetic upload').decode()
    core.submit(cookie,csrf,dict(kind='file',name='test.txt',data=encoded))
    snapshot=json.dumps(core.snapshot())
    assert cookie not in snapshot and csrf not in snapshot and encoded not in snapshot


def test_qr_is_a_real_png_and_private_key_is_removed_after_load(tmp_path):
    context,fingerprint=tls_context(tmp_path,'127.0.0.1')
    assert context.minimum_version==ssl.TLSVersion.TLSv1_2
    assert len(fingerprint.split(':'))==32
    assert not list(tmp_path.iterdir())
    raw=base64.b64decode(qr_data('https://127.0.0.1:12345/#test').split(',')[1])
    assert raw.startswith(b'\x89PNG\r\n\x1a\n')


def test_no_listener_starts_with_qobject_and_stop_cancels_a_pending_start(qt_app):
    phone=PhonePairing()
    assert not phone.state['enabled'] and not phone.state['starting'] and phone.core is None
    class Server:
        stopped=False
        def shutdown(self):self.stopped=True
        def server_close(self):self.stopped=True
    token=phone.generation;server=Server();core=PhoneCore()
    phone.stop()
    phone._started(token,dict(server=server,core=core))
    assert not phone.state['enabled'] and core.closed
    phone.stop()


def test_https_flow_auth_origin_csrf_and_cookie_flags(tmp_path):
    core=PhoneCore();context,fingerprint=tls_context(tmp_path,'127.0.0.1')
    server=PhoneServer('127.0.0.1',core,context)
    thread=threading.Thread(target=server.serve_forever,kwargs={'poll_interval':.05},daemon=True);thread.start()
    try:
        # Bootstrap the fixture certificate, pin it, then use full TLS validation.
        certificate=ssl.get_server_certificate(('127.0.0.1',server.server_port))
        digest=hashlib.sha256(ssl.PEM_cert_to_DER_cert(certificate)).hexdigest().upper()
        assert digest==fingerprint.replace(':','')
        client_context=ssl.create_default_context(cadata=certificate)
        jar=http.cookiejar.CookieJar()
        client=urllib.request.build_opener(urllib.request.ProxyHandler({}),urllib.request.HTTPSHandler(context=client_context),urllib.request.HTTPCookieProcessor(jar))
        def request(path,payload=None,origin=None,csrf=''):
            headers={'Content-Type':'application/json','Origin':origin or server.origin,'X-DoAI-CSRF':csrf}
            req=urllib.request.Request(server.origin+path,data=json.dumps(payload).encode() if payload is not None else None,headers=headers)
            return client.open(req,timeout=3)
        with request('/') as response:
            assert b'Kaito' in response.read() and response.headers['Cache-Control']=='no-store'
            assert "frame-ancestors 'none'" in response.headers['Content-Security-Policy']
        with pytest.raises(urllib.error.HTTPError) as denied:request('/status')
        assert denied.value.code==401
        with pytest.raises(urllib.error.HTTPError) as denied:request('/pair',dict(token=core.pair_token,name='Phone'),origin='https://evil.example')
        assert denied.value.code==403 and core.pair_token
        with request('/pair',dict(token=core.pair_token,name='Phone')) as response:pending=json.load(response)
        core.decide(pending['id'],True)
        with request('/pair-status',dict(poll=pending['poll'])) as response:
            assert all(flag in response.headers['Set-Cookie'] for flag in ('Secure','HttpOnly','SameSite=Strict'))
            result=json.load(response)
        csrf=result['csrf']
        with request('/status') as response:assert json.load(response)['connected']
        missing=urllib.request.Request(server.origin+'/request',data=json.dumps(dict(kind='text',text='hello')).encode(),headers={'Content-Type':'application/json','Origin':server.origin})
        with pytest.raises(urllib.error.HTTPError) as denied:client.open(missing,timeout=3)
        assert denied.value.code==403
        with pytest.raises(urllib.error.HTTPError) as denied:request('/request',dict(kind='text',text='hello'),csrf='bad')
        assert denied.value.code==403
        with request('/request',dict(kind='text',text='hello'),csrf=csrf) as response:identifier=json.load(response)['id']
        assert core.decide(identifier,True)['text']=='hello'
    finally:
        core.close();server.shutdown();server.server_close();thread.join(2)
