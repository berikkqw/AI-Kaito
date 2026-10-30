from unittest.mock import Mock,patch
from doai.config import Config,load_config,save_config
from doai.services.messengers import MessengerHub

def hub():
    bridge=Mock();bridge.config=Config();return MessengerHub(bridge)

def test_notifications_open_the_exact_service_and_item_without_sending():
    h=hub();item=Mock();item.title.return_value='Alice';item.message.return_value='<b>Hello</b>'
    h.notify('telegram',item)
    assert h.rows[0]['body']=='<b>Hello</b>'
    with patch('doai.services.messengers.save_config'):h.activate('1')
    item.click.assert_called_once();assert h.selected=='telegram' and h.rows==[]
    assert h.bridge.tab=='messengers' and h.bridge.level==3

def test_service_selection_and_disconnect_survive_restart(tmp_path):
    h=hub()
    with patch('doai.services.messengers.save_config') as save:
        h.open('whatsapp');h.open('whatsapp');h.open('instagram');h.disconnect('whatsapp')
    assert h.enabled==['instagram'] and h.selected=='instagram' and save.call_count==3
    path=tmp_path/'config.json';save_config(h.bridge.config,path)
    assert load_config(path).messenger_services==['instagram']

def test_unknown_service_never_creates_a_profile():
    h=hub()
    with patch('doai.services.messengers.save_config') as save:h.open('https://evil.example')
    assert not h.enabled;save.assert_not_called()

def test_notification_retention_is_bounded_and_disconnect_clears_callbacks():
    h=hub()
    with patch('doai.services.messengers.save_config'):h.open('whatsapp')
    for _ in range(110):
        item=Mock();item.title.return_value='Sender';item.message.return_value='Message';h.notify('whatsapp',item)
    assert len(h.rows)==100 and len(h.actions)==100
    with patch('doai.services.messengers.save_config'):h.disconnect('whatsapp')
    assert h.rows==[] and h.actions=={} and not h.selected
