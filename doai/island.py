"""Qt Quick entry point. All application surfaces belong to one QML window."""
from __future__ import annotations
import json
import sys
import time
from pathlib import Path
from PySide6.QtCore import QObject, Property, Signal, Slot, QTimer, QUrl, QRectF, QPoint
from PySide6.QtGui import QCursor, QPainterPath, QRegion
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtWidgets import QApplication
from .config import load_config, save_config
from .i18n import tr
from . import platform_win


class IslandController(QObject):
    changed = Signal()
    focusInput = Signal()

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
                    screens=[s.name() for s in self.app.screens()], screen=self.config.screen_name,
                    provider=self.config.provider, model=self.config.model, endpoint=self.config.api_endpoint,
                    personality=self.config.personality, hotkey=self.config.hotkey,
                    clipboardEnabled=self.config.clipboard_enabled, musicEnabled=self.config.music_enabled,
                    voiceEnabled=self.config.voice_enabled, dictationEnabled=self.config.dictation_enabled,
                    usage=-1, activeLine='', timerText='00:00', timerRunning=False)

    @Slot(str, result=str)
    def text(self, key):
        return tr(key, self.config.language)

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
        self.last_active = time.monotonic()
        if name == 'wake':
            self.wake()
        elif name == 'expand':
            self.level, self.page = 3, ''
        elif name == 'collapse':
            self.level, self.page = 1, ''
            self.window.setFlag(__import__('PySide6.QtCore', fromlist=['Qt']).Qt.WindowDoesNotAcceptFocus, False)
        elif name == 'hide':
            self.level, self.page = 0, ''
        elif name == 'tab':
            self.tab, self.page, self.level = data['tab'], '', 3
        elif name == 'settings':
            self.page, self.level = 'settings', 3
        elif name == 'save_settings':
            self.save_settings(data)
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
        save_config(self.config)
        self.settings_error = ''
        self.page = ''
        self.place()

    def shutdown(self):
        self.clock.stop()
        self.app.quit()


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
