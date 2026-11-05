"""Opt-in screen context with synthetic images only; never capture a real display."""
import base64
import json
import time
from unittest.mock import Mock,patch

import pytest
from PySide6.QtGui import QImage,QPixmap,QColor

from doai.services.screen_monitor import ScreenMonitor,screen_question
from doai.services.chat_sessions import ChatSessions
from test_voice_commands import bridge


def fake_screen(width=1920,height=1080,color='cyan'):
    image=QImage(width,height,QImage.Format_RGB32);image.fill(QColor(color))
    screen=Mock();screen.grabWindow.return_value=QPixmap.fromImage(image)
    return screen


@pytest.mark.parametrize('consent',[False,None,1,'true'])
def test_no_capture_without_explicit_boolean_consent(qt_app,consent):
    getter=Mock();monitor=ScreenMonitor(getter)
    try:
        assert monitor.start(consent=consent) is False
        monitor.capture()
        getter.assert_not_called()
        assert not monitor.enabled and not monitor.timer.isActive()
        with pytest.raises(ValueError,match='screen_unavailable'):monitor.attachment()
    finally:monitor.stop()


def test_opt_in_captures_every_three_seconds_and_keeps_only_a_small_ram_frame(qt_app,tmp_path):
    screen=fake_screen();monitor=ScreenMonitor(lambda:screen)
    try:
        assert monitor.start(consent=True)
        assert monitor.timer.isActive() and monitor.timer.interval()==3000
        screen.grabWindow.assert_called_once_with(0)
        first=monitor.attachment();decoded=QImage.fromData(base64.b64decode(first['source']['data']))
        assert decoded.width()==1600 and decoded.height()<=1000
        assert first['source']['media_type']=='image/png'
        assert monitor.snapshot()['localOnly'] and monitor.snapshot()['hasFrame']
        screen.grabWindow.return_value=fake_screen(800,600,'red').grabWindow.return_value
        monitor.capture();second=monitor.attachment()
        assert first['source']['data']!=second['source']['data']
        assert not list(tmp_path.iterdir())
    finally:monitor.stop()
    assert not monitor.timer.isActive() and monitor.image.isNull()
    assert not monitor.snapshot()['hasFrame'] and monitor.updated==0
    with pytest.raises(ValueError,match='screen_unavailable'):monitor.attachment()


def test_capture_failure_clears_old_pixels_instead_of_answering_from_them(qt_app):
    screen=fake_screen();monitor=ScreenMonitor(lambda:screen)
    try:
        monitor.start(consent=True);assert monitor.snapshot()['hasFrame']
        screen.grabWindow.side_effect=RuntimeError('synthetic capture failure')
        monitor.capture()
        assert monitor.image.isNull() and monitor.updated==0
        assert monitor.snapshot()['error']=='screen_unavailable'
        with pytest.raises(ValueError,match='screen_unavailable'):monitor.attachment()
    finally:monitor.stop()


def test_missing_or_stale_frame_cannot_be_attached(qt_app):
    screen=fake_screen();monitor=ScreenMonitor(lambda:screen)
    try:
        monitor.start(consent=True);monitor.updated=time.time()-13
        with pytest.raises(ValueError,match='screen_unavailable'):monitor.attachment()
        monitor.screen_getter=lambda:None;monitor.capture()
        assert not monitor.snapshot()['hasFrame']
    finally:monitor.stop()


@pytest.mark.parametrize('text',['Экранда қандай қате бар?','Что происходит на экране?','What is on my screen?'])
def test_screen_questions_route_in_all_three_languages(text):
    assert screen_question(text)


@pytest.fixture
def screen_bridge(bridge):
    b=bridge;b.config.language='kk';b.config.active_agent='anthropic';b.config.provider='anthropic'
    b.config.auto_fallback=True;b.config.speak_answers=False
    b.speak=Mock();b.speak_voice_answer=Mock();b.refresh_notes=Mock();b.react=Mock();b.show_card=Mock()
    b.screen_monitor.screen_getter=Mock(return_value=fake_screen())
    b.provider=Mock(supports_stream=False,last_error_type='');b.provider.history=[{'role':'user','content':'Existing ordinary question'}]
    b.test_jobs=[];b.run_job=lambda *args:b.test_jobs.append(args)
    yield b
    b.screen_monitor.stop()


def test_controller_rejects_toggle_without_settings_consent(screen_bridge):
    b=screen_bridge
    b.action('screen_monitor_toggle',json.dumps({'enabled':True}))
    assert not b.screen_monitor.enabled and not b.config.screen_monitor_enabled
    b.screen_monitor.screen_getter.assert_not_called()
    b.action('screen_monitor_toggle',json.dumps({'enabled':True,'consent':True}))
    assert b.screen_monitor.enabled and b.config.screen_monitor_enabled
    b.action('screen_monitor_stop')
    assert not b.screen_monitor.enabled and not b.config.screen_monitor_enabled
    assert b.screen_monitor.image.isNull()


def test_selected_cloud_is_never_used_for_monitored_screen_and_history_stays_private(screen_bridge,tmp_path):
    b=screen_bridge;b.config.save_history=True
    path=tmp_path/'screen-chats.json';b.chat_store=ChatSessions(path,persistent=True);b.chat_store.new('anthropic')
    cloud=b.provider;history=list(cloud.history)
    local=Mock(supports_stream=False,last_error_type='');local.reply.return_value='Synthetic private screen label'
    b.screen_monitor.start(consent=True)
    with patch('doai.island.OllamaProvider',return_value=local) as factory,patch('doai.database.save_exchange') as save:
        b.send('Экранда қандай қате бар?')
        work,done=b.test_jobs.pop(0)[:2];done(work())
        factory.assert_called_once();local.reply.assert_called_once();cloud.reply.assert_not_called()
        assert local.reply.call_args.args[1][0]['type']=='image'
        assert all(row.get('local_only') for row in b.messages[-2:])
        assert cloud.history==history
        assert not b.test_jobs
        save.assert_not_called()
        persisted=path.read_text(encoding='utf-8')
        assert 'Synthetic private screen label' not in persisted
        assert 'Экранда қандай қате бар?' not in persisted


@pytest.mark.parametrize('spoken',[False,True])
def test_local_screen_failure_never_selects_a_cloud_fallback(screen_bridge,spoken):
    b=screen_bridge;b.key='synthetic-key';b.screen_monitor.start(consent=True)
    local=Mock(supports_stream=False,last_error_type='local_unavailable');local.reply.return_value='Local model unavailable'
    cloud=b.provider
    with patch('doai.island.OllamaProvider',return_value=local),patch('doai.ai.anthropic_provider.AnthropicProvider') as cloud_factory,patch('keyring.get_password') as keyring:
        b.send('Экранда не болып жатыр?',spoken=spoken)
        work,done=b.test_jobs.pop(0)[:2];done(work())
        local.reply.assert_called_once();cloud.reply.assert_not_called();cloud_factory.assert_not_called();keyring.assert_not_called()
        assert b.config.active_agent=='anthropic'
        assert all(row.get('local_only') for row in b.messages[-2:])


def test_unavailable_screen_stops_before_any_provider_work(screen_bridge):
    b=screen_bridge;b.screen_monitor.start(consent=True)
    b.screen_monitor.screen_getter.return_value=None
    b.send('Экранда не болып жатыр?')
    b.show_card.assert_called_once();b.provider.reply.assert_not_called()
    assert not b.test_jobs and not b.attachments and not b.busy


def test_ordinary_question_never_attaches_passively_captured_pixels(screen_bridge):
    b=screen_bridge;b.screen_monitor.start(consent=True);b.provider.reply.return_value='Four'
    b.send('How much is two plus two?')
    work,done=b.test_jobs.pop(0)[:2];done(work())
    assert b.provider.reply.call_args.args[1]==[]
