"""Read-only Binance Spot balances. Credentials never enter UI snapshots or AI context."""
import hashlib
import hmac
import json
import re
import time
from decimal import Decimal, InvalidOperation
from urllib.parse import urlencode
from urllib.request import Request, build_opener, HTTPRedirectHandler
from urllib.error import HTTPError
from PySide6.QtCore import QObject, QTimer

SERVICE = 'DoAI.Binance.ReadOnly'
PATHS = {'/api/v3/time', '/api/v3/account', '/api/v3/ticker/price', '/api/v3/ticker/24hr'}
FUTURES_PATHS = {'/fapi/v1/time', '/fapi/v3/account', '/fapi/v3/positionRisk'}


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


MARKET_ASSETS=('BTC','ETH','BNB','SOL','XRP','DOGE')
LOGO_ASSETS=set(MARKET_ASSETS)|{'USDT','ADA','TRX','LTC'}

def market_prices(assets=MARKET_ASSETS,fetch=None):
    fetch=fetch or get
    assets=list(dict.fromkeys(str(a).upper() for a in assets))[:30]
    if not assets or any(not re.fullmatch(r'[A-Z0-9]{2,16}',a) for a in assets):raise ValueError('invalid_asset')
    symbols=[a+'USDT' for a in assets if a!='USDT']
    response=fetch('/api/v3/ticker/24hr',{'symbols':json.dumps(symbols,separators=(',',':'))}) if symbols else []
    values={r['symbol']:r for r in response};rows=[]
    for asset in assets:
        raw=values.get(asset+'USDT')
        if asset=='USDT':raw={'lastPrice':'1','priceChangePercent':'0'}
        if not raw:continue
        try:
            price=Decimal(raw['lastPrice']);change=Decimal(raw['priceChangePercent'])
            if not price.is_finite() or price<=0 or not change.is_finite():continue
        except (InvalidOperation,KeyError,TypeError):continue
        rows.append(dict(asset=asset,price=format(price,'f'),change=format(change,'.2f'),logo=asset.lower() if asset in LOGO_ASSETS else ''))
    return rows


def get(path, params=None, key=''):
    if path not in PATHS | FUTURES_PATHS:
        raise ValueError('unsupported_endpoint')
    url=('https://fapi.binance.com' if path in FUTURES_PATHS else 'https://api.binance.com')+path
    if params:url+='?'+urlencode(params)
    request=Request(url, headers={'X-MBX-APIKEY':key} if key else {}, method='GET')
    try:
        with build_opener(NoRedirect()).open(request, timeout=15) as response:
            raw=response.read(4*1024*1024+1)
            if len(raw)>4*1024*1024:raise ValueError('response_too_large')
            return json.loads(raw)
    except HTTPError as error:
        # Never propagate a signed URL, credentials or service response into logs/UI.
        raise ValueError('rate_limited' if error.code in (418,429) else 'access_denied' if error.code in (401,403,451) else 'request_failed') from None
    except Exception:
        raise ValueError('connection_error') from None


def portfolio(key, secret, fetch=get):
    timestamp=int(fetch('/api/v3/time')['serverTime'])
    params={'timestamp':timestamp,'recvWindow':5000,'omitZeroBalances':'true'}
    params['signature']=hmac.new(secret.encode(),urlencode(params).encode(),hashlib.sha256).hexdigest()
    account=fetch('/api/v3/account',params,key)
    prices={row['symbol']:Decimal(row['price']) for row in fetch('/api/v3/ticker/price')}
    rows=[];total=Decimal(0);unpriced=0
    for row in account.get('balances',[]):
        try:
            free=Decimal(row['free']);locked=Decimal(row['locked']);amount=free+locked
            if not amount.is_finite() or amount<=0:continue
            asset=str(row['asset']);price=Decimal(1) if asset=='USDT' else prices.get(asset+'USDT')
            if price is not None and (not price.is_finite() or price<=0):price=None
            value=amount*price if price is not None else None
            if value is None:unpriced+=1
            else:total+=value
            rows.append(dict(asset=asset,amount=format(amount,'f'),free=format(free,'f'),locked=format(locked,'f'),price=format(price,'f') if price is not None else '',value=format(value,'.2f') if value is not None else ''))
        except (InvalidOperation,KeyError,TypeError):continue
    rows.sort(key=lambda r:Decimal(r['value'] or '0'),reverse=True)
    return dict(rows=rows,total=format(total,'.2f'),unpriced=unpriced,updated=int(time.time()),connected=True)


def futures_portfolio(key, secret, fetch=get):
    def signed(path):
        params={'timestamp':int(fetch('/fapi/v1/time')['serverTime']),'recvWindow':5000}
        params['signature']=hmac.new(secret.encode(),urlencode(params).encode(),hashlib.sha256).hexdigest()
        return fetch(path,params,key)
    account=signed('/fapi/v3/account')
    positions=signed('/fapi/v3/positionRisk')
    rows=[]
    for row in positions:
        amount=Decimal(row.get('positionAmt','0'))
        if not amount.is_finite() or amount==0:continue
        rows.append(dict(asset=row['symbol'],amount=str(amount),side=row.get('positionSide','BOTH'),
                         entry=row.get('entryPrice',''),mark=row.get('markPrice',''),
                         liquidation=row.get('liquidationPrice',''),pnl=row.get('unRealizedProfit','0')))
    return dict(rows=rows,total=account.get('totalWalletBalance','0'),available=account.get('availableBalance','0'),
                pnl=account.get('totalUnrealizedProfit','0'),unit='USD' if account.get('multiAssetsMargin') else 'USDT',
                unpriced=0,updated=int(time.time()),connected=True)


class BinanceHub(QObject):
    def __init__(self,bridge):
        super().__init__(bridge);self.b=bridge;self.generation=0;self.next_update=0
        configured=getattr(getattr(bridge,'config',None),'binance_assets',MARKET_ASSETS)
        if not isinstance(configured,(list,tuple)):configured=MARKET_ASSETS
        self.assets=list(dict.fromkeys(a for a in configured if isinstance(a,str) and re.fullmatch(r'[A-Z0-9]{2,16}',a)))[:30] or list(MARKET_ASSETS)
        self.market_next=0
        self.data=dict(mode='spot',connected=False,busy=False,error='',rows=[],total='',updated=0,unpriced=0,pnl='',available='',unit='USDT',marketRows=[],marketBusy=False,marketError='',marketUpdated=0)
        self.timer=QTimer(self);self.timer.setInterval(60000);self.timer.timeout.connect(self.poll);self.timer.start()

    def snapshot(self):return dict(self.data)

    def poll(self):
        if getattr(self.b,'_closing',False):return
        if self.data['connected'] and time.monotonic()>=self.next_update:self.refresh()
        if (getattr(self.b,'tab','')=='binance' or getattr(self.b,'page','')=='binance') and getattr(self.b,'level',0)>1 and time.monotonic()>=self.market_next:self.refresh_market()

    def refresh_market(self,asset=''):
        if self.data['marketBusy']:return
        requested=str(asset).strip().upper()
        if requested and (not re.fullmatch(r'[A-Z0-9]{2,16}',requested) or len(self.assets)>=30):
            self.data['marketError']='invalid_asset';self.b.changed.emit();return
        assets=list(self.assets)
        if requested and requested not in assets:assets.append(requested)
        self.data.update(marketBusy=True,marketError='');self.b.changed.emit()
        def work():
            try:return {'rows':market_prices(assets)}
            except Exception:return {'error':'prices_unavailable'}
        def done(result):
            self.data['marketBusy']=False;self.market_next=time.monotonic()+60
            if result.get('error'):self.data['marketError']=result['error']
            else:
                self.assets=assets;self.data.update(marketRows=result['rows'],marketUpdated=int(time.time()),marketError='')
                if requested and hasattr(self.b,'config'):
                    from ..config import save_config
                    self.b.config.binance_assets=list(assets);save_config(self.b.config)
            self.b.changed.emit()
        self.b.run_job(work,done,'service_error',lambda _:done({'error':'prices_unavailable'}))

    def refresh(self,credentials=None):
        if self.data['busy']:return
        generation=self.generation;mode=self.data['mode'];self.data.update(busy=True,error='');self.b.changed.emit()
        def work():
            try:
                import keyring
                keys=credentials or json.loads(keyring.get_password(SERVICE,'account') or '{}')
                if not keys.get('key') or not keys.get('secret'):return {'error':'credentials_required'}
                result=(futures_portfolio if mode=='futures' else portfolio)(keys['key'],keys['secret'])
                if credentials:result['_save']=keys
                return result
            except Exception as error:
                allowed={'rate_limited','access_denied','request_failed','connection_error'}
                return {'error':str(error) if str(error) in allowed else 'connection_error'}
        def done(result):
            if generation!=self.generation:return
            keys=result.pop('_save',None)
            if keys:
                try:
                    import keyring
                    keyring.set_password(SERVICE,'account',json.dumps(keys))
                except Exception:
                    result={'error':'credential_storage_failed'}
            self.data.update(busy=False,**result)
            self.next_update=time.monotonic()+(300 if result.get('error')=='rate_limited' else 60)
            self.b.changed.emit()
        self.b.run_job(work,done,'service_error',lambda _:done({'error':'connection_error'}))

    def action(self,name,data):
        if name=='binance_market':self.refresh_market(data.get('asset',''))
        elif name=='binance_mode':
            mode=data.get('mode')
            if mode not in ('spot','futures') or self.data['busy']:return
            self.generation+=1
            self.data.update(mode=mode,connected=False,rows=[],total='',updated=0,error='',pnl='',available='',unit='USDT')
            self.refresh()
        elif name=='binance_connect':
            key=str(data.get('key','')).strip();secret=str(data.get('secret','')).strip()
            if not (re.fullmatch(r'[A-Za-z0-9]{16,256}',key) and re.fullmatch(r'[A-Za-z0-9]{16,256}',secret)):
                self.data['error']='credentials_required';self.b.changed.emit();return
            self.refresh(dict(key=key,secret=secret))
        elif name=='binance_refresh':self.refresh()
        elif name=='binance_disconnect':
            self.generation+=1
            try:
                import keyring
                keyring.delete_password(SERVICE,'account')
            except Exception:pass
            self.data.update(connected=False,busy=False,rows=[],total='',updated=0,error='',unpriced=0,pnl='',available='',unit='USDT');self.b.changed.emit()

