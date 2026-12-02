import hashlib
import hmac
from urllib.parse import urlencode
import pytest
from doai.services.binance_readonly import portfolio, get, BinanceHub


def test_balances_signature_prices_and_unknown_assets():
    calls=[]
    def fetch(path,params=None,key=''):
        calls.append(path)
        if path.endswith('/time'):return {'serverTime':123456789}
        if path.endswith('/account'):
            assert key=='test-key'
            values=dict(params);signature=values.pop('signature')
            assert signature==hmac.new(b'test-secret',urlencode(values).encode(),hashlib.sha256).hexdigest()
            return {'balances':[{'asset':'BTC','free':'0.1','locked':'0.2'},{'asset':'USDT','free':'20','locked':'0'},{'asset':'UNKNOWN','free':'3','locked':'0'},{'asset':'ETH','free':'0','locked':'0'}]}
        return [{'symbol':'BTCUSDT','price':'100000'}]
    result=portfolio('test-key','test-secret',fetch)
    assert result['total']=='30020.00' and result['unpriced']==1
    assert result['rows'][0]['amount']=='0.3'
    assert result['rows'][-1]['price']==''
    assert calls==['/api/v3/time','/api/v3/account','/api/v3/ticker/price']


def test_trade_and_withdraw_endpoints_are_rejected_before_network():
    for path in ('/api/v3/order','/sapi/v1/capital/withdraw/apply','https://evil.test'):
        with pytest.raises(ValueError,match='unsupported_endpoint'):get(path)


def test_public_market_quotes_and_logos_without_credentials():
    from doai.services.binance_readonly import market_prices
    import json
    def fetch(path,params):
        assert path=='/api/v3/ticker/24hr'
        assert json.loads(params['symbols'])==['BTCUSDT','ETHUSDT']
        return [{'symbol':'BTCUSDT','lastPrice':'99.25','priceChangePercent':'-2.5'},
                {'symbol':'ETHUSDT','lastPrice':'NaN','priceChangePercent':'1'}]
    rows=market_prices(['BTC','ETH','BTC'],fetch)
    assert rows==[dict(asset='BTC',price='99.25',change='-2.50',logo='btc')]
    with pytest.raises(ValueError):market_prices(['../secret'],fetch)


def test_snapshot_never_contains_credentials(qt_app):
    from PySide6.QtCore import QObject,Signal
    class Bridge(QObject):
        changed=Signal()
        def run_job(self,*args):pass
    b=Bridge();hub=BinanceHub(b)
    hub.action('binance_connect',{'key':'k'*64,'secret':'s'*64})
    assert 'k'*64 not in str(hub.snapshot()) and 's'*64 not in str(hub.snapshot())
    assert hub.snapshot()['busy']
    hub.timer.stop()
