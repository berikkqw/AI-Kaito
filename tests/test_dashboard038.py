import json
from unittest.mock import Mock
from threading import Event
from doai.config import Config
from doai.services.voice_commands import parse_command as parse,Command,CommandService


def test_kazakh_music_shortcuts():
    assert parse('музыканы ауыстыр')==Command('music','next')
    assert parse('даусын азайт')==Command('volume_delta','-10')
    assert parse('дыбысты көтер')==Command('volume_delta','10')


def test_home_agent_selection_is_bounded_and_can_be_empty(qt_app):
    from doai.island import IslandController
    b=IslandController(qt_app,integration=False);b.clock.stop()
    b.pool.waitForDone(5000);qt_app.processEvents()
    b.agent_cards=Mock(return_value=[dict(id=str(i),kind='configured') for i in range(8)])
    b.run_job=Mock()
    try:
        b.action('home_agent_toggle',json.dumps({'id':'7'}))
        assert b.config.home_agents==list('012345')
        for i in range(6):b.action('home_agent_toggle',json.dumps({'id':str(i)}))
        assert b.config.home_agents_custom and b.config.home_agents==[]
        b.action('home_agent_toggle',json.dumps({'id':'7'}))
        assert b.config.home_agents==['7']
        b.action('home_agent_toggle',json.dumps({'id':'unknown'}))
        assert b.config.home_agents==['7']
    finally:b.binance.timer.stop();b.spotify.close();b.pool.waitForDone(5000)


def test_transport_targets_the_displayed_external_session(qt_app,monkeypatch):
    from doai.island import IslandController
    from doai import platform_win
    b=IslandController(qt_app,integration=False);b.clock.stop()
    b.pool.waitForDone(5000);qt_app.processEvents()
    b.media=dict(session=True,source='Telegram.Test.Session',playing=True)
    call=Mock(return_value=dict(session=True,source='Telegram.Test.Session',playing=True))
    monkeypatch.setattr(platform_win,'media_control',call)
    b.run_job=lambda work,done,*args:done(work())
    try:
        b.action('now_playing_control',json.dumps({'action':'next'}))
        call.assert_called_once_with('next','Telegram.Test.Session')
        b.action('now_playing_control',json.dumps({'action':'delete'}))
        assert call.call_count==1
    finally:b.binance.timer.stop();b.spotify.close();b.pool.waitForDone(5000)

