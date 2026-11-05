import sys,time
from types import SimpleNamespace as NS
from datetime import datetime,timezone,timedelta
from unittest.mock import AsyncMock
from doai import platform_win

def test_late_artwork_track_change_and_pause_are_fresh(monkeypatch):
    stream=NS(size=3,content_type='image/png',close=lambda:None)
    thumb=NS(open_read_async=AsyncMock(return_value=stream))
    class Reader:
        def __init__(self,stream):pass
        async def load_async(self,size):return size
        def read_bytes(self,buffer):buffer[:]=b'png'
        def close(self):pass
    monkeypatch.setitem(sys.modules,'winrt.windows.storage.streams',NS(DataReader=Reader))
    props=NS(title='A',artist='Artist',album_title='Album',track_number=1,thumbnail=None)
    status=NS(playback_status=4,playback_rate=1)
    timeline=NS(position=timedelta(seconds=4),start_time=timedelta(),end_time=timedelta(seconds=200),last_updated_time=datetime.now(timezone.utc))
    session=NS(source_app_user_model_id='Spotify',get_playback_info=lambda:status,get_timeline_properties=lambda:timeline,try_get_media_properties_async=AsyncMock(side_effect=lambda:props))
    manager=NS(get_sessions=lambda:[session],get_current_session=lambda:session)
    monkeypatch.setitem(sys.modules,'winrt.windows.media.control',NS(GlobalSystemMediaTransportControlsSessionManager=NS(request_async=AsyncMock(return_value=manager))))
    monkeypatch.setattr(platform_win,'_media_artwork_cache',(None,'',0))
    first=platform_win.media_control();assert first['artwork']==''
    props.thumbnail=thumb
    second=platform_win.media_control();assert second['artwork'].startswith('data:image/png;')
    props.title='B';props.thumbnail=None;timeline.position=timedelta();timeline.end_time=timedelta(seconds=90);status.playback_status=5
    third=platform_win.media_control()
    assert third['title']=='B' and third['artwork']=='' and third['position']==0 and third['duration']==90 and not third['playing']
