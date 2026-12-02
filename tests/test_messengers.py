from unittest.mock import Mock,patch
import time
import pytest
from doai.config import Config
from doai.services.messengers import MessengerHub

@pytest.fixture
def hub(qt_app):
 b=Mock();b.config=Config();b.integration=False;b.tab='whatsapp'
 h=MessengerHub(b)
 yield h
 h.shutdown()
 for w in h.workers.values():w.shutdown(wait=True)

def wait(h,app):
 deadline=time.monotonic()+3
 while any(s['busy'] for s in h.states.values()) and time.monotonic()<deadline:
  app.processEvents();time.sleep(.005)
 assert not any(s['busy'] for s in h.states.values())

def connected(h):
 s=h.states['whatsapp'];s.update(status='connected',chat='alice',title='Alice',chats=[dict(id='alice',name='Alice',preview='',unread=1)],draft='Hello')
 client=Mock();client.send.return_value=dict(id='sent',text='Hello',mine=True);h.clients['whatsapp']=client
 return client

def test_send_exact_recipient_once_and_keep_draft_until_ack(hub,qt_app):
 c=connected(hub)
 assert hub.submit('whatsapp','send',dict(chat='alice',text='Hello'))
 assert not hub.submit('whatsapp','send',dict(chat='alice',text='Hello'))
 assert hub.states['whatsapp']['draft']=='Hello'
 wait(hub,qt_app);c.send.assert_called_once_with('alice','Hello')
 assert hub.states['whatsapp']['draft']=='' and hub.states['whatsapp']['messages'][0]['mine']

def test_failed_delivery_preserves_draft_and_does_not_retry(hub,qt_app):
 c=connected(hub);c.send.side_effect=TimeoutError('secret content')
 hub.submit('whatsapp','send',dict(chat='alice',text='Hello'));wait(hub,qt_app)
 assert hub.states['whatsapp']['draft']=='Hello'
 assert hub.states['whatsapp']['error']=='messenger_send_unknown'
 c.send.assert_called_once()

def test_unknown_recipient_and_blank_text_never_send(hub):
 c=connected(hub)
 assert not hub.submit('whatsapp','send',dict(chat='stranger',text='Hello'))
 assert not hub.submit('whatsapp','send',dict(chat='alice',text=' '))
 c.send.assert_not_called()

def test_switching_service_does_not_redirect_queued_reply(hub,qt_app):
 c=connected(hub);hub.submit('whatsapp','send',dict(chat='alice',text='Hello'));hub.open('telegram');wait(hub,qt_app)
 c.send.assert_called_once_with('alice','Hello');assert hub.snapshot()['service']=='telegram'

def test_qr_stage_is_not_connected(hub):
 hub.finish('whatsapp',dict(op='connect',stage='qr',qr='data:image/png;base64,abc'))
 assert hub.states['whatsapp']['status']=='login' and not hub.enabled

def test_unread_activity_only_counts_changes(hub):
 connected(hub);hub.states['whatsapp']['chat']='';hub.states['whatsapp']['chats'][0]['activity']='old'
 hub.finish('whatsapp',dict(op='poll',chats=[dict(id='alice',name='Alice',preview='',unread=0,activity='new')]))
 assert hub.states['whatsapp']['chats'][0]['unread']==2

def test_background_completion_does_not_replace_another_thread(hub):
 connected(hub);hub.states['whatsapp']['chat']='bob'
 hub.finish('whatsapp',dict(op='read',chat='alice',messages=[dict(id='1',text='Private',mine=False)]))
 assert hub.states['whatsapp']['messages']==[]

def test_telegram_disconnect_closes_its_loop_without_an_account():
 import asyncio
 from telethon import TelegramClient
 from telethon.sessions import StringSession
 from doai.services.messenger_clients import TelegramClient as Adapter
 a=Adapter();a.loop=asyncio.new_event_loop();asyncio.set_event_loop(a.loop)
 a.client=TelegramClient(StringSession(),1,'0'*32,loop=a.loop)
 a.close();assert a.loop.is_closed()
 asyncio.set_event_loop(None)

def test_whatsapp_accepts_empty_initial_sync_without_failure():
 from doai.services.messenger_clients import WhatsAppClient
 client=WhatsAppClient();client.request=Mock(return_value={'data':None})
 try:
  assert client.chats()==[] and client.messages('alice@s.whatsapp.net')==[]
 finally:client.close()

def test_whatsapp_reply_uses_exact_jid_and_text():
 from doai.services.messenger_clients import WhatsAppClient
 client=WhatsAppClient();client.request=Mock(return_value={'message_id':'sent'})
 try:
  result=client.send('123@g.us','Сәлем <test>')
  client.request.assert_called_once_with('POST','/send/message',{'phone':'123@g.us','message':'Сәлем <test>'})
  assert result=={'id':'sent','text':'Сәлем <test>','mine':True}
 finally:client.close()


@pytest.fixture
def instagram_sdk(monkeypatch):
 """No account, network or real credentials: only the SDK adapter boundary."""
 import sys
 from types import SimpleNamespace
 client=Mock();client.username='';client.get_settings.return_value={'cookies':{'sessionid':'synthetic'}}
 factory=Mock(return_value=client)
 monkeypatch.setitem(sys.modules,'instagrapi',SimpleNamespace(Client=factory))
 with patch('doai.services.messenger_clients.load',return_value={}) as load,patch('doai.services.messenger_clients.save') as save:
  yield client,factory,load,save


def named_error(name):return type(name,(Exception,),{})('private response must never reach UI')


def test_instagram_code_only_resumes_pending_login_and_never_saves_password(instagram_sdk):
 from doai.services.messenger_clients import InstagramClient,LoginRequired
 sdk,factory,load,save=instagram_sdk;sdk.login.side_effect=[named_error('TwoFactorRequired'),True]
 client=InstagramClient()
 with pytest.raises(LoginRequired) as exc:client.connect({'username':'synthetic','password':'not-a-real-password'})
 assert exc.value.stage=='twofactor' and exc.value.error=='messenger_twofactor'
 save.assert_not_called()
 client.connect({'code':'123 456'})
 assert sdk.login.call_args_list[-1].args==('synthetic','not-a-real-password')
 assert sdk.login.call_args_list[-1].kwargs=={'verification_code':'123456'}
 assert not client.pending
 assert save.call_args.args[1]=={'version':1,'username':'synthetic','settings':{'cookies':{'sessionid':'synthetic'}}}
 factory.assert_called_once();client.close()


def test_instagram_challenge_retry_preserves_login_context_without_solving_it(instagram_sdk):
 from doai.services.messenger_clients import InstagramClient,LoginRequired
 sdk,factory,load,save=instagram_sdk;sdk.login.side_effect=[named_error('ChallengeRequired'),True]
 client=InstagramClient()
 with pytest.raises(LoginRequired) as exc:client.connect({'username':'synthetic','password':'fixture'})
 assert exc.value.stage=='challenge' and exc.value.error=='messenger_challenge'
 sdk.challenge_resolve.assert_not_called()
 client.connect({'retry':True})
 assert sdk.login.call_args.args==('synthetic','fixture');assert sdk.login.call_count==2
 client.close()


def test_instagram_incorrect_twofactor_code_keeps_pending_credentials_for_next_code(instagram_sdk):
 from doai.services.messenger_clients import InstagramClient,LoginRequired
 sdk,factory,load,save=instagram_sdk;sdk.login.side_effect=[named_error('TwoFactorRequired'),named_error('BadCredentials'),True]
 client=InstagramClient()
 with pytest.raises(LoginRequired):client.connect({'username':'synthetic','password':'fixture'})
 with pytest.raises(LoginRequired) as exc:client.connect({'code':'123456'})
 assert exc.value.stage=='twofactor' and exc.value.error=='messenger_code_rejected'
 assert client.pending['username']=='synthetic'
 client.connect({'code':'654321'})
 assert sdk.login.call_args.kwargs=={'verification_code':'654321'};client.close()


def test_instagram_expired_session_requests_login_not_a_phone_challenge(instagram_sdk):
 from doai.services.messenger_clients import InstagramClient,LoginRequired
 sdk,factory,load,save=instagram_sdk
 load.return_value={'version':1,'username':'fixture','settings':{'cookies':{'sessionid':'expired'}}}
 sdk.direct_threads.side_effect=named_error('LoginRequired')
 client=InstagramClient()
 with pytest.raises(LoginRequired) as exc:client.connect({'resume':True})
 assert exc.value.stage=='login' and exc.value.error=='messenger_session_expired'
 sdk.login.assert_not_called();save.assert_not_called();client.close()


def test_instagram_explicit_password_uses_fresh_client_after_expired_session(instagram_sdk):
 from doai.services.messenger_clients import InstagramClient,LoginRequired
 sdk,factory,load,save=instagram_sdk
 load.return_value={'version':1,'username':'fixture','settings':{'cookies':{'sessionid':'expired'}}}
 sdk.direct_threads.side_effect=named_error('LoginRequired')
 client=InstagramClient()
 with pytest.raises(LoginRequired):client.connect({'resume':True})
 new_sdk=Mock();new_sdk.username='';new_sdk.get_settings.return_value={};factory.return_value=new_sdk
 client.connect({'username':'fixture','password':'new-fixture'})
 sdk.private.close.assert_called_once();new_sdk.set_settings.assert_not_called()
 new_sdk.login.assert_called_once_with('fixture','new-fixture',verification_code='');client.close()


def test_instagram_rejects_malformed_code_before_request(instagram_sdk):
 from doai.services.messenger_clients import InstagramClient,LoginRequired
 sdk,factory,load,save=instagram_sdk;client=InstagramClient()
 with pytest.raises(LoginRequired) as exc:client.connect({'code':'12ABCD'})
 assert exc.value.error=='messenger_invalid_code';factory.assert_not_called()


@pytest.mark.parametrize('exception,key,stage',[
 ('BadPassword','messenger_bad_credentials','login'),
 ('ChallengeUnknownStep','messenger_challenge','challenge'),
 ('PleaseWaitFewMinutes','messenger_rate_limited',None),
 ('ClientConnectionError','messenger_network_timeout',None),
 ('UnexpectedError','messenger_connection_error',None),
])
def test_instagram_errors_are_typed_and_do_not_disclose_server_response(exception,key,stage):
 from doai.services.messenger_clients import instagram_failure,LoginRequired
 failure=instagram_failure(named_error(exception))
 assert (failure.error if isinstance(failure,LoginRequired) else failure.code)==key
 assert getattr(failure,'stage',None)==stage
 assert 'private response' not in str(failure)


def test_instagram_poll_rate_limit_delays_retry_and_explains_in_selected_language(hub,qt_app):
 hub.selected='instagram';hub.bridge.tab='instagram';hub.bridge.config.language='kk'
 client=Mock();client.chats.side_effect=named_error('PleaseWaitFewMinutes');hub.clients['instagram']=client
 hub.states['instagram']['status']='connected'
 assert hub.submit('instagram','poll');wait(hub,qt_app)
 state=hub.snapshot();assert state['error']=='messenger_rate_limited' and 295<=state['retryAfter']<=300
 assert '5 минут' in state['help']
 assert not hub.submit('instagram','poll');client.chats.assert_called_once()


def test_whatsapp_saved_contacts_override_chat_names_and_keep_lid_separate():
 from doai.services.messenger_clients import WhatsAppClient
 client=WhatsAppClient()
 contacts={'data':[{'jid':'77001112233@s.whatsapp.net','name':'Анам'},{'jid':'123@s.whatsapp.net','name':'Saved PN'}]}
 chats={'data':[{'jid':'77001112233:2@s.whatsapp.net','name':'Push name'}, {'jid':'123@lid','name':'LID name'},{'jid':'123@g.us','name':'Our group'}]}
 client.request=Mock(side_effect=lambda method,path:contacts if path=='/user/my/contacts' else chats)
 try:
  assert [row['name'] for row in client.chats()]==['Анам','LID name','Our group','Saved PN']
  assert [row['id'] for row in client.chats()]==['77001112233:2@s.whatsapp.net','123@lid','123@g.us','123@s.whatsapp.net']
  assert [row['name'] for row in client.chats() if row['contact']]==['Анам','Saved PN']
  assert sum(call.args[1]=='/user/my/contacts' for call in client.request.call_args_list)==1
 finally:client.close()


def test_whatsapp_unavailable_contacts_does_not_break_chat_sync():
 import requests
 from doai.services.messenger_clients import WhatsAppClient
 client=WhatsAppClient();client.request=Mock(side_effect=[requests.HTTPError(),{'data':[{'jid':'1@s.whatsapp.net','name':'Available chat'}]}])
 try:assert client.chats()[0]['name']=='Available chat'
 finally:client.close()


def test_whatsapp_contact_without_previous_chat_opens_empty():
 import requests
 from doai.services.messenger_clients import WhatsAppClient
 client=WhatsAppClient();response=requests.Response();response.status_code=404
 client.request=Mock(side_effect=requests.HTTPError(response=response))
 try:
  assert client.messages('123@s.whatsapp.net')==[]
  response.status_code=401
  with pytest.raises(requests.HTTPError):client.messages('123@s.whatsapp.net')
 finally:client.close()


def test_whatsapp_qr_resume_waits_only_until_token_expiry():
 from doai.services.messenger_clients import WhatsAppClient,LoginRequired
 client=WhatsAppClient();client.process=Mock();client.process.poll.return_value=None
 client.qr_at=time.monotonic();client.base='http://127.0.0.1:1234'
 client.request=Mock(return_value={'is_logged_in':False})
 response=Mock();response.content=b'\x89PNGsynthetic';client.http.get=Mock(return_value=response)
 try:
  with pytest.raises(LoginRequired) as waiting:client.connect({'resume':True})
  assert waiting.value.stage=='qr' and not waiting.value.qr
  client.qr_at=time.monotonic()-46
  client.request=Mock(side_effect=[{'is_logged_in':False},{'qr_link':'/statics/new.png'}])
  with pytest.raises(LoginRequired) as renewed:client.connect({'resume':True})
  assert renewed.value.qr.startswith('data:image/png;base64,')
  client.request.assert_any_call('GET','/devices/doai/login')
 finally:client.close()


def test_whatsapp_new_saved_name_refreshes_current_chat_title(hub):
 connected(hub)
 hub.finish('whatsapp',dict(op='poll',chats=[dict(id='alice',name='Saved contact',preview='',unread=0)]))
 assert hub.states['whatsapp']['title']=='Saved contact'

def test_whatsapp_group_name_uses_joined_group_metadata():
 from doai.services.messenger_clients import WhatsAppClient
 client=WhatsAppClient()
 responses={'/user/my/contacts':{'data':[]},'/chats?limit=100':{'data':[{'jid':'123@g.us','name':'Group 123'}]},'/user/my/groups':{'data':[{'JID':'123@g.us','Name':'Отбасы'}]}}
 client.request=Mock(side_effect=lambda method,path:responses[path])
 try:
  assert client.chats()[0]['name']=='Отбасы'
  client.chats()
  assert sum(c.args[1]=='/user/my/groups' for c in client.request.call_args_list)==1
 finally:client.close()
