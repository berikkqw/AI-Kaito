"""Qt Quick entry point. All application surfaces belong to one QML window."""
from __future__ import annotations
import json
import sys
import time
import copy
import uuid
from threading import Event
from urllib.parse import urlparse
from pathlib import Path
from PySide6.QtCore import QObject, Property, Signal, Slot, QTimer, QUrl, QRectF, QPoint, QThreadPool
from PySide6.QtGui import QCursor, QPainterPath, QRegion
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtWidgets import QApplication
from .config import load_config, save_config
from .i18n import tr, catalog
from . import platform_win
from . import storage, database
from .jobs import Job
from .permissions import PermissionManager, Tier
from .tools.dispatcher import ToolDispatcher
from .tools.registry import TOOLS
from .ai.anthropic_provider import AnthropicProvider
from .ai.ollama_provider import OllamaProvider
from .ai.demo_provider import DemoProvider
from .attachments import load_attachment


class IslandController(QObject):
    changed = Signal()
    focusInput = Signal()
    requestDecision = Signal(object)
    textChunk = Signal(str)
    reviewText = Signal(str)

    def __init__(self, app, integration=True):
        super().__init__()
        self.app, self.integration = app, integration
        self.config = load_config()
        self.window = None
        self.level = 3 if not self.config.name else 1
        self.tab = 'home'
        self.page = 'onboarding' if not self.config.name else ''
        self.mood = 'idle'
        self.busy = False
        self.last_active = time.monotonic()
        self.away_since = None
        self.card_text = ''
        self.settings_error = ''
        self.messages = []
        self.sessions = []
        self.inbox = []
        self.notes = []
        self.approval = {}
        self.pool = QThreadPool(self)
        self.jobs = set()
        self.cancelled = Event()
        self.requests = {}
        self.attachments = []
        self.attachment_names = []
        self.attachment_size = 0
        self.key = ''
        self.provider = DemoProvider(self.config.language)
        self.requestDecision.connect(self.present_request)
        self.textChunk.connect(self.append_token)
        self.rebuild_provider()
        self.run_job(storage.list_notes, self.set_notes)
        if integration:
            self.run_job(storage.get_api_key, self.key_loaded)
        self.clock = QTimer(self)
        self.clock.setInterval(200)
        self.clock.timeout.connect(self.tick)
        self.clock.start()

    @Property('QVariantMap', notify=changed)
    def state(self):
        return dict(level=self.level, tab=self.tab, page=self.page, name=self.config.name,
                    language=self.config.language, theme=self.config.island_theme,
                    reduceMotion=self.config.reduce_motion or not platform_win.animation_effects(),
                    accessory=self.config.mascot_accessory, mascotColor=self.config.avatar_color,
                    alwaysShow=self.config.always_show_pill, mood=self.mood, busy=self.busy,
                    time=time.strftime('%H:%M'), date=time.strftime('%d.%m.%Y'),
                    card=self.card_text, error=self.settings_error, messages=self.messages,
                    sessions=self.sessions, inbox=self.inbox, notes=self.notes, approval=self.approval,
                    attachments=self.attachment_names, allowedTools=self.config.allowed_tools,
                    screens=[s.name() for s in self.app.screens()], screen=self.config.screen_name,
                    provider=self.config.provider, model=self.config.model, endpoint=self.config.api_endpoint,
                    personality=self.config.personality, hotkey=self.config.hotkey,
                    clipboardEnabled=self.config.clipboard_enabled, musicEnabled=self.config.music_enabled,
                    voiceEnabled=self.config.voice_enabled, dictationEnabled=self.config.dictation_enabled,
                    usage=-1, activeLine='', timerText='00:00', timerRunning=False)

    @Slot(str, result=str)
    def text(self, key):
        return catalog(self.config.language).get(key,key)

    def bind(self, window):
        self.window = window
        self.place()

    def place(self):
        if self.window:
            screen = next((s for s in self.app.screens() if s.name() == self.config.screen_name), self.app.primaryScreen())
            area = screen.geometry()
            self.window.setScreen(screen)
            self.window.setPosition(area.center().x() - self.window.width() // 2, area.top())

    @Slot(float, float, float, float, float)
    def mask(self, x, y, width, height, radius):
        if self.window:
            path = QPainterPath()
            path.addRoundedRect(QRectF(x, y, width, height), radius, radius)
            self.window.setMask(QRegion(path.toFillPolygon().toPolygon()))

    def tick(self):
        if not self.window:
            return
        point = QCursor.pos()
        area = self.window.screen().geometry()
        hot = abs(point.x() - area.center().x()) < 68 and area.top() <= point.y() <= area.top() + 18
        local = self.window.mapFromGlobal(point)
        inside = self.window.mask().contains(local)
        now = time.monotonic()
        if hot and self.level == 0:
            self.wake(False)
        if self.level == 1 and not self.busy and not self.config.always_show_pill:
            if inside or self.window.isActive():
                self.away_since = None
            elif self.away_since is None:
                self.away_since = now
            elif now - self.away_since >= 1.2:
                self.level = 0
                self.changed.emit()
        if int(now) != getattr(self, '_second', -1):
            self._second = int(now)
            for request in list(self.requests.values()):
                if now>=request['deadline']:
                    self.resolve_request(request['id'],False)
                elif self.approval.get('id')==request['id']:
                    self.approval['remaining']=int(request['deadline']-now)
            self.changed.emit()

    def wake(self, focus=True):
        self.level = max(1, self.level)
        self.mood = 'wave'
        self.last_active = time.monotonic()
        self.changed.emit()
        if focus and self.window:
            self.window.requestActivate()
            self.focusInput.emit()
        QTimer.singleShot(550, self.idle_mood)

    def idle_mood(self):
        if not self.busy and not self.approval:
            self.mood = 'idle'
            self.changed.emit()

    @Slot(str, str)
    def action(self, name, raw=''):
        data = json.loads(raw) if raw else {}
        if self.approval and name not in ('decision','collapse','quit'):
            return
        self.last_active = time.monotonic()
        if name == 'wake':
            self.wake()
        elif name == 'expand':
            self.level, self.page = 3, ''
        elif name == 'collapse':
            self.level, self.page = 1, ''
            self.cancelled.set()
            for request in list(self.requests.values()):
                self.resolve_request(request['id'], False)
        elif name == 'hide':
            self.level, self.page = 0, ''
        elif name == 'tab':
            self.tab, self.page, self.level = data['tab'], '', 3
        elif name == 'settings':
            self.page, self.level = 'settings', 3
        elif name == 'save_settings':
            self.save_settings(data)
        elif name == 'send':
            self.send(data.get('text', ''))
        elif name == 'decision':
            self.resolve_request(data['id'], data.get('allow', False), data.get('always', False), data.get('confirmed', False))
        elif name == 'attach':
            path = QUrl(data['url']).toLocalFile()
            if path:
                self.confirm(self.text('attach_confirm')+'\n'+path, lambda: self.attach(path))
        elif name == 'remove_attachments':
            self.attachments.clear(); self.attachment_names.clear(); self.attachment_size=0
        elif name == 'save_note':
            title, text = str(data.get('title','')).strip(), str(data.get('text',''))
            if title and text:
                self.run_job(lambda: storage.create_note(title[:200],text[:100000]), lambda _: self.refresh_notes())
        elif name == 'delete_note':
            self.confirm(self.text('delete_confirm').replace('{title}',data.get('title','')), lambda: self.run_job(lambda:storage.delete_note(data['id']),lambda _:self.refresh_notes()))
        elif name == 'clear_chat':
            self.messages.clear(); self.provider.clear()
            self.run_job(database.clear_history,lambda _:None)
        elif name == 'permissions':
            self.page, self.level = 'permissions', 3
        elif name == 'revoke':
            self.config.allowed_tools=[x for x in self.config.allowed_tools if x!=data['tool']]
            self.run_job(lambda:save_config(self.config),lambda _:None)
        elif name == 'audit':
            self.run_job(storage.read_audit, lambda text:self.show_card(text or self.text('no_audit')))
        elif name == 'about':
            self.show_card(self.text('about_island'))
        elif name == 'quit':
            self.shutdown()
        self.changed.emit()

    def save_settings(self, data):
        name = str(data.get('name', self.config.name)).strip()
        if not 1 <= len(name) <= 24:
            self.settings_error = self.text('name_required')
            return
        self.config.name = name
        for field, choices in {'language': ('kk', 'ru', 'en'), 'island_theme': ('dark', 'light', 'system'),
                               'mascot_accessory': ('none', 'tymaq', 'glasses', 'headphones'),
                               'provider': ('ollama', 'anthropic', 'demo')}.items():
            if data.get(field) in choices:
                setattr(self.config, field, data[field])
        for field in ('always_show_pill', 'reduce_motion', 'clipboard_enabled', 'music_enabled', 'voice_enabled', 'dictation_enabled'):
            if type(data.get(field)) is bool:
                setattr(self.config, field, data[field])
        if data.get('screen_name') in [s.name() for s in self.app.screens()]:
            self.config.screen_name = data['screen_name']
        for field in ('model','personality','hotkey'):
            if isinstance(data.get(field), str) and len(data[field])<=4000:
                setattr(self.config,field,data[field])
        if 'api_endpoint' in data:
            endpoint = urlparse(data['api_endpoint'])
            if not endpoint.hostname or endpoint.username or endpoint.password or (endpoint.scheme!='https' and not (endpoint.scheme=='http' and endpoint.hostname in ('127.0.0.1','localhost'))):
                self.settings_error=self.text('invalid_settings'); return
            self.config.api_endpoint=data['api_endpoint'].rstrip('/')
        if data.get('api_key'):
            key = data['api_key']
            def persist_key():
                import keyring
                keyring.set_password('Do AI','anthropic_api_key',key)
                return key
            self.run_job(persist_key,self.key_loaded)
        self.run_job(lambda:save_config(self.config),lambda _:None)
        self.settings_error = ''
        self.page = ''
        self.place()
        self.rebuild_provider()

    def run_job(self, function, completed, error='service_error'):
        job=Job(function,error)
        self.jobs.add(job)
        def done(value):
            self.jobs.discard(job)
            completed(value)
            self.changed.emit()
        def failed(key):
            self.jobs.discard(job)
            self.busy=False
            self.show_card(self.text(key))
        job.signals.done.connect(done)
        job.signals.failed.connect(failed)
        self.pool.start(job)

    def set_notes(self, rows):
        self.notes=rows

    def refresh_notes(self):
        self.run_job(storage.list_notes,self.set_notes)

    def key_loaded(self,key):
        self.key=key
        self.rebuild_provider()

    def rebuild_provider(self):
        cfg=copy.deepcopy(self.config)
        previous=self.provider
        if cfg.provider=='anthropic' and self.key:
            self.provider=AnthropicProvider(self.key,cfg)
            self.provider.tool_names={k for k,v in TOOLS.items() if v.tier!=Tier.CRITICAL}
        elif cfg.provider=='ollama':
            self.provider=OllamaProvider(cfg)
        else:
            self.provider=DemoProvider(cfg.language)
        if type(previous) is type(self.provider) and hasattr(previous,'history'):
            self.provider.history=previous.history

    def show_card(self,text):
        self.card_text=str(text)
        self.level=2
        self.changed.emit()

    def present_request(self, request):
        self.requests[request['id']]=request
        self.approval={k:v for k,v in request.items() if k not in ('event','callback','result')}
        self.approval['remaining']=max(0,int(request['deadline']-time.monotonic()))
        self.level=2
        self.mood='attention'
        self.changed.emit()

    def confirm(self,text,callback,remember=False):
        request=dict(id=str(uuid.uuid4()),text=text,remember=remember,event=Event(),result=(False,False),
                     deadline=time.monotonic()+self.config.hook_timeout,callback=callback)
        self.present_request(request)

    def ask(self, description, args, remember):
        request=dict(id=str(uuid.uuid4()),text=description,remember=remember,event=Event(),result=(False,False),deadline=time.monotonic()+self.config.hook_timeout)
        self.requestDecision.emit(request)
        while not request['event'].wait(.1):
            if self.cancelled.is_set() or time.monotonic()>=request['deadline']:
                return False,False
        return request['result']

    def resolve_request(self, request_id, allow, always=False, confirmed=False):
        request=self.requests.get(request_id)
        if not request: return
        if time.monotonic()>=request['deadline']: allow=False
        if always and allow and request.get('remember') and not confirmed:
            self.approval=dict(self.approval,confirmAlways=True)
            self.changed.emit();return
        request['result']=(bool(allow),bool(always and confirmed and request.get('remember')))
        request['event'].set()
        self.requests.pop(request_id,None)
        self.approval={}
        self.mood='thinking' if self.busy else 'idle'
        if allow and request.get('callback'): request['callback']()
        if self.requests: self.present_request(next(iter(self.requests.values())))
        else: self.level=3 if self.messages else 1
        self.changed.emit()

    def attach(self,path):
        def loaded(result):
            content,size=result
            if self.attachment_size+size>20*1024*1024:
                self.show_card(self.text('attachment_large'));return
            self.attachments.append(content)
            self.attachment_names.append(Path(path).name)
            self.attachment_size+=size
            self.level,self.tab=3,'chat'
        self.run_job(lambda:load_attachment(path),loaded,'attachment_error')

    def append_token(self,token):
        if self.messages and self.messages[-1]['role']=='assistant':
            self.messages[-1]['text']+=token
            self.changed.emit()

    def send(self,text):
        text=str(text).strip()
        if self.busy or not self.config.name or (not text and not self.attachments):return
        self.busy=True
        self.cancelled=Event()
        self.mood='thinking'
        self.level,self.tab,self.page=3,'chat',''
        attachments,self.attachments=self.attachments,[]
        self.attachment_names=[];self.attachment_size=0
        self.messages.extend([dict(role='user',text=text),dict(role='assistant',text='')])
        self.messages=self.messages[-100:]
        provider=self.provider
        manager=PermissionManager(self.config,self.ask,self.cancelled)
        dispatcher=ToolDispatcher(manager,lambda _:None)
        def dispatch(name,args):
            if name not in TOOLS or TOOLS[name].tier==Tier.CRITICAL:return {'error':'disabled_in_island'}
            return dispatcher(name,args)
        def reply():
            if isinstance(provider,DemoProvider):return self.text('demo_hint')
            if isinstance(provider,AnthropicProvider):return provider.reply(text,attachments,dispatch,self.cancelled,self.textChunk.emit)
            return provider.reply(text,attachments,dispatch,self.cancelled)
        def finished(answer):
            self.messages[-1]['text']=str(answer)
            self.busy=False;self.mood='happy'
            if self.config.save_history:self.run_job(lambda:database.save_exchange(text,str(answer)),lambda _:None)
            self.refresh_notes()
            QTimer.singleShot(550,self.idle_mood)
        self.run_job(reply,finished)

    def shutdown(self):
        self.cancelled.set()
        for request in self.requests.values():request['event'].set()
        self.clock.stop()
        self.shutdown_timer=QTimer(self)
        self.shutdown_timer.timeout.connect(lambda:self.app.quit() if self.pool.activeThreadCount()==0 else None)
        self.shutdown_timer.start(50)


def main():
    if '--legacy' in sys.argv or '--voice-smoke-test' in sys.argv:
        from .app import main as legacy
        return legacy()
    app = QApplication(sys.argv)
    app.setApplicationName('Do AI')
    app.setQuitOnLastWindowClosed(False)
    engine = QQmlApplicationEngine()
    bridge = IslandController(app, integration='--smoke-test' not in sys.argv)
    engine.rootContext().setContextProperty('B', bridge)
    path = Path(__file__).resolve().parent / 'qml' / 'Island.qml'
    engine.load(QUrl.fromLocalFile(str(path)))
    if not engine.rootObjects():
        return 2
    bridge.bind(engine.rootObjects()[0])
    if '--smoke-test' in sys.argv:
        QTimer.singleShot(1200, bridge.shutdown)
    return app.exec()
