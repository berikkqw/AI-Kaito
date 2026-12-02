"""Official Yandex web player, loaded on demand with its own persistent profile."""
import json
import math
import time
from urllib.parse import urlparse
from PySide6.QtCore import QObject, QTimer, QUrl, Qt

URL = 'https://music.yandex.ru/'
LOGIN = 'https://passport.yandex.ru/auth?retpath=https%3A%2F%2Fmusic.yandex.ru%2F'
SOURCE = 'kaito:yandex'

# Qt's distributed Chromium lacks AAC. Negotiate a supported format before the
# official player signs its request; never rewrite signed URLs or account rights.
CODEC_HOOK = r'''(() => {
 if(window.__kaitoCodecFallback)return;
 const audio=document.createElement('audio');
 if(audio.canPlayType('audio/mp4;codecs="mp4a.40.5"')||!audio.canPlayType('audio/mpeg'))return;
 const codecs=new Set(['mp3','flac','aac','he-aac','flac-mp4','aac-mp4','he-aac-mp4']);
 const join=Array.prototype.join;
 Array.prototype.join=function(...args){
   if(Array.isArray(this)&&this.length>=4&&this.length<=8&&this.includes('mp3')&&this.includes('he-aac')&&this.every(x=>codecs.has(x)))return 'mp3';
   return join.apply(this,args);
 };
 window.__kaitoCodecFallback=true;
})();'''

# Read media metadata only. No account fields, cookies or credentials cross into Python.
HOOK = r'''(() => {
 if (window.__kaitoMusic) return;
 const state = window.__kaitoMusic = {handlers:{},position:null,key:''};
 const session = navigator.mediaSession;
 let queued=false,lastPublished='';
 const publish=()=>{if(queued)return;queued=true;queueMicrotask(()=>{queued=false;if(!state.snapshot)return;const value=state.snapshot();const key=JSON.stringify([value.title,value.artist,value.artwork,value.playing,value.duration]);if(key!==lastPublished){lastPublished=key;console.info('__KAITO_MEDIA__'+JSON.stringify(value));}});};
 if (session) {
   for(const key of ['metadata','playbackState']){
     const descriptor=Object.getOwnPropertyDescriptor(Object.getPrototypeOf(session),key);
     if(descriptor?.get&&descriptor?.set)try{Object.defineProperty(session,key,{configurable:true,get:()=>descriptor.get.call(session),set:value=>{descriptor.set.call(session,value);publish();}});}catch(e){}
   }
   const action = session.setActionHandler.bind(session);
   session.setActionHandler = (name,handler) => {state.handlers[name]=handler;return action(name,handler);};
   const position = session.setPositionState.bind(session);
   session.setPositionState = value => {state.position=value?{...value,at:performance.now(),key:(session.metadata?.title||'')+'|'+(session.metadata?.artist||'')}:null;const result=position(value);publish();return result;};
 }
 state.audio = () => {const rows=[...document.querySelectorAll('audio,video')];return rows.find(a=>!a.paused&&!a.ended)||rows.find(a=>a.duration>0)||null;};
 state.snapshot = () => {
   const m=session&&session.metadata, a=state.audio(), p=state.position;
   const title=m&&m.title||'', artist=m&&m.artist||'', key=title+'|'+artist;
   const changed=state.key!==key;state.key=key;
   const currentPosition=p&&p.key===key;
   if(changed&&!a&&!currentPosition)state.position=null;
   const playing=a?!a.paused&&!a.ended:!!session&&session.playbackState==='playing';
   const duration=a&&Number.isFinite(a.duration)?a.duration:currentPosition?p.duration:0;
   const pos=a?a.currentTime:currentPosition?p.position+(playing?(performance.now()-p.at)/1000*(p.playbackRate||1):0):0;
   return {title,artist,playing,position:pos||0,duration:duration||0,artwork:m&&m.artwork&&m.artwork.length?m.artwork[m.artwork.length-1].src:'',seekable:duration>0&&!!(a||state.handlers.seekto)};
 };
 state.command = (command,value) => {
   const a=state.audio(), current=state.snapshot();
   if(command==='toggle')command=current.playing?'pause':'play';
   const key={next:'nexttrack',previous:'previoustrack',seek:'seekto'}[command]||command;
   if(state.handlers[key]){state.handlers[key]({action:key,seekTime:value,fastSeek:false});return true;}
   if(!a)return false;
   if(command==='play'){a.play().catch(()=>{});return true;}
   if(command==='pause'){a.pause();return true;}
   if(command==='seek'&&Number.isFinite(a.duration)){a.currentTime=Math.max(0,Math.min(a.duration,value));return true;}
   return false;
 };
 for(const event of ['playing','pause','ended','durationchange','loadedmetadata','emptied'])document.addEventListener(event,publish,true);
})();'''


CATALOG = r"""(() => {
 const rows=[],seen=new Set();window.__kaitoTargets=new Map();
 for(const link of document.querySelectorAll('[data-test-id="TRACK_TITLE"]')){
   let box=link.closest('[data-test-id="SEARCH_TRACK_CARD"],[data-test-id="TRACK_PLAYLIST"]')||link;
   for(let i=0;i<12&&box&&!box.querySelector('[data-test-id="PLAY_BUTTON_WITH_COVER"]');i++)box=box.parentElement;
   if(!box)continue;
   const title=link.innerText.trim(),artist=[...box.querySelectorAll('[data-test-id="SEPARATED_ARTIST_TITLE"]')].map(x=>x.innerText).join(', ');
   const id=link.getAttribute('href')||'track:'+encodeURIComponent(title+'|'+artist+'|'+(box.querySelector('[data-test-id="TRACK_DURATION"]')||{}).innerText);
   if(!title||seen.has(id))continue;
   const cover=box.querySelector('img');
   rows.push({id,title,artist,cover:cover?cover.src:'',kind:'track'});seen.add(id);window.__kaitoTargets.set(id,box);
 }
 for(const link of document.querySelectorAll('a[href^="/playlists/"]')){
   const id=link.getAttribute('href'),title=(link.innerText||link.getAttribute('aria-label')||(link.getAttribute('href').startsWith('/playlists/lk.')?'Любимые треки':'')).trim();
   if(!id||!title||seen.has(id))continue;
   const img=link.querySelector('img')||link.parentElement.querySelector('img');
   rows.push({id,title,artist:'',cover:img?img.src:'',kind:'playlist'});seen.add(id);
 }
 const blocked=/Активируйте мультиподписку, чтобы получить доступ к вашей Коллекции/.test(document.body.innerText);
 return {notice:blocked?'subscription':'',rows:rows.slice(0,100),ready:!!document.querySelector('[data-test-id="NAVBAR"]'),logged:!!document.querySelector('[data-test-id="USER_PROFILE"]'),title:(document.querySelector('[data-test-id="ENTITY_TITLE"]')||{}).innerText||'',empty:(document.body.innerText||'').trim().length<20};
})()"""


def allowed_url(value):
    url = urlparse(str(value))
    host = (url.hostname or '').lower()
    domains = ('yandex.ru','yandex.kz','yandex.com','yandex.by','yandex.uz','ya.ru','yandex.com.tr')
    return url.scheme == 'https' and not url.username and not url.password and any(host == d or host.endswith('.'+d) for d in domains)


def media_snapshot(value):
    if not isinstance(value, dict):return None
    def number(key):
        try:n=float(value.get(key,0))
        except (TypeError,ValueError):return 0
        return max(0,n) if math.isfinite(n) else 0
    title=str(value.get('title') or '')[:500]
    duration=number('duration')
    artwork=str(value.get('artwork') or '')[:4096]
    if not artwork.startswith('https://'):artwork=''
    return dict(available=True,session=bool(title or value.get('playing')),source=SOURCE,
                title=title,artist=str(value.get('artist') or '')[:500],artwork=artwork,
                playing=value.get('playing') is True and duration>0,position=min(number('position'),duration) if duration else 0,
                duration=duration,seekable=bool(duration and value.get('seekable')),sampledAt=time.time()*1000)


def selected_media(external, online):
    # Windows can mirror the embedded player with an optimistic/stale status.
    source=str(external.get('source','')).lower()
    if online.get('session') and any(name in source for name in ('doai','qtwebengine','kaito')):return online
    # An actively playing external app always remains controllable.
    if external.get('playing'):return external
    if online.get('session'):return online
    return external


class YandexMusic(QObject):
    def __init__(self, bridge):
        super().__init__(bridge)
        self.frozen=False;self.last_catalog=0;self.recovery_attempted=False;self.panel_visible=False;self.b=bridge;self.window=None;self.view=None;self.profile=None
        self.started_at=time.monotonic();self.notice='';self.rows=[];self.catalog_pending=False;self.catalog_ready=False;self.catalog_title='';self.pending_play=False;self.cache_repaired=False;self.track={};self.loading=False;self.error='';self.pending=False;self.generation=0
        self.poll=QTimer(self);self.poll.setInterval(750);self.poll.timeout.connect(self.refresh)
        self.idle=QTimer(self);self.idle.setSingleShot(True);self.idle.setInterval(30000);self.idle.timeout.connect(self.release_if_idle)
        self.play_timeout=QTimer(self);self.play_timeout.setSingleShot(True);self.play_timeout.setInterval(12000);self.play_timeout.timeout.connect(self.play_failed)

    def play_failed(self):
        if self.view and not self.track.get('playing'):
            self.error='playback';self.b.changed.emit()

    def snapshot(self):return dict(opened=self.window is not None,loading=self.loading,error=self.error,rows=self.rows,notice=self.notice,ready=self.catalog_ready,title=self.catalog_title)

    def open(self,login=False):
        self.idle.stop()
        if self.window:
            if login:self.view.setUrl(QUrl(LOGIN))
            self.present();return
        try:
            from PySide6.QtWidgets import QWidget, QVBoxLayout
            from PySide6.QtWebEngineWidgets import QWebEngineView
            from PySide6.QtWebEngineCore import QWebEnginePage, QWebEngineProfile, QWebEngineScript, QWebEngineSettings
            from ..config import data_dir
            hub=self
            class Window(QWidget):
                def closeEvent(self,event):
                    event.ignore();self.hide();hub.idle.start()
            class Page(QWebEnginePage):
                def javaScriptConsoleMessage(self,level,message,line,source):
                    if message.startswith('__KAITO_MEDIA__') and len(message)<16384:
                        try:hub.receive_media(json.loads(message[len('__KAITO_MEDIA__'):]))
                        except (ValueError,TypeError):pass
                def acceptNavigationRequest(self,url,kind,main):
                    return not main or allowed_url(url.toString()) or url.toString()=='about:blank'
                def createWindow(self,kind):return self
            folder=data_dir()/'browser'/'yandex-music';folder.mkdir(parents=True,exist_ok=True)
            self.window=Window();self.window.setWindowTitle('Яндекс Музыка · Kaito')
            self.window.resize(900,640)
            screen=self.window.screen().availableGeometry()
            self.window.resize(min(900,screen.width()-32),min(640,screen.height()-32))
            layout=QVBoxLayout(self.window);layout.setContentsMargins(0,0,0,0)
            self.profile=QWebEngineProfile('kaito-yandex',self)
            self.profile.setPersistentStoragePath(str(folder/'storage'))
            self.profile.setCachePath(str(folder/'cache'));self.profile.setHttpCacheMaximumSize(8*1024*1024)
            self.profile.setPersistentCookiesPolicy(QWebEngineProfile.AllowPersistentCookies)
            self.profile.setHttpCacheType(QWebEngineProfile.MemoryHttpCache)
            self.profile.downloadRequested.connect(lambda download:download.cancel())
            self.view=QWebEngineView(self.window);self.view.setFixedSize(1024,640);self.view.setZoomFactor(1);layout.addWidget(self.view,1);layout.activate()
            page=Page(self.profile,self.view);self.view.setPage(page)
            page.settings().setAttribute(QWebEngineSettings.PlaybackRequiresUserGesture,False)
            page.settings().setAttribute(QWebEngineSettings.LocalContentCanAccessFileUrls,False)
            page.featurePermissionRequested.connect(lambda origin,feature:page.setFeaturePermission(origin,feature,QWebEnginePage.PermissionDeniedByUser))
            script=QWebEngineScript();script.setName('Kaito media controls');script.setSourceCode(CODEC_HOOK+'\n'+HOOK)
            script.setWorldId(QWebEngineScript.MainWorld);script.setInjectionPoint(QWebEngineScript.DocumentCreation);script.setRunsOnSubFrames(False);page.scripts().insert(script)
            self.view.loadStarted.connect(self.started);self.view.loadFinished.connect(self.loaded)
            self.view.urlChanged.connect(lambda _:self.clear_track())
            page.renderProcessTerminated.connect(lambda *_:self.renderer_failed())
            self.loading=True;self.view.setUrl(QUrl(LOGIN if login else URL));self.present();self.poll.start();self.b.changed.emit()
        except (ImportError,RuntimeError,OSError):
            self.close();self.error='unavailable';self.b.changed.emit()

    def set_panel_visible(self,visible):
        self.panel_visible=bool(visible)
        if visible:self.thaw();self.idle.stop()
        elif self.view and not self.track.get('playing'):self.idle.start()
        self.poll.setInterval(1000 if visible else 1500)

    def thaw(self):
        if self.view and self.frozen:
            from PySide6.QtWebEngineCore import QWebEnginePage
            self.view.page().setLifecycleState(QWebEnginePage.Active)
            self.view.page().setVisible(True);self.frozen=False;self.poll.start()

    def renderer_failed(self):
        self.failed()
        if self.view and not self.recovery_attempted:
            self.recovery_attempted=True
            QTimer.singleShot(1000,lambda:self.view.reload() if self.view else None)

    def present(self):
        if self.window:
            self.window.setAttribute(Qt.WA_DontShowOnScreen,True)
            self.window.show()
            self.view.page().setVisible(True)

    def clear_track(self):self.track={};self.b.mediaChanged.emit()
    def receive_media(self,value):
        state=media_snapshot(value)
        if state is not None:
            self.track=state;self.b.mediaChanged.emit()
            if state.get('playing'):
                self.idle.stop()
                self.play_timeout.stop()
                if self.error=='playback':self.error='';self.b.changed.emit()
            elif not self.panel_visible and self.view and not self.idle.isActive():self.idle.start()
    def started(self):
        self.play_timeout.stop()
        self.started_at=time.monotonic();self.generation+=1;self.pending=False;self.catalog_pending=False;self.catalog_ready=False;self.loading=True;self.error='';self.notice='';self.rows=[];self.clear_track();self.b.changed.emit()
    def loaded(self,ok):self.loading=False;self.error='' if ok else 'load';self.b.changed.emit();self.refresh()
    def failed(self):self.loading=False;self.error='load';self.clear_track();self.b.changed.emit()

    def refresh(self):
        if not self.view or self.pending or self.loading:return
        if self.panel_visible and time.monotonic()-self.last_catalog>2:
            self.last_catalog=time.monotonic();self.refresh_catalog()
        generation=self.generation;self.pending=True
        def done(value):
            if generation!=self.generation:return
            self.pending=False
            if isinstance(value,str):
                try:value=json.loads(value)
                except ValueError:value=None
            self.receive_media(value)
            if self.window and not self.panel_visible and getattr(self.b,'tab','music')!='music' and not self.track.get('playing') and not self.idle.isActive():self.idle.start()
        self.view.page().runJavaScript('JSON.stringify(window.__kaitoMusic ? window.__kaitoMusic.snapshot() : null)',done)

    def refresh_catalog(self):
        if not self.view or self.catalog_pending:return
        self.catalog_pending=True;generation=self.generation
        def done(raw):
            if generation!=self.generation:return
            self.catalog_pending=False
            try:data=json.loads(raw)
            except (ValueError,TypeError):return
            if data.get('empty') and not self.cache_repaired:
                self.cache_repaired=True;self.profile.clearHttpCache();QTimer.singleShot(700,self.view.reload);return
            rows=[r for r in data.get('rows',[]) if isinstance(r,dict) and str(r.get('id','')).startswith(('/album/','/playlists/','/track/','track:'))]
            notice=str(data.get('notice',''));changed=rows!=self.rows or notice!=self.notice;self.rows=rows;self.notice=notice
            ready=bool(data.get('ready'));title=str(data.get('title',''))[:200]
            if ready!=self.catalog_ready or title!=self.catalog_title:changed=True
            self.catalog_ready=ready;self.catalog_title=title
            if not ready and time.monotonic()-self.started_at>30 and not self.error:self.error='load';changed=True
            elif ready and self.error=='load':self.error='';changed=True
            if self.pending_play and ready:
                self.pending_play=False
                self.view.page().runJavaScript("document.querySelector('[data-test-id=PLAY_BUTTON]')?.click()")
            if changed:self.b.changed.emit()
        self.view.page().runJavaScript('JSON.stringify('+CATALOG+')',done)

    def browse(self,action,data=None):
        data=data or {}
        if not self.view:self.open()
        if not self.view:return
        self.thaw();self.idle.stop()
        if action=='open':return
        if action=='back':self.rows=[];self.view.back();return
        if action=='refresh':self.rows=[];self.view.reload();return
        if action=='search':
            from urllib.parse import quote
            self.rows=[];self.view.setUrl(QUrl(URL+'search?text='+quote(str(data.get('query',''))[:300])));return
        if action=='home':self.rows=[];self.view.setUrl(QUrl(URL));return
        if action=='collection':
            self.rows=[];self.view.page().runJavaScript("document.querySelector('[data-test-id=NAVBAR_NAVIGATION_ITEM_COLLECTION]')?.click()");return
        if action=='more':
            self.view.page().runJavaScript("(()=>{const e=document.querySelector('[data-test-id=virtuoso-scroller]');if(e)e.scrollTop+=e.clientHeight*.8;})()");return
        row=next((r for r in self.rows if r['id']==data.get('id')),None)
        if not row:return
        if row['kind']=='playlist':
            identifier=json.dumps(row['id']);self.rows=[]
            def navigated(ok):
                if not ok and self.view:self.view.setUrl(self.view.url().resolved(QUrl(row['id'])))
            self.view.page().runJavaScript("(()=>{const a=[...document.querySelectorAll('a[href]')].find(a=>a.getAttribute('href')==="+identifier+");if(!a)return false;a.click();return true;})()",navigated)
            return
        identifier=json.dumps(row['id'])
        code="""(() => {const box=window.__kaitoTargets?.get(%s);const button=box&&box.isConnected&&box.querySelector('[data-test-id=PLAY_BUTTON_WITH_COVER]');if(button){const target=button.matches('button')?button:button.querySelector('button');if(target&&!target.disabled){target.click();return true;}}return false;})()""" % identifier
        def played(ok):
            if ok:
                self.error='';self.play_timeout.start();self.b.changed.emit()
            if not ok and self.view and row['id'].startswith('/album/'):
                self.pending_play=True;self.rows=[];self.view.setUrl(QUrl('https://music.yandex.ru'+row['id']))
        self.view.page().runJavaScript(code,played)

    def control(self,action,value=0,title=None):
        if action=='pause':self.play_timeout.stop()
        self.thaw()
        if not self.view or action not in ('toggle','play','pause','next','previous','seek'):return False
        if action in ('play','toggle') and not self.track.get('session'):
            row=next((r for r in self.rows if r.get('kind')=='track'),None)
            if row:self.browse('select',{'id':row['id']});return True
        if action=='seek' and title!=self.track.get('title'):return False
        try:value=float(value)
        except (ValueError,TypeError):return False
        if not math.isfinite(value):return False
        command='window.__kaitoMusic && window.__kaitoMusic.command('+json.dumps(action)+','+str(max(0,value))+')'
        self.view.page().runJavaScript(command,lambda _:self.refresh());return True

    def release_if_idle(self):
        if not self.window or self.panel_visible or self.track.get('playing'):return
        if not self.rows and not self.track.get('session'):self.close();return
        if self.view:
            from PySide6.QtWebEngineCore import QWebEnginePage
            self.view.page().setVisible(False)
            self.view.page().setLifecycleState(QWebEnginePage.Frozen)
            self.frozen=True;self.poll.stop()

    def close(self):
        self.play_timeout.stop()
        self.frozen=False;self.generation+=1;self.poll.stop();self.idle.stop();self.pending=False;self.loading=False;self.track={}
        window,profile=self.window,self.profile
        self.window=None;self.view=None;self.profile=None
        from shiboken6 import delete
        if window:delete(window)
        if profile:delete(profile)
        self.b.mediaChanged.emit();self.b.changed.emit()


def smoke_test():
    """Verify the frozen WebEngine view without opening accounts or the network."""
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import QApplication
    from PySide6.QtWebEngineWidgets import QWebEngineView
    from PySide6.QtWebEngineCore import QWebEngineScript
    from ..config import data_dir
    from shiboken6 import delete
    QApplication.setAttribute(Qt.AA_ShareOpenGLContexts)
    app=QApplication([]);app.setQuitOnLastWindowClosed(False)
    view=QWebEngineView();finished=[False]
    script=QWebEngineScript();script.setSourceCode(HOOK);script.setWorldId(QWebEngineScript.MainWorld);script.setInjectionPoint(QWebEngineScript.DocumentCreation);view.page().scripts().insert(script)
    def finish(result):
        if finished[0]:return
        finished[0]=True
        (data_dir()/'yandex-smoke.json').write_text(json.dumps(result),encoding='utf-8')
        delete(view);app.exit(0 if result.get('ready') else 1)
    def loaded(ok):
        if not ok:finish({'ready':False});return
        view.page().runJavaScript("JSON.stringify({ready:!!window.__kaitoMusic,mp3:document.createElement('audio').canPlayType('audio/mpeg')})",lambda value:finish(json.loads(value) if value else {'ready':False}))
    view.loadFinished.connect(loaded)
    view.setHtml('<html><body>Local music player check</body></html>',QUrl('https://test.invalid'))
    QTimer.singleShot(15000,lambda:finish({'ready':False,'error':'timeout'}))
    return app.exec()

