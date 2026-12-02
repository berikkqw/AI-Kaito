"""Native panel state with an optional in-process Spotify Web Playback device."""
import json,os,re
from urllib.parse import urlencode
from PySide6.QtCore import QObject,Signal,QTimer,QUrl
from .spotify import SpotifyClient,SpotifyError,track

PLAYER='''<!doctype html><meta charset="utf-8"><script>
let pending=[];let player;
function doaiToken(value){pending.splice(0).forEach(cb=>cb(value));}
window.onSpotifyWebPlaybackSDKReady=()=>{
player=new Spotify.Player({name:'Do AI',getOAuthToken:cb=>{pending.push(cb);console.info('DOAI_TOKEN');},volume:0.5});
player.addListener('ready',v=>console.info('DOAI_EVENT:'+JSON.stringify({device:v.device_id})));
player.addListener('not_ready',()=>console.info('DOAI_EVENT:'+JSON.stringify({device:''})));
['initialization_error','authentication_error','account_error','playback_error'].forEach(k=>player.addListener(k,()=>console.info('DOAI_EVENT:'+JSON.stringify({error:k}))));
player.addListener('player_state_changed',s=>{if(s)console.info('DOAI_EVENT:'+JSON.stringify({playing:!s.paused,position:s.position/1000,duration:s.duration/1000,item:s.track_window.current_track}));});
player.connect();};
</script><script src="https://sdk.scdn.co/spotify-player.js"></script>'''

class SpotifyHub(QObject):
    authenticated=Signal(str)
    def __init__(self,bridge):
        super().__init__(bridge);self.b=bridge;self.page=None;self.profile=None;self.token_busy=False;self.next_poll=0
        self.client=SpotifyClient(os.environ.get('DOAI_SPOTIFY_CLIENT_ID',''))
        self.data=dict(configured=self.client.configured(),connected=False,busy=False,error='',qr='',authUrl='',device='',playing=False,position=0,duration=0,title='',artist='',cover='',tracks=[],devices=[])
        self.authenticated.connect(self.login_done)
        self.timer=QTimer(self);self.timer.setInterval(1000);self.timer.timeout.connect(self.tick);self.timer.start()
    def snapshot(self):return dict(self.data)
    def emit(self):self.b.changed.emit()
    def fail(self,error):
        import time
        self.data.update(busy=False,error=str(error))
        if str(error)=='login_required':self.data.update(connected=False,playing=False,device='')
        if str(error)=='rate_limited':self.next_poll=time.monotonic()+60
        self.emit()
    def job(self,work,done):
        if self.data['busy']:return False
        self.data.update(busy=True,error='');self.emit()
        def safe():
            try:return {'value':work()}
            except SpotifyError as e:return {'error':str(e)}
        def ready(value):
            self.data['busy']=False
            if 'error' in value:self.fail(value['error'])
            else:done(value['value']);self.emit()
        self.b.run_job(safe,ready,'service_error',self.fail);return True
    def action(self,name,data):
        if name=='spotify_connect':
            def start():
                url=self.client.begin(self.authenticated.emit)
                from .phone_pairing import qr_data
                return url,qr_data(url)
            def ready(result):self.data.update(authUrl=result[0],qr=result[1])
            self.job(start,ready)
        elif name=='spotify_login_browser':
            if self.data['authUrl']:
                import webbrowser
                webbrowser.open(self.data['authUrl'])
        elif name=='spotify_callback':self.job(lambda:self.client.finish(str(data.get('url',''))),lambda _:self.login_done(''))
        elif name=='spotify_restore':self.job(lambda:self.client.api('/me'),lambda _:self.login_done(''))
        elif name=='spotify_logout':
            if self.page:self.page.runJavaScript('if(player)player.disconnect()');self.page.deleteLater();self.page=None
            self.data.update(connected=False,device='',playing=False,title='',artist='',cover='',qr='',authUrl='',tracks=[])
            self.job(self.client.logout,lambda _:None)
        elif name=='spotify_search':self.job(lambda:self.client.search(str(data.get('query',''))),lambda rows:self.data.update(tracks=rows))
        elif name=='spotify_play':self.job(lambda:self.client.play(str(data.get('uri','')),self.data['device']),lambda _:None)
        elif name=='spotify_control':
            action=data.get('action');device=self.data['device']
            if not device:self.fail('device_not_ready');return
            suffix='?'+urlencode({'device_id':device})
            if action in ('next','previous'):self.job(lambda:self.client.api('/me/player/'+action+suffix,{},'POST'),lambda _:None)
            elif action=='seek':self.job(lambda:self.client.api('/me/player/seek'+suffix+'&position_ms='+str(max(0,int(float(data.get('value',0))*1000))),{},'PUT'),lambda _:None)
            elif action=='volume':self.job(lambda:self.client.api('/me/player/volume'+suffix+'&volume_percent='+str(max(0,min(100,int(data.get('value',50))))),{},'PUT'),lambda _:None)
            elif action in ('play','pause','toggle','stop'):
                pause=action in ('pause','stop') or action=='toggle' and self.data['playing']
                self.job(lambda:self.client.api('/me/player/pause'+suffix,{},'PUT') if pause else self.client.play(device=device),lambda _:None)
        elif name=='spotify_devices':self.job(lambda:self.client.api('/me/player/devices'),lambda v:self.data.update(devices=v.get('devices',[])))
        elif name=='spotify_device':
            identifier=str(data.get('id',''))
            if identifier in {r['id'] for r in self.data['devices']}:self.data['device']=identifier;self.emit()
    def login_done(self,error):
        if error:self.fail(error);return
        self.data.update(connected=True,qr='',authUrl='',error='');self.client.close();self.start_player();self.emit()
    def start_player(self):
        if self.page:return
        try:
            from PySide6.QtWebEngineCore import QWebEnginePage,QWebEngineProfile,QWebEngineSettings
            hub=self
            class Page(QWebEnginePage):
                def javaScriptConsoleMessage(self,level,message,line,source):
                    if message=='DOAI_TOKEN':hub.provide_token()
                    elif message.startswith('DOAI_EVENT:'):
                        try:hub.player_event(json.loads(message[11:]))
                        except (ValueError,TypeError):pass
                def acceptNavigationRequest(self,url,kind,main):return url.scheme() in ('data','about') or url.toString().startswith('http://127.0.0.1/')
            self.profile=QWebEngineProfile(self);self.page=Page(self.profile,self)
            self.page.settings().setAttribute(QWebEngineSettings.PlaybackRequiresUserGesture,False)
            self.page.setHtml(PLAYER,QUrl('http://127.0.0.1/'))
        except (ImportError,RuntimeError):self.fail('embedded_player_unavailable')
    def provide_token(self):
        if self.token_busy:return
        self.token_busy=True
        def done(result):
            self.token_busy=False
            if self.page:self.page.runJavaScript('doaiToken('+json.dumps(result)+')')
        def failed(_):self.token_busy=False;self.fail('login_required')
        self.b.run_job(self.client.token,done,'service_error',failed)
    def player_event(self,value):
        if 'device' in value and re.fullmatch(r'[A-Za-z0-9_-]{0,128}',str(value['device'])):self.data['device']=value['device']
        if 'error' in value:self.data['error']=str(value['error'])[:100]
        if 'item' in value:
            self.data.update(track(value['item']));self.data.update(playing=bool(value.get('playing')),position=max(0,float(value.get('position',0))))
        self.emit()
    def playback_state(self,value):
        if not value or not value.get('item'):
            self.data['playing']=False;return
        self.data.update(track(value['item']));self.data.update(playing=bool(value.get('is_playing')),position=max(0,float(value.get('progress_ms',0))/1000))

    def tick(self):
        import time
        if self.data['authUrl'] and time.monotonic()>self.client.deadline:
            self.client.close();self.client.state='';self.data.update(qr='',authUrl='');self.fail('login_expired')
        if self.b.integration and self.data['connected'] and not self.data['busy'] and time.monotonic()>self.next_poll:
            self.next_poll=time.monotonic()+8
            self.job(lambda:self.client.api('/me/player'),self.playback_state)
        if self.data['playing']:self.data['position']=min(self.data['duration'],self.data['position']+1);self.emit()
    def close(self):
        self.timer.stop();self.client.close()
        if self.page:self.page.runJavaScript('if(player)player.disconnect()');self.page.deleteLater();self.page=None
