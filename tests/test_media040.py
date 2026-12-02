import json
from doai.island import IslandController

def controller(app):
 b=IslandController(app,integration=False);b.clock.stop();b.pool.waitForDone(5000);app.processEvents()
 return b

def test_old_poll_cannot_overwrite_transport_result(qt_app):
 b=controller(qt_app);jobs=[];b.run_job=lambda work,done,*args:jobs.append((work,done))
 try:
  b.media=dict(session=True,source='Spotify',playing=True)
  b.refresh_media();old=jobs[-1][1]
  b.action('now_playing_control',json.dumps({'action':'pause'}));new=jobs[-1][1]
  new(dict(session=True,source='Spotify',playing=False))
  old(dict(session=True,source='Spotify',playing=True))
  assert not b.media['playing'] and not b.media_loading
 finally:b.binance.timer.stop();b.spotify.close()

def test_volume_changes_are_coalesced_and_serial(qt_app,monkeypatch):
 from doai import platform_win
 b=controller(qt_app);jobs=[];values=[];b.run_job=lambda work,done,*args:jobs.append((work,done))
 monkeypatch.setattr(platform_win,'volume_control',lambda value,mute:values.append(value) or dict(value=value,muted=False))
 try:
  for i in range(30):b.action('volume_set',json.dumps({'value':i}))
  assert not jobs
  b.volume_flush.stop();b.flush_volume();assert len(jobs)==1
  b.action('volume_set',json.dumps({'value':70}));b.flush_volume();assert len(jobs)==1
  work,done=jobs[0];done(work());b.volume_flush.stop();b.flush_volume()
  work,done=jobs[1];done(work());assert values==[29,70]
 finally:b.volume_flush.stop();b.binance.timer.stop();b.spotify.close()
