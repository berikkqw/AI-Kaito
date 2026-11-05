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


def test_manual_code_is_one_use_and_needs_desktop_approval():
    core=PhoneCore();code=core.snapshot()['pairCode']
    assert len(code)==6 and code.isascii() and code.isdigit()
    request=core.pair(code,'My iPhone','127.0.0.1','iphone')
    assert core.snapshot()['pairCode']=='' and not core.sessions
    with pytest.raises(PhoneError):core.pair(code,'Another phone','127.0.0.2')
    core.decide(request['id'],True)
    result,cookie=core.pair_result(request['poll'])
    assert result['status']=='connected' and core.snapshot()['devices'][0]['platform']=='iphone'
    core.status(cookie)
    assert core.snapshot()['onlineCount']==1


def test_short_code_attempt_limit_applies_across_network_peers():
    core=PhoneCore();wrong='000000' if core.pair_code!='000000' else '999999'
    for index in range(12):
        with pytest.raises(PhoneError,match='pair_invalid'):core.pair(wrong,'Guess',f'192.168.1.{index+1}')
    with pytest.raises(PhoneError,match='slow_down'):core.pair(core.pair_code,'Phone','192.168.1.100')
    assert not core.sessions and not core.requests


def test_presence_expires_without_heartbeat_and_returns_only_after_authenticated_poll():
    now=[10];core=PhoneCore(now=lambda:now[0]);cookie,csrf=pair(core)
    assert core.snapshot()['onlineCount']==1
    now[0]+=13
    assert core.snapshot()['onlineCount']==0 and core.snapshot()['devices'][0]['lastSeen']==13
    with pytest.raises(PhoneError):core.status('unauthorized')
    assert core.snapshot()['onlineCount']==0
    core.status(cookie)
    assert core.snapshot()['onlineCount']==1
    core.revoke(core.snapshot()['devices'][0]['id'])
    assert core.snapshot()['onlineCount']==0


def test_refresh_and_expiry_invalidate_manual_code():
    now=[0];core=PhoneCore(now=lambda:now[0]);code=core.pair_code;now[0]=301
    assert not core.snapshot()['pairCode']
    with pytest.raises(PhoneError,match='pair_expired'):core.pair(code,'Phone','127.0.0.1')
    core.refresh_pair();assert len(core.snapshot()['pairCode'])==6
    core.close();assert core.snapshot()['pairCode']==''


def test_approved_image_appears_in_received_preview_without_opening(qt_app,tmp_path,monkeypatch):
    import time
    from unittest.mock import patch
    from PySide6.QtCore import QBuffer,QByteArray,QIODevice
    from PySide6.QtGui import QImage
    from doai.services import phone_pairing as module
    monkeypatch.setattr(module,'data_dir',lambda:tmp_path)
    image=QImage(12,12,QImage.Format_RGB32);image.fill(0xff44aacc)
    encoded=QByteArray();buffer=QBuffer(encoded);buffer.open(QIODevice.WriteOnly);assert image.save(buffer,'PNG')
    phone=PhonePairing();phone.core=PhoneCore();cookie,csrf=pair(phone.core)
    request=phone.core.submit(cookie,csrf,dict(kind='file',name='Selected photo.png',data=base64.b64encode(bytes(encoded)).decode()))
    approved=[];phone.approved.connect(approved.append)
    try:
        with patch('PySide6.QtGui.QDesktopServices.openUrl') as open_url:
            phone.decide(request['id'],True)
            deadline=time.monotonic()+3
            while not approved and time.monotonic()<deadline:qt_app.processEvents();time.sleep(.005)
            assert len(approved)==1
            row=phone.state['received'][0]
            assert row['name']=='Selected photo.png' and row['preview'].startswith('file:///')
            assert Path(row['path']).is_file()
            open_url.assert_not_called()
            phone.openReceived('unknown');open_url.assert_not_called()
            phone.openReceived(row['id']);open_url.assert_called_once()
    finally:phone.stop()


def test_quarantined_upload_cannot_be_opened_by_received_file_action(qt_app,tmp_path,monkeypatch):
    from unittest.mock import patch
    from doai.services import phone_pairing as module
    monkeypatch.setattr(module,'data_dir',lambda:tmp_path)
    path=save_received_file(tmp_path,dict(name='unsafe.exe',data=b'synthetic'))
    phone=PhonePairing();phone.received=[dict(id='fixture',path=path)]
    try:
        with patch('PySide6.QtGui.QDesktopServices.openUrl') as open_url:
            phone.openReceived('fixture');open_url.assert_not_called()
    finally:phone.stop()


def test_phone_browser_script_parses_and_manual_entry_is_accessible():
    import shutil,subprocess
    from doai.services.phone_pairing import PHONE_JS,PHONE_HTML
    node=shutil.which('node')
    if not node:pytest.skip('Node is needed to parse browser async functions; Qt QJSEngine lacks async/await.')
    result=subprocess.run([node,'--check','-'],input=PHONE_JS,text=True,encoding='utf-8',capture_output=True,timeout=10)
    assert result.returncode==0,result.stderr
    assert 'id="pairCode"' in PHONE_HTML and 'inputmode="numeric"' in PHONE_HTML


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
