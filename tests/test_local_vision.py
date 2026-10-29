import copy
from threading import Event
from unittest.mock import Mock, patch
from PySide6.QtGui import QPixmap, QColor
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QLabel, QPushButton
from doai.ai.ollama_provider import OllamaProvider
from doai.config import Config
from test_ui import configure, wait_until


def make_provider(replies=None, **options):
    calls = []
    replies = iter(replies or [{'role':'assistant','content':'A test image.'}] * 8)
    def transport(route,payload,cancelled):
        calls.append((route,copy.deepcopy(payload)))
        if route == 'show':
            return {'capabilities':['completion','vision','tools','thinking']}
        return next(replies)
    return OllamaProvider(Config(language='en',**options),transport,lambda _:None),calls


def attachment(data='image-one'):
    return {'type':'image','source':{'data':data}}


def test_images_route_to_separate_local_model_without_tools():
    p,calls=make_provider()
    execute=Mock()
    p.reply('Read screen',[attachment()],execute,Event())
    assert calls[0][1]['model']=='qwen3.5:2b'
    payload=calls[1][1]
    assert payload['model']=='qwen3.5:2b'
    assert payload['messages'][-1]['images']==['image-one']
    assert 'tools' not in payload
    assert payload['keep_alive']=='0s'
    execute.assert_not_called()
    p.reply('What does the code mean?',[],execute,Event())
    assert calls[-1][1]['model']=='qwen3.5:2b'


def test_latest_screenshot_replaces_old_pixels_and_clear_resets_chat():
    p,calls=make_provider()
    p.reply('one',[attachment()],Mock(),Event())
    p.reply('two',[attachment('image-two')],Mock(),Event())
    images=[m['images'] for m in calls[-1][1]['messages'] if 'images' in m]
    assert images==[['image-two']]
    p.clear()
    p.reply('Hello',[],Mock(),Event())
    assert calls[-1][1]['model']=='qwen3:4b-local'
    assert 'tools' in calls[-1][1]


def test_vision_cannot_execute_actions_or_fall_back_to_cloud():
    tool={'role':'assistant','tool_calls':[{'function':{'name':'open_website','arguments':{'url':'https://example.com'}}}]}
    p,calls=make_provider([tool]);execute=Mock()
    assert 'analysis only' in p.reply('Look',[attachment()],execute,Event())
    execute.assert_not_called();assert not p.history
    p,calls=make_provider(local_vision_model='vision:cloud')
    assert 'only accepts local' in p.reply('Look',[attachment()],execute,Event())
    assert not calls


def test_cancel_during_capture_delay_never_captures(window):
    configure(window)
    screen=Mock()
    with patch.object(window,'screen',return_value=screen):
        window.screen_prompt()
        window.card.content.allow.click()
        window.collapse()
        QTest.qWait(450)
        screen.grabWindow.assert_not_called()
        assert not window.attachments
        assert not window.busy


def test_preview_requires_send_and_cancel_discards_pixels(window):
    configure(window)
    picture=QPixmap(800,500);picture.fill(QColor('blue'))
    screen=Mock();screen.grabWindow.return_value=picture
    with patch.object(window,'screen',return_value=screen):
        window.screen_prompt()
        window.card.content.allow.click()
        wait_until(lambda:window.mode=='screen_preview')
        assert window.chat_job is None
        assert any(not label.pixmap().isNull() for label in window.card.content.findChildren(QLabel))
        buttons=window.card.content.findChildren(QPushButton)
        next(b for b in buttons if b.text()==window.t('cancel')).click()
        assert not window.attachments
