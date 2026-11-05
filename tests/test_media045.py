from doai.island import IslandController

def test_failed_poll_releases_latch_and_preserves_last_snapshot(qt_app):
    b=IslandController(qt_app,integration=False);b.clock.stop();jobs=[]
    b.run_job=lambda work,done,error,on_error:jobs.append((done,on_error))
    try:
        b.media={'session':True,'playing':True,'title':'Current'}
        b.refresh_media();assert b.media_loading
        b.refresh_media();assert len(jobs)==1
        jobs[0][1]('timeout')
        assert not b.media_loading and b.media['title']=='Current'
        b.media_next_poll=0;b.poll_media();assert len(jobs)==2
        jobs[1][0]({'session':True,'playing':False,'title':'Next'})
        assert not b.media_loading and not b.media['playing'] and b.media['title']=='Next'
    finally:
        b.binance.timer.stop();b.spotify.close();b.pool.waitForDone(5000);b.media_pool.waitForDone(5000)
