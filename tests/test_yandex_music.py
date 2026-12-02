import json
from unittest.mock import Mock
import pytest
from doai.services.yandex_music import allowed_url, media_snapshot, selected_media, SOURCE
from test_camera_conversation import bridge


@pytest.mark.parametrize('url,allowed',[
    ('https://music.yandex.ru/',True),('https://passport.yandex.kz/auth',True),
    ('https://id.yandex.ru/',True),('https://music.yandex.ru.evil.test/',False),
    ('http://music.yandex.ru/',False),('file:///C:/Users/a',False),
    ('https://user:password@music.yandex.ru/',False),('javascript:alert(1)',False),
])
def test_login_navigation_is_official_https(url,allowed):assert allowed_url(url)==allowed


def test_playback_state_is_not_inverted_and_track_changes_replace_timeline():
    first=media_snapshot(dict(title='First',playing=True,duration=200,position=83,artwork='https://img.yandex.net/1',seekable=True))
    second=media_snapshot(dict(title='Second',playing=False,duration=120,position=0,artwork='https://img.yandex.net/2',seekable=True))
    assert first['playing'] and not second['playing']
    assert (second['title'],second['position'],second['duration'],second['artwork'])==('Second',0,120,'https://img.yandex.net/2')
    assert second['source']==SOURCE and second['seekable']
    assert media_snapshot(dict(position=float('nan'),duration=float('inf'),artwork='file:///secret'))['artwork']==''


def test_external_playing_app_keeps_priority_and_paused_yandex_remains_visible():
    online={'session':True,'playing':True,'source':SOURCE}
    external={'session':True,'playing':True,'source':'Spotify.exe'}
    assert selected_media(external,online) is external
    external['playing']=False
    assert selected_media(external,online) is online
    online['playing']=False
    assert selected_media(external,online) is online
    assert selected_media(external,{}) is external


def test_yandex_control_and_stale_seek_are_routed_to_correct_player(bridge):
    bridge.yandex.track=media_snapshot(dict(title='Song',playing=True,duration=120,position=4))
    bridge.media={'session':False,'playing':False}
    bridge.yandex.control=Mock()
    bridge.action('now_playing_control',json.dumps({'action':'pause'}))
    bridge.yandex.control.assert_called_once_with('pause',0,None)
    bridge.yandex.control.reset_mock()
    bridge.action('now_playing_control',json.dumps({'action':'seek','source':'Spotify.exe','title':'Song','value':30}))
    bridge.yandex.control.assert_not_called()


def test_no_browser_process_is_created_until_open(bridge):
    assert bridge.yandex.view is None and bridge.yandex.profile is None
    assert not bridge.yandex.poll.isActive()

def test_visible_music_panel_is_not_released_when_main_stays_home(bridge):
    bridge.yandex.window=Mock()
    bridge.yandex.panel_visible=True
    bridge.tab='home'
    bridge.yandex.close=Mock()
    bridge.yandex.release_if_idle()
    bridge.yandex.close.assert_not_called()
    bridge.yandex.panel_visible=False
    bridge.yandex.track={'playing':True}
    bridge.yandex.release_if_idle()
    bridge.yandex.close.assert_not_called()
    bridge.yandex.track={'playing':False}
    bridge.yandex.release_if_idle()
    bridge.yandex.close.assert_called_once()
    bridge.yandex.window=None


def test_music_dock_opens_side_window_without_replacing_main_page(bridge):
    bridge.tab='chat';bridge.page=''
    opened=[];bridge.musicWindowRequested.connect(lambda:opened.append(True))
    bridge.action('tab',json.dumps({'tab':'music'}))
    assert opened==[True] and bridge.tab=='chat'

def test_hiding_keeps_paused_playlist_and_track_for_reopen(bridge):
    hub=bridge.yandex
    hub.window=Mock();hub.view=Mock();hub.panel_visible=False;bridge.tab='home'
    hub.rows=[{'id':'track:one','title':'One','kind':'track'}]
    hub.track={'session':True,'title':'One','position':43,'playing':False}
    original=hub.view;hub.close=Mock()
    hub.release_if_idle()
    hub.close.assert_not_called()
    hub.browse('open')
    assert hub.view is original and hub.rows[0]['title']=='One' and hub.track['position']==43
    hub.view.setUrl.assert_not_called()
    hub.view=None;hub.window=None

def test_yandex_panel_controls_ignore_other_playing_apps(bridge):
    bridge.media={'session':True,'playing':True,'source':'Spotify.exe'}
    bridge.yandex.control=Mock()
    bridge.action('yandex_control',json.dumps({'action':'play'}))
    bridge.yandex.control.assert_called_once_with('play',0,None)

def test_play_starts_first_visible_track_when_none_selected(bridge):
    hub=bridge.yandex;hub.view=Mock();hub.track={}
    hub.rows=[{'id':'track:first','kind':'track'}];hub.browse=Mock()
    assert hub.control('play')
    hub.browse.assert_called_once_with('select',{'id':'track:first'})
    hub.view=None


def test_unloaded_or_subscription_blocked_track_is_not_playing():
    state=media_snapshot(dict(title='Blocked',playing=True,duration=0,position=0))
    assert state['session'] and not state['playing']
    assert selected_media(dict(source='DoAI.exe',playing=True),state) is state


def test_failed_start_clears_when_audio_actually_becomes_ready(bridge):
    hub=bridge.yandex;hub.view=Mock();hub.track={'playing':False}
    hub.play_failed();assert hub.error=='playback'
    hub.receive_media(dict(title='Ready',playing=True,duration=120,artwork='https://example.org/new.png'))
    assert hub.track['playing'] and hub.error=='' and hub.track['artwork'].endswith('new.png')
    hub.view=None


def test_hidden_playlist_transition_gets_full_idle_grace_period(bridge):
    hub=bridge.yandex;hub.view=Mock()
    hub.receive_media(dict(title='One',playing=True,duration=120))
    hub.set_panel_visible(False)
    assert not hub.idle.isActive(), 'Hiding active playback must not arm a freeze'
    hub.receive_media(dict(title='Two',playing=False,duration=0))
    assert hub.idle.isActive(), 'Loading gap starts a fresh grace period'
    hub.receive_media(dict(title='Two',playing=True,duration=180))
    assert not hub.idle.isActive(), 'Next song cancels pending freeze'
    hub.control('pause')
    hub.receive_media(dict(title='Two',playing=False,duration=180))
    assert hub.idle.isActive(), 'Manual pause can still save resources'
    hub.idle.stop();hub.view=None


def test_media_polling_backs_off_hidden_and_keeps_visible_playback_fast(bridge):
    bridge.refresh_media=Mock();bridge.media_next_poll=0
    bridge.media_loading=False;bridge.media_command_loading=False
    bridge.level=0;bridge.yandex.panel_visible=False;bridge.media={}
    bridge.poll_media()
    assert bridge.media_clock.interval()==3000
    bridge.media={'playing':True};bridge.media_next_poll=0
    bridge.poll_media()
    assert bridge.media_clock.interval()==1500
    bridge.level=3;bridge.media_next_poll=0
    bridge.poll_media()
    assert bridge.media_clock.interval()==300
    bridge.media={'playing':False};bridge.media_next_poll=0
    bridge.poll_media()
    assert bridge.media_clock.interval()==1000
    assert bridge.refresh_media.call_count==4
