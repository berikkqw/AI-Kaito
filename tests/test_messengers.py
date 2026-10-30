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
