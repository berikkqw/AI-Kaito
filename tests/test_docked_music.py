import json
import wave
from pathlib import Path
from unittest.mock import Mock
import pytest
from PySide6.QtCore import QUrl,QPoint
from PySide6.QtGui import QWindow
from PySide6.QtTest import QTest,QSignalSpy
from doai.services.music import MusicLibrary,MusicPlayer


def test_library_import_favorites_restart_and_removal_never_deletes_files(tmp_path):
    song=tmp_path/'Song.wav';song.write_bytes(b'test')
    other=tmp_path/'Other.txt';other.write_text('not audio')
    library=MusicLibrary(tmp_path/'library.json')
    urls=[QUrl.fromLocalFile(str(song)).toString(),QUrl.fromLocalFile(str(other)).toString(),'https://example.com/a.mp3']
    rows=library.add(urls+urls)
    local=[r for r in rows if r['kind']=='file'];assert len(local)==1
    library.favorite(local[0]['id'])
    restored=MusicLibrary(library.path)
    assert next(r for r in restored.snapshot() if r['id']==local[0]['id'])['favorite']
    restored.remove(local[0]['id']);assert song.exists()
    assert len(restored.snapshot())==3


def test_radio_playlist_rejects_arbitrary_or_credentialed_destinations(tmp_path,monkeypatch):
    from doai.services import music
    response=Mock();response.__enter__=Mock(return_value=response);response.__exit__=Mock(return_value=False)
    monkeypatch.setattr(music.urllib.request,'urlopen',lambda *a,**k:response)
    library=MusicLibrary(tmp_path/'library.json')
    for invalid in ('https://somafm.com.evil.invalid/private','file:///C:/private','https://name:secret@ice6.somafm.com/a'):
        response.read.return_value=('File1='+invalid).encode()
        with pytest.raises(ValueError):library.resolve('radio:groovesalad')
    response.read.return_value=b'[playlist]\nFile1=https://ice6.somafm.com/groovesalad-128-mp3'
    assert library.resolve('radio:groovesalad')[1].startswith('https://ice6.somafm.com/')


def test_audio_engine_is_lazy_and_queue_controls_work(qt_app):
    player=MusicPlayer(qt_app);assert player.player is None
    player.row={'id':'a'};player.queue=['a','b','c']
    assert player.adjacent(1)=='b' and player.adjacent(-1)=='c'
    player.command('shuffle');assert player.adjacent(1) in ('b','c')
    player.command('volume',999);assert player.state['volume']==100
    player.command('repeat');assert player.state['repeat']
    player.prepare();player.command('stop');assert not player.state['loading']
    assert player.player is None


def test_native_audio_play_pause_seek_and_stop_on_synthetic_silence(tmp_path):
    # Audio drivers and Qt widget tests have independent application lifecycles.
    import os,sys,subprocess
    root=Path(__file__).resolve().parents[1]
    env=dict(os.environ,DOAI_DATA_DIR=str(tmp_path/'audio'))
    code="import sys;sys.path[:0]=['.deps','.'];from doai.island import main;sys.argv.append('--music-smoke-test');raise SystemExit(main())"
    result=subprocess.run([sys.executable,'-c',code],cwd=root,env=env,capture_output=True,timeout=30)
    assert result.returncode==0,result.stderr.decode(errors='replace')
    assert json.loads((tmp_path/'audio/music-smoke.json').read_text())==dict(passed=True,seek=True,muted=True)


def test_top_dock_two_corners_and_duplicate_mask_is_cached(qt_app):
    from doai.island import IslandController
    bridge=IslandController(qt_app,integration=False);window=QWindow();window.resize(560,360)
    try:
        bridge.config.position={'x':.5,'y':.7};bridge.bind(window)
        assert window.y()==window.screen().geometry().top()
        bridge.mask(20,0,520,190,22)
        assert window.mask().contains(QPoint(21,1))
        assert not window.mask().contains(QPoint(21,189))
        original=window.setMask;window.setMask=Mock(wraps=original)
        bridge.mask(20,0,520,190,22);assert window.setMask.call_count==0
        bridge.mask(20,0,520,191,22);assert window.setMask.call_count==1
    finally:bridge.clock.stop();bridge.pool.waitForDone(5000);qt_app.processEvents()


def test_token_bursts_are_coalesced_without_losing_content(qt_app):
    from doai.island import IslandController
    bridge=IslandController(qt_app,integration=False)
    try:
        bridge.clock.stop();bridge.pool.waitForDone(5000);qt_app.processEvents()
        bridge.messages=[dict(role='assistant',text='')];spy=QSignalSpy(bridge.changed)
        for _ in range(200):bridge.append_token('a')
        assert spy.count()==0
        QTest.qWait(90)
        assert spy.count()==1 and bridge.messages[0]['text']=='a'*200
        assert 'messages' not in bridge.state and bridge.state['messageCount']==1
    finally:bridge.clock.stop();bridge.stream_update.stop();bridge.pool.waitForDone(5000);qt_app.processEvents()


def test_single_instance_repeated_launch_reveals_existing(qt_app,tmp_path):
    from doai.services.instance import InstanceGuard
    first=InstanceGuard(tmp_path,qt_app);shown=[]
    assert first.acquire(lambda:shown.append(True))
    try:
        second=InstanceGuard(tmp_path,qt_app)
        assert not second.acquire(lambda:None)
        QTest.qWait(100);assert shown==[True]
    finally:first.server.close()


def test_queue_stops_at_the_last_track_without_repeat(qt_app):
    from PySide6.QtMultimedia import QMediaPlayer
    player=MusicPlayer(qt_app);player.queue=['a','b'];player.row={'id':'a'};advance=QSignalSpy(player.advance)
    player.status_changed(QMediaPlayer.EndOfMedia);assert advance.count()==1
    player.row={'id':'b'};player.status_changed(QMediaPlayer.EndOfMedia);assert advance.count()==1
