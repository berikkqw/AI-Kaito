import sys
from datetime import datetime,timezone,timedelta
from types import SimpleNamespace as NS
from unittest.mock import AsyncMock
import pytest
from doai.platform_win import media_control

def test_seek_ticks_clamping_paused_state_and_track_guard(monkeypatch):
    status=NS(playback_status=5,controls=NS(is_playback_position_enabled=True))
    timeline=NS(start_time=timedelta(seconds=5),position=timedelta(seconds=5),end_time=timedelta(seconds=105),last_updated_time=datetime.now(timezone.utc))
    seek=AsyncMock(return_value=True)
    props=NS(title='Song',artist='Artist',thumbnail=None)
    session=NS(source_app_user_model_id='Spotify',get_playback_info=lambda:status,get_timeline_properties=lambda:timeline,try_get_media_properties_async=AsyncMock(return_value=props),try_change_playback_position_async=seek)
    manager=NS(get_sessions=lambda:[session],get_current_session=lambda:session)
    monkeypatch.setitem(sys.modules,'winrt.windows.media.control',NS(GlobalSystemMediaTransportControlsSessionManager=NS(request_async=AsyncMock(return_value=manager))))
    result=media_control('seek','Spotify',position=12.5,expected_title='Song')
    seek.assert_awaited_with(175000000)
    assert not result['playing'] and result['seekable']
    media_control('seek','Spotify',position=200,expected_title='Song');seek.assert_awaited_with(1050000000)
    for value in (float('nan'),float('inf')):
        with pytest.raises(ValueError):media_control('seek','Spotify',position=value,expected_title='Song')
    with pytest.raises(ValueError,match='track_changed'):media_control('seek','Spotify',position=2,expected_title='Other')
    status.controls.is_playback_position_enabled=False
    with pytest.raises(OSError,match='seek_unavailable'):media_control('seek','Spotify',position=2,expected_title='Song')
