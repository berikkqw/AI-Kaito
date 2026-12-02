from doai.services.binance_readonly import futures_portfolio, get
import pytest

def test_futures_preserves_short_side_and_negative_pnl():
    def fetch(path,params=None,key=''):
        if path.endswith('/time'):return {'serverTime':1234}
        assert 'signature' in params and key=='key'
        if path.endswith('/account'):return dict(totalWalletBalance='25.5',totalUnrealizedProfit='-2',availableBalance='10',multiAssetsMargin=True)
        return [dict(symbol='BTCUSDT',positionAmt='-0.01',positionSide='SHORT',entryPrice='100',markPrice='110',liquidationPrice='200',unRealizedProfit='-2'),dict(positionAmt='0')]
    value=futures_portfolio('key','secret',fetch)
    assert len(value['rows'])==1
    assert value['rows'][0]['amount']=='-0.01' and value['rows'][0]['liquidation']=='200'
    assert value['pnl']=='-2' and value['unit']=='USD'

@pytest.mark.parametrize('path',['/fapi/v1/order','/fapi/v1/leverage','/fapi/v1/marginType'])
def test_futures_cannot_trade(path):
    with pytest.raises(ValueError,match='unsupported_endpoint'):get(path)

def test_windows_media_uses_timestamp_and_playing_session(monkeypatch):
    import sys
    from types import SimpleNamespace as NS
    from datetime import datetime, timezone, timedelta
    from unittest.mock import AsyncMock
    from doai.platform_win import media_control
    def session(source,status):
        return NS(source_app_user_model_id=source,
                  get_playback_info=lambda:NS(playback_status=status,playback_rate=1),
                  try_get_media_properties_async=AsyncMock(return_value=NS(title='Song',artist='Artist',thumbnail=None)),
                  get_timeline_properties=lambda:NS(position=timedelta(seconds=10),start_time=timedelta(),end_time=timedelta(seconds=90),last_updated_time=datetime.now(timezone.utc)-timedelta(seconds=2)))
    paused=session('Other',5);playing=session('Spotify',4)
    manager=NS(get_sessions=lambda:[paused,playing],get_current_session=lambda:paused)
    monkeypatch.setitem(sys.modules,'winrt.windows.media.control',NS(GlobalSystemMediaTransportControlsSessionManager=NS(request_async=AsyncMock(return_value=manager))))
    result=media_control()
    assert result['source']=='Spotify' and result['playing']
    assert 11.9<=result['position']<=12.2 and result['duration']==90
    result=media_control(source='Other')
    assert result['position']==10 and not result['playing']
