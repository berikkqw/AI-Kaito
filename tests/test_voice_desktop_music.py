from threading import Event
from unittest.mock import Mock
from doai.services.voice_commands import Command
from doai.services.voice_folders import execute_folder
from doai.services.spotify import SpotifyClient

def test_collect_reviews_each_path_and_skips_collisions(tmp_path,monkeypatch):
    from doai import platform_win
    root=tmp_path/'Desktop'
    root.mkdir()
    dest=root/'Study'
    dest.mkdir()
    for p in (root/'one.txt',root/'two.txt',dest/'two.txt'):p.write_text('abc')
    monkeypatch.setattr(platform_win,'default_folders',lambda:[None,None,root])
    monkeypatch.setattr(platform_win,'hidden_or_system',lambda path:False)
    b=Mock()
    b.ask.return_value=(True,None)
    answer=execute_folder(Command('collect_named_folder','Study'),b,Event(),'kk')
    assert answer.endswith('1') and (dest/'one.txt').is_file() and (root/'two.txt').is_file()
    assert b.ask.call_count==1

def test_liked_queues_saved_tracks_on_selected_device():
    c=SpotifyClient()
    tracks=[{'uri':'spotify:track:'+v*22,'title':v} for v in ('a','b')]
    c.liked_tracks=Mock(return_value=tracks)
    c.api=Mock()
    assert c.play_liked('device')=='a'
    c.api.assert_called_once_with('/me/player/play?device_id=device',{'uris':[t['uri'] for t in tracks]},'PUT')

