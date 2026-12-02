"""On-demand official social sites. Credentials remain in the browser profile."""
import json
import re
from urllib.parse import urlparse
from PySide6.QtCore import QObject, QTimer, QUrl, Qt
from .social_dom import INSTAGRAM_TRAY,INSTAGRAM_CHROME,TELEGRAM_CHATS,TELEGRAM_MESSAGES
import base64,time

SITES={'instagram':'https://www.instagram.com/','telegram':'https://web.telegram.org/k/','whatsapp':'https://web.whatsapp.com/'}

def allowed(service,url):
    p=urlparse(str(url));host=(p.hostname or '').lower()
    domains={'instagram':('instagram.com','facebook.com'),'telegram':('telegram.org',),'whatsapp':('whatsapp.com',)}.get(service,())
    return p.scheme=='https' and not p.username and not p.password and any(host==d or host.endswith('.'+d) for d in domains)

def story_url(url):
    p=urlparse(str(url))
    return allowed('instagram',url) and p.path.startswith('/stories/') and p.path!='/stories/'

def instagram_target(url):
    return allowed('instagram',url) and (story_url(url) or urlparse(url).path in ('/','/direct/inbox/','/accounts/activity/'))

class SocialSession(QObject):
    def __init__(self,bridge,profile=None):
        super().__init__(bridge if isinstance(bridge,QObject) else None);self.b=bridge;self.window=None;self.view=None;self.profile=None
        self.service='';self.stories=[];self.error='';self.loading=False;self.restore=False;self.generation=0
        self.timer=QTimer(self);self.timer.setInterval(500);self.timer.timeout.connect(self.sync)
        self.samples=0;self.reading=False
        self.chats=[];self.chat_ready=False;self.pinned=False;self.positioned=False;self.pending_story=''
        self.selected_chat='';self.messages=[];self.sending=False;self.pending_send=None;self.sent=0;self.qr_label=None
        self.notifications=[];self.instagram_mode='stories'
        self.shared_profile=profile;self.owns_profile=profile is None;self.story_router=None;self.route_pending=False

    def snapshot(self):return dict(service=self.service,stories=self.stories,chats=self.chats,chatReady=self.chat_ready,error=self.error,loading=self.loading,visible=bool(self.window and self.window.isVisible()))

    def hovering(self):return bool(self.window and self.window.isVisible() and self.window.underMouse())

    def open(self,service,url='',show=True):
        if service not in SITES:return
        if url and not (service=='instagram' and instagram_target(url)):return
        if self.window and self.service!=service:self.close()
        if not self.window:
            from PySide6.QtWidgets import QWidget,QVBoxLayout,QHBoxLayout,QPushButton,QLabel
            from PySide6.QtWebEngineWidgets import QWebEngineView
            from PySide6.QtWebEngineCore import QWebEnginePage,QWebEngineProfile,QWebEngineSettings
            from PySide6.QtGui import QPainter,QColor,QPen,QIcon,QPixmap
            from PySide6.QtCore import QRectF
            from ..config import data_dir
            hub=self
            class Window(QWidget):
                def closeEvent(self,event):event.ignore();hub.hide()
                def paintEvent(self,event):
                    # Alpha coverage, rather than an integer QRegion mask, keeps
                    # curved edges smooth at fractional Windows display scales.
                    painter=QPainter(self)
                    painter.setRenderHint(QPainter.Antialiasing)
                    painter.setPen(QPen(QColor('#454957'),1.0))
                    painter.setBrush(QColor('#1a202b'))
                    painter.drawRoundedRect(QRectF(self.rect()).adjusted(.5,.5,-.5,-.5),18,18)
            class Title(QLabel):
                def mousePressEvent(self,event):
                    if event.button()==Qt.LeftButton:
                        hub.window.setProperty('manualPosition',True)
                        hub.window.windowHandle().startSystemMove()
            class Page(QWebEnginePage):
                def acceptNavigationRequest(self,target,kind,main):return not main or allowed(service,target.toString())
                def createWindow(self,kind):return self
                def javaScriptConsoleMessage(self,*args):pass
            self.service=service;self.window=Window();self.window.setWindowFlags(Qt.Tool|Qt.FramelessWindowHint|Qt.WindowStaysOnTopHint)
            brand={'instagram':'Instagram','telegram':'Telegram','whatsapp':'WhatsApp'}[service]
            self.window.setWindowTitle(brand+' · Kaito')
            self.window.setAttribute(Qt.WA_TranslucentBackground)
            self.window.setAutoFillBackground(False)
            self.window.setStyleSheet('QWidget{background:transparent;color:#f4f4f7;} QPushButton{border:1px solid #454957;border-radius:10px;padding:4px;min-width:22px;min-height:22px;} QPushButton:hover{background:#343e50;} QPushButton:checked{background:#405779;border-color:#83b7ef;}')
            layout=QVBoxLayout(self.window);layout.setContentsMargins(12,8,12,12);bar=QHBoxLayout()
            bar.addWidget(Title(brand),1)
            pin=QPushButton();pin.setToolTip({'kk':'Бекіту','ru':'Закрепить','en':'Pin'}.get(self.b.config.language,'Pin'));pin.setCheckable(True);pin.toggled.connect(self.set_pinned);bar.addWidget(pin)
            pixmap=QPixmap();pixmap.loadFromData(b'<svg xmlns="http://www.w3.org/2000/svg" width="20" height="20" viewBox="0 0 24 24"><path d="M8 3h8l-1 7 4 5H5l4-5-1-7m4 12v7" fill="none" stroke="#edf3ff" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>','SVG');pin.setIcon(QIcon(pixmap))
            hide=QPushButton('⌄');hide.setToolTip({'kk':'Жасыру','ru':'Скрыть','en':'Hide'}.get(self.b.config.language,'Hide'));hide.clicked.connect(self.hide);bar.addWidget(hide);layout.addLayout(bar)
            directory=data_dir()/'browser'/('social-'+service);directory.mkdir(parents=True,exist_ok=True)
            self.profile=self.shared_profile or QWebEngineProfile('kaito-social-'+service,self)
            # Keep the real Chromium version; remove Qt's extra product token
            # which some sites misclassify as an obsolete browser.
            if self.owns_profile:
                self.profile.setHttpUserAgent(re.sub(r'\s*QtWebEngine/\S+','',self.profile.httpUserAgent()))
                self.profile.setPersistentStoragePath(str(directory/'storage'));self.profile.setCachePath(str(directory/'cache'))
                self.profile.setHttpCacheType(QWebEngineProfile.DiskHttpCache);self.profile.setHttpCacheMaximumSize(8*1024*1024)
                self.profile.setPersistentCookiesPolicy(QWebEngineProfile.ForcePersistentCookies)
                self.profile.downloadRequested.connect(lambda d:d.cancel())
            self.view=QWebEngineView(self.window);page=Page(self.profile,self.view);self.view.setPage(page);page.setBackgroundColor(QColor('#1a202b'))
            self.view.setZoomFactor(.8 if service=='instagram' else .85 if service=='telegram' else .65)
            page.settings().setAttribute(QWebEngineSettings.LocalContentCanAccessFileUrls,False)
            page.featurePermissionRequested.connect(lambda origin,feature:page.setFeaturePermission(origin,feature,QWebEnginePage.PermissionDeniedByUser))
            layout.addWidget(self.view);self.view.loadStarted.connect(self.started);self.view.loadFinished.connect(self.loaded)
            if service=='telegram':
                self.qr_label=QLabel('QR…');self.qr_label.setAlignment(Qt.AlignCenter);layout.addWidget(self.qr_label);self.view.resize(800,600);self.view.hide();page.setVisible(True)
            self.view.urlChanged.connect(self.fit_content)
            self.view.urlChanged.connect(self.route_story)
            self.view.setUrl(QUrl(url or SITES[service]));self.timer.start()
        elif url:self.view.setUrl(QUrl(url))
        if show:self.show()

    def started(self):self.loading=True;self.error='';self.b.changed.emit()
    def loaded(self,ok):self.loading=False;self.error='' if ok else 'load';self.read_stories();self.read_chats();self.b.changed.emit()

    def set_pinned(self,value):
        self.pinned=bool(value);self.restore=False
        self.window.setProperty('pinned',self.pinned)
        if self.pinned:self.window.setProperty('manualPosition',True)

    def fit_content(self,*args):
        if not self.window or not self.view:return
        area=self.b.window.screen().availableGeometry()
        wide=self.service=='instagram' and self.view.url().path().startswith('/direct/')
        self.window.resize(min(420 if wide else 280 if self.service=='instagram' and story_url(self.view.url().toString()) else 300,area.width()-24),min(300 if self.service=='telegram' else 300 if wide else 460 if self.service=='instagram' and story_url(self.view.url().toString()) else 400,area.height()-24))
        if self.positioned:
            self.window.move(max(area.left(),min(self.window.x(),area.right()-self.window.width()+1)),max(area.top(),min(self.window.y(),area.bottom()-self.window.height()+1)))

    def show(self):
        if not self.window:return
        if self.service=='telegram' and self.chat_ready:return
        from PySide6.QtWebEngineCore import QWebEnginePage
        self.view.page().setLifecycleState(QWebEnginePage.Active);self.view.page().setAudioMuted(False)
        main=self.b.window;area=main.screen().availableGeometry()
        self.fit_content();width=self.window.width();height=self.window.height()
        if not self.positioned:
            x=main.x()+main.width()+12
            if x+width>area.right():x=main.x()-width-12
            self.window.move(max(area.left(),min(x,area.right()-width+1)),max(area.top(),min(main.y(),area.bottom()-height+1)))
            self.positioned=True
        self.window.show();self.window.raise_();self.window.activateWindow();self.restore=False;self.b.changed.emit()

    def hide(self):
        if not self.window:return
        from PySide6.QtWebEngineCore import QWebEnginePage
        self.restore=False;self.window.hide();self.view.page().setAudioMuted(True)
        self.view.page().runJavaScript("document.querySelectorAll('video,audio').forEach(x=>x.pause())")
        self.view.page().setLifecycleState(QWebEnginePage.Frozen);self.b.changed.emit()

    def sync(self):
        if not self.window:return
        expanded=self.b.level>1 and bool(self.b.window and self.b.window.isVisible() and self.b.window.visibility()!=3)
        if not expanded and self.window.isVisible() and not self.pinned:self.hide();self.restore=True
        elif expanded and self.restore:self.show()
        self.samples+=1
        if self.samples%6==0:
            active=self.window.isVisible() or (expanded and getattr(self.b,'tab','')==self.service and self.shared_profile is None)
            if self.view:
                from PySide6.QtWebEngineCore import QWebEnginePage
                state=QWebEnginePage.Active if active else QWebEnginePage.Frozen
                if self.service=='telegram':self.view.page().setVisible(active)
                if self.view.page().lifecycleState()!=state:self.view.page().setLifecycleState(state)
            if active:self.read_stories();self.read_chats();self.read_messages();self.read_qr();self.read_notifications()

    def read_stories(self):
        if self.service!='instagram' or not self.view or self.reading:return
        if self.view.url().path().startswith('/accounts/login'):
            if self.stories:self.stories=[];self.b.changed.emit()
            return
        self.view.page().runJavaScript(INSTAGRAM_CHROME)
        self.reading=True;generation=self.generation
        def done(raw):
            if generation!=self.generation:return
            self.reading=False
            try:rows=json.loads(raw)
            except (ValueError,TypeError):return
            if not isinstance(rows,list):return
            rows=[r for r in rows if isinstance(r,dict) and (story_url(r.get('url','')) or re.fullmatch(r'story-\d{1,2}',str(r.get('key','')))) and str(r.get('cover','')).startswith('https://')][:50]
            # Keep the home tray while an individual story is open.
            if rows or not story_url(self.view.url().toString()):
                if rows!=self.stories:self.stories=rows;self.b.changed.emit()
            if self.pending_story:
                selected=next((r for r in rows if r.get('name')==self.pending_story),None)
                if selected:
                    self.pending_story='';QTimer.singleShot(0,lambda:self.open_story(selected['key']))
        self.view.page().runJavaScript(INSTAGRAM_TRAY,done)

    def open_story(self,key):
        row=next((r for r in self.stories if r.get('key')==key),None)
        if not row:return
        if self.story_router:
            if story_url(row.get('url','')):self.story_router(row['url']);return
            self.route_pending=True
            from PySide6.QtWebEngineCore import QWebEnginePage
            self.view.page().setVisible(True);self.view.page().setLifecycleState(QWebEnginePage.Active)
        else:self.show()
        if story_url(row.get('url','')):self.view.setUrl(QUrl(row['url']));return
        if self.view.url().path()!='/':
            self.pending_story=row['name'];self.view.setUrl(QUrl(SITES['instagram']));return
        self.view.page().runJavaScript('document.querySelector('+json.dumps('[data-kaito-story="'+key+'"]')+')?.click()')

    def route_story(self,url):
        if self.route_pending and self.story_router and story_url(url.toString()):
            self.route_pending=False;self.story_router(url.toString());self.view.setUrl(QUrl(SITES['instagram']))

    def read_chats(self):
        if self.service!='telegram' or not self.view:return
        generation=self.generation
        def done(raw):
            if generation!=self.generation:return
            try:rows=json.loads(raw)
            except (ValueError,TypeError):return
            if isinstance(rows,dict) and rows.get('login'):
                if self.chat_ready or self.chats:self.chats=[];self.chat_ready=False;self.b.changed.emit()
                return
            if not isinstance(rows,list):return
            rows=[r for r in rows if isinstance(r,dict) and re.fullmatch(r'-?\d+',str(r.get('id','')))][:100]
            updates={r['id']:r for r in rows};known={r['id'] for r in self.chats}
            rows=[updates.get(r['id'],r) for r in self.chats]+[r for r in rows if r['id'] not in known]
            if rows!=self.chats or not self.chat_ready:
                self.chats=rows;self.chat_ready=True;self.b.changed.emit()
        self.view.page().runJavaScript(TELEGRAM_CHATS,done)

    def open_chat(self,identifier):
        if not any(r['id']==identifier for r in self.chats):return
        self.selected_chat=identifier;self.messages=[]
        from PySide6.QtWebEngineCore import QWebEnginePage
        self.view.page().setLifecycleState(QWebEnginePage.Active)
        href=next((r.get('href','') for r in self.chats if r['id']==identifier),'')
        fallback='location.hash='+json.dumps(href)+';return true' if re.fullmatch(r'#-?\d+',href) else 'return false'
        self.view.page().runJavaScript('(()=>{const el=document.querySelector('+json.dumps('.chatlist a.chatlist-chat[data-peer-id="'+identifier+'"],#chatlist a.chatlist-chat[data-peer-id="'+identifier+'"]')+');if(!el){'+fallback+'};el.dispatchEvent(new MouseEvent(("ontouchstart" in window)?"mousedown":"click",{bubbles:true,button:0}));return true})()')
        self.b.changed.emit();QTimer.singleShot(700,self.read_messages)

    def more_chats(self):
        if self.service!='telegram' or not self.view:return
        self.view.page().runJavaScript("document.querySelector('#chatlist-container .folders-scrollable.active')?.scrollBy(0,400)")
        QTimer.singleShot(800,self.read_chats)

    def read_qr(self):
        if self.service!='telegram' or not self.view or not self.qr_label:return
        if self.chat_ready:
            if self.window.isVisible():self.window.hide();self.restore=False
            return
        def done(raw):
            if not self.qr_label or not isinstance(raw,str) or not raw.startswith('data:image/png;base64,'):return
            from PySide6.QtGui import QPixmap
            picture=QPixmap();picture.loadFromData(base64.b64decode(raw.split(',',1)[1]));self.qr_label.setPixmap(picture.scaled(240,240,Qt.KeepAspectRatio,Qt.FastTransformation))
        self.view.page().runJavaScript("(()=>{const root=document.querySelector('#auth-pages')||document;const c=[...root.querySelectorAll('canvas')].find(c=>c.width>=160&&c.width<=1000);return c?c.toDataURL('image/png'):''})()",done)

    def read_messages(self):
        if self.service!='telegram' or not self.view or not self.selected_chat:return
        selected=self.selected_chat;generation=self.generation
        def done(raw):
            if generation!=self.generation or selected!=self.selected_chat:return
            try:result=json.loads(raw)
            except (ValueError,TypeError):return
            if not isinstance(result,dict) or str(result.get('peer'))!=selected:return
            self.messages=result.get('messages',[])
            if self.pending_send:
                text,known,started=self.pending_send
                if any(m.get('mine') and m.get('text','').startswith(text) and m.get('id') not in known and not m.get('pending') for m in self.messages):self.pending_send=None;self.sending=False;self.sent+=1
                elif time.monotonic()-started>25:self.pending_send=None;self.sending=False;self.error='messenger_send_unknown'
            self.b.changed.emit()
        self.view.page().runJavaScript(TELEGRAM_MESSAGES,done)

    def read_notifications(self):
        if self.service!='instagram' or not self.view or self.instagram_mode!='notifications':return
        def done(raw):
            try:rows=json.loads(raw)
            except (ValueError,TypeError):return
            if isinstance(rows,list) and rows!=self.notifications:self.notifications=rows;self.b.changed.emit()
        self.view.page().runJavaScript('''JSON.stringify((()=>{if(!location.pathname.includes('/accounts/activity')&&!location.pathname.includes('/notifications'))return [];const root=document.querySelector('main,[role="main"]');if(!root)return [];const rows=[...root.querySelectorAll('[role="button"],a')].map(x=>({text:(x.innerText||'').trim(),cover:x.querySelector('img')?.src||''})).filter(x=>x.text&&x.text.length>8);return rows.length?rows.slice(0,50):[{text:(root.innerText||'').trim().slice(0,20000),cover:''}]})())''',done)

    def send_text(self,text):
        if not self.selected_chat or self.sending or not text.strip() or len(text)>4000:return
        self.sending=True;self.error='';self.pending_send=(text,{m['id'] for m in self.messages},time.monotonic())
        script='''(()=>{const host=document.querySelector('#column-center .bubbles');const peer=host?.getAttribute('data-peer-id')||document.querySelector('#column-center [data-peer-id]')?.getAttribute('data-peer-id')||location.hash.slice(1);if(String(peer)!==PEER)return false;const input=document.querySelector('#column-center .input-message-input[contenteditable="true"]');const button=document.querySelector('#column-center .btn-send');if(!input||!button)return false;input.focus();document.execCommand('selectAll',false,null);document.execCommand('insertText',false,TEXT);input.dispatchEvent(new InputEvent('input',{bubbles:true,inputType:'insertText',data:TEXT}));button.dispatchEvent(new MouseEvent(('ontouchstart' in window)?'mousedown':'click',{bubbles:true,button:0}));return true})()'''.replace('PEER',json.dumps(self.selected_chat)).replace('TEXT',json.dumps(text))
        def done(ok):
            if not ok:self.pending_send=None;self.sending=False;self.error='messenger_send_unknown'
            self.b.changed.emit()
        self.view.page().runJavaScript(script,done)

    def close(self):
        self.timer.stop();self.generation+=1;self.reading=False;self.restore=False
        window,profile,view=self.window,self.profile,self.view
        self.window=None;self.view=None;self.profile=None
        if window:
            window.hide()
            if view:view.page().deleteLater()
            window.deleteLater()
        if profile and self.owns_profile:profile.deleteLater()


def side_positions(anchor, area, sizes, gap=12, reserved=()):
    """Place independent windows in right/left columns, then stack vertically.

    Work-area coordinates may be negative on a secondary monitor. Never move
    Kaito just to open a service. On a small screen a cascade keeps headers usable.
    """
    ax,ay,aw,ah=anchor;left,top,width,height=area
    right=left+width;bottom=top+height;result=[];occupied=[anchor,*reserved]
    for w,h in sizes:
        candidates=[]
        for y in (ay,ay+ah+gap,ay-h-gap,top,bottom-h):
            for x in (ax+aw+gap,ax-w-gap):
                if left<=x and x+w<=right and top<=y and y+h<=bottom:
                    candidates.append((x,y))
        def overlaps(x,y):
            return sum(max(0,min(x+w,ox+ow)-max(x,ox))*max(0,min(y+h,oy+oh)-max(y,oy)) for ox,oy,ow,oh in occupied)
        if not candidates:
            candidates=[(max(left,min(ax+aw+gap,right-w)),max(top,min(ay+24*len(result),bottom-h)))]
        x,y=min(candidates,key=lambda p:overlaps(*p));result.append((x,y));occupied.append((x,y,w,h))
    return result


class SocialBrowser(QObject):
    """Lazy independent service tabs: switching service never destroys a page."""
    def __init__(self,bridge):
        super().__init__(bridge if isinstance(bridge,QObject) else None)
        self.b=bridge;self.sessions={};self.service='';self.layout_key=None
        self.timer=QTimer(self);self.timer.setInterval(500);self.timer.timeout.connect(self.arrange)

    def snapshot(self):
        active=self.sessions.get(self.service)
        result=active.snapshot() if active else dict(service='',stories=[],error='',loading=False,visible=False)
        instagram=self.sessions.get('instagram')
        result['stories']=instagram.stories if instagram else []
        result['instagramMode']=instagram.instagram_mode if instagram else 'stories'
        result['notifications']=instagram.notifications if instagram else []
        telegram=self.sessions.get('telegram')
        result['telegramChats']=telegram.chats if telegram else []
        result['telegramReady']=telegram.chat_ready if telegram else False
        result['windows']={key:value.snapshot()['visible'] for key,value in self.sessions.items()}
        return result

    def hovering(self):return any(session.hovering() for session in self.sessions.values())

    def open(self,service,url='',show=True):
        if service not in SITES or (url and not (service=='instagram' and instagram_target(url))):return
        self.service=service
        if service not in self.sessions:self.sessions[service]=SocialSession(self.b)
        if service=='instagram':
            base=self.sessions[service]
            base.story_router=lambda target:self.open('instagram',target)
            if url and (urlparse(url).path.startswith('/direct/') or story_url(url)):
                if not base.profile:base.open('instagram',show=False)
                slot='instagram_story' if story_url(url) else 'instagram_direct'
                if slot not in self.sessions:self.sessions[slot]=SocialSession(self.b,base.profile)
                self.sessions[slot].open(service,url,show=show);self.timer.start();self.arrange();return
        self.sessions[service].open(service,url,show=show)
        self.timer.start();self.arrange()

    def ensure(self,service):
        if service not in ('instagram','telegram') or service in self.sessions:return
        from ..config import data_dir
        if (data_dir()/'browser'/('social-'+service)/'storage').is_dir():self.open(service,show=False)

    def arrange(self):
        main=getattr(self.b,'window',None)
        if not main or not hasattr(main,'screen'):return
        windows=[]
        music=main.findChild(QObject,'musicWindow')
        if music and music.isVisible():windows.append(music)
        for session in self.sessions.values():
            if session.window and session.window.isVisible():windows.append(session.window)
        qr=main.findChild(QObject,'messengerQrWindow')
        if qr and qr.isVisible():windows.append(qr)
        if not windows:return
        reserved=[(w.x(),w.y(),w.width(),w.height()) for w in windows if w.property('manualPosition') or w.property('pinned')]
        windows=[w for w in windows if not (w.property('manualPosition') or w.property('pinned'))]
        area=main.screen().availableGeometry()
        anchor=(main.x(),main.y(),main.width(),main.height())
        sizes=[(w.width(),w.height()) for w in windows]
        key=(anchor,area.getRect(),tuple(reserved),tuple((id(w),*size) for w,size in zip(windows,sizes)))
        if key==self.layout_key:return
        self.layout_key=key
        for window,(x,y) in zip(windows,side_positions(anchor,area.getRect(),sizes,reserved=reserved)):
            if hasattr(window,'move'):window.move(x,y)
            else:window.setX(x);window.setY(y)

    def close(self):
        self.timer.stop()
        for session in reversed(list(self.sessions.values())):session.close()
        self.sessions.clear();self.layout_key=None
