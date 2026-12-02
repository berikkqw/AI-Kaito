"""Application coordination; blocking API and tool work stays in the pool."""
import copy
import sys
from pathlib import Path
from threading import Event
from typing import Callable

from PySide6.QtCore import (QAbstractNativeEventFilter, QEvent, QPoint, QRectF, QPropertyAnimation,
                            QEasingCurve, QParallelAnimationGroup, QThreadPool, QTimer, Qt)
from PySide6.QtGui import QColor, QPainter, QPainterPath, QRegion
from PySide6.QtWidgets import (QApplication, QCheckBox, QFileDialog, QGraphicsOpacityEffect,
    QLabel, QMenu, QPushButton, QSystemTrayIcon, QVBoxLayout, QWidget)

from .ai.anthropic_provider import AnthropicProvider
from .ai.demo_provider import DemoProvider
from .ai.ollama_provider import OllamaProvider
from .attachments import load_attachment
from .config import Config, load_config, save_config
from .commands import local_reply
from .i18n import tr
from .jobs import Decision, Job
from .permissions import PermissionManager, Tier
from . import platform_win, storage, database
from .tools.dispatcher import ToolDispatcher
from .tools.registry import TOOLS, DESKTOP_TOOLS
from .ui.cards import Card
from .ui.icons import icon
from .ui.onboarding import OnboardingForm
from .ui.permission_prompt import PermissionPrompt
from .ui.pill import Pill
from .ui.settings import SettingsForm
from .ui.organizer import Organizer, OrganizerEditor
from .ui.camera_dock import CameraDock
from .ui.voice_panel import VoicePanel
from .ui.home import HomePanel
from .ui.theme import CARD_GAP, CARD_RADIUS, CARD_WIDTH, PILL_HEIGHT, PILL_WIDTH, SHADOW_MARGIN


class NativeFilter(QAbstractNativeEventFilter):
    def __init__(self, callback: Callable[[], None]) -> None:
        super().__init__()
        self.callback = callback

    def nativeEventFilter(self, event_type, message) -> tuple[bool, int]:
        if platform_win.is_hotkey_message(bytes(event_type), int(message)):
            self.callback()
            return True, 0
        return False, 0


class Window(QWidget):
    def __init__(self, app: QApplication, *, integration: bool = True) -> None:
        super().__init__()
        self.app = app
        self.integration = integration
        self.config = load_config()
        self.key = ''
        self.provider = DemoProvider(self.config.language)
        self.pool = QThreadPool(self)
        self.jobs: set[Job] = set()
        self.chat_job: Job | None = None
        self.cancelled = Event()
        self.pending: Decision | None = None
        self.attachments: list[dict] = []
        self.attachment_size = 0
        self.confirmed_paths: set[str] = set()
        self.busy = False
        self.modal_open = False
        self.closing = False
        self.credentials_changed = False
        self.panel_visible = False
        self.mode = 'idle'
        self.reminder_check_running = False
        self.voice_cancelled = Event()
        self.listening = False
        self.screen_capture_pending = False
        self.wake_job = None
        self.wake_cancelled = Event()
        self.wake_paused = False
        self.hotkey = platform_win.Hotkey()
        self.setWindowTitle('Do AI')
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setFocusPolicy(Qt.StrongFocus)
        self.setFixedSize(PILL_WIDTH + SHADOW_MARGIN * 2, PILL_HEIGHT + SHADOW_MARGIN * 2)
        self.pill = Pill()
        self.pill.setParent(self)
        self.pill.move(SHADOW_MARGIN, SHADOW_MARGIN)
        self.dock = CameraDock(self)
        self.card = Card()
        self.card.setParent(self)
        self.card.hide()
        self.opacity = QGraphicsOpacityEffect(self.card)
        self.opacity.setOpacity(1)
        self.card.setGraphicsEffect(self.opacity)
        self.opacity.opacityChanged.connect(lambda _: self.update())
        self.pill.submitted.connect(self.submit)
        self.pill.escaped.connect(self.collapse)
        self.pill.attached.connect(self.attach)
        self.pill.voice.connect(self.start_voice)
        self.pill.resized.connect(self.reflow)
        self.pill.moved.connect(lambda delta: self.move(self.pos() + delta))
        self.pill.drag_finished.connect(self.dock.finish_drag)
        self.pill.opened.connect(self.dock.open_clicked)
        self.pill.menu_requested.connect(self.show_menu)
        self.card.menu.clicked.connect(self.show_menu)
        self.card.dismiss.clicked.connect(self.collapse)
        self.apply_config()
        self.rebuild_provider()
        app.styleHints().colorSchemeChanged.connect(self.system_theme_changed)
        self.place()
        app.installEventFilter(self)
        self.native_filter = NativeFilter(self.activate)
        self.tray: QSystemTrayIcon | None = None
        if integration:
            app.installNativeEventFilter(self.native_filter)
            self.make_tray()
            self.hotkey.register(self.config.hotkey)
            self.start_job(Job(storage.get_api_key, 'storage_error'), self.key_loaded)
            self.reminder_timer = QTimer(self)
            self.reminder_timer.timeout.connect(self.check_reminders)
            self.reminder_timer.start(30000)
            QTimer.singleShot(5000, self.check_reminders)
            self.wake_timer = QTimer(self)
            self.wake_timer.timeout.connect(self.check_wake)
            self.wake_timer.start(2000)
        if not self.config.name:
            self.show_settings(onboarding=True)
        self.reflow()
        if self.config.camera_docked and self.config.name:
            QTimer.singleShot(0, self.dock.dock)

    def t(self, key: str, **values: object) -> str:
        return tr(key, self.config.language, **values)

    def apply_config(self) -> None:
        topmost = bool(self.windowFlags() & Qt.WindowStaysOnTopHint)
        if topmost != self.config.always_on_top:
            visible = self.isVisible()
            self.setWindowFlag(Qt.WindowStaysOnTopHint, self.config.always_on_top)
            if visible:
                self.show()
        self.pill.apply(self.config.theme, self.config.name, self.config.language, self.config.avatar, self.config.avatar_color)
        self.card.apply(self.config.theme, self.config.language)
        if getattr(self, 'tray', None):
            self.make_tray_menu()

    def system_theme_changed(self, scheme: object) -> None:
        if self.config.theme == 'system':
            self.apply_config()

    def key_loaded(self, key: str) -> None:
        if self.credentials_changed:
            return
        self.key = key
        self.rebuild_provider()

    def rebuild_provider(self) -> None:
        previous = self.provider
        if self.config.provider == 'ollama':
            self.provider = OllamaProvider(copy.deepcopy(self.config))
        elif self.config.provider == 'anthropic' and self.key:
            self.provider = AnthropicProvider(self.key, copy.deepcopy(self.config))
        else:
            self.provider = DemoProvider(self.config.language)
        if type(previous) is type(self.provider) and isinstance(previous, (AnthropicProvider, OllamaProvider)) and previous.config.share_personal_context == self.config.share_personal_context and previous.config.model == self.config.model and previous.config.local_model == self.config.local_model and previous.config.local_vision_model == self.config.local_vision_model:
            self.provider.history = previous.history

    def start_job(self, job: Job, completed: Callable[[object], None], failed: Callable[[str], None] | None = None) -> None:
        self.jobs.add(job)
        def done(value: object) -> None:
            self.jobs.discard(job)
            if not self.closing:
                completed(value)
        def error(key: str) -> None:
            self.jobs.discard(job)
            if not self.closing:
                (failed or self.job_error)(key)
        job.signals.done.connect(done)
        job.signals.failed.connect(error)
        self.pool.start(job)

    def job_error(self, key: str) -> None:
        self.modal_open = False
        self.busy = False
        self.chat_job = None
        self.pill.set_busy(False)
        self.apply_config()
        self.show_text(self.t(key))

    def place(self) -> None:
        saved = self.config.position
        screen = next((s for s in self.app.screens() if s.name() == saved.get('screen')), self.app.primaryScreen())
        area = screen.availableGeometry()
        center = area.x() + int(saved.get('x', 0.5) * area.width())
        y = area.y() + int(saved.get('y', 0) * area.height())
        self.move(max(area.left(), min(center - self.width() // 2, area.right() - self.width() + 1)), max(area.top(), min(y, area.bottom() - self.height() + 1)))

    def save_position(self) -> None:
        self.reflow()
        center = self.x() + self.pill.x() + PILL_WIDTH // 2
        screen = self.app.screenAt(QPoint(center, self.y() + 25)) or self.app.primaryScreen()
        area = screen.availableGeometry()
        self.config.position = {'screen': screen.name(), 'x': (center - area.x()) / area.width(), 'y': (self.y() - area.y()) / area.height()}
        self.start_job(Job(lambda: save_config(self.config), 'storage_error'), lambda _: None)

    def persist_preferences(self):
        self.start_job(Job(lambda: save_config(self.config), 'storage_error'), lambda _: None)

    def reflow(self) -> None:
        if self.dock.state != 'open':
            self.pill.move((self.width() - self.pill.width()) // 2, SHADOW_MARGIN)
            self.update_mask()
            self.update()
            return
        center = self.x() + self.width() // 2
        top = self.y()
        width = (self.card.width() if self.panel_visible else PILL_WIDTH) + SHADOW_MARGIN * 2
        panel_y = SHADOW_MARGIN + self.pill.height() + CARD_GAP
        height = panel_y + self.card.height() + SHADOW_MARGIN if self.panel_visible else self.pill.height() + SHADOW_MARGIN * 2
        screen = self.app.screenAt(QPoint(center, top + 25)) or self.app.primaryScreen()
        area = screen.availableGeometry()
        self.setFixedSize(width, height)
        self.move(max(area.left(), min(center - width // 2, area.right() - width + 1)), max(area.top(), min(top, area.bottom() - height + 1)))
        self.pill.move((width - self.pill.width()) // 2, SHADOW_MARGIN)
        self.card.move(SHADOW_MARGIN, panel_y)
        self.update_mask()
        self.update()

    def update_mask(self):
        # Restrict hit testing to the pill/card and their shadow margins.
        path = QPainterPath()
        path.addRoundedRect(QRectF(self.pill.geometry().adjusted(-SHADOW_MARGIN, -SHADOW_MARGIN, SHADOW_MARGIN, SHADOW_MARGIN)), PILL_HEIGHT / 2 + SHADOW_MARGIN, PILL_HEIGHT / 2 + SHADOW_MARGIN)
        if self.panel_visible:
            path.addRoundedRect(QRectF(self.card.geometry().adjusted(-SHADOW_MARGIN, -SHADOW_MARGIN, SHADOW_MARGIN, SHADOW_MARGIN)), CARD_RADIUS + SHADOW_MARGIN, CARD_RADIUS + SHADOW_MARGIN)
        self.setMask(QRegion(path.toFillPolygon().toPolygon()))

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setPen(Qt.NoPen)
        widgets = [self.pill] + ([self.card] if self.panel_visible else [])
        for widget in widgets:
            painter.setOpacity(self.opacity.opacity() if widget is self.card else 1)
            base = QRectF(widget.geometry()).translated(0, 2)
            for spread in range(16, 0, -1):
                painter.setBrush(QColor(67, 78, 98, round(1 + 2.7 * (1 - spread / 16) ** 2)))
                rect = base.adjusted(-spread, -spread, spread, spread)
                radius = (min(24, widget.height() / 2) if widget is self.pill else CARD_RADIUS) + spread
                painter.drawRoundedRect(rect, radius, radius)

    def reveal(self, *, wide: bool, mode: str) -> None:
        self.dock.restore()
        if hasattr(self, 'animation'):
            self.animation.stop()
            self.animation.deleteLater()
            del self.animation
        self.mode = mode
        self.panel_visible = True
        self.card.set_wide(wide)
        self.reflow()
        self.card.show()
        self.show()
        final = self.card.pos()
        self.animation = QParallelAnimationGroup(self)
        fade = QPropertyAnimation(self.opacity, b'opacity')
        fade.setStartValue(0)
        fade.setEndValue(1)
        slide = QPropertyAnimation(self.card, b'pos')
        slide.setStartValue(final + QPoint(0, -22))
        slide.setEndValue(final)
        slide.valueChanged.connect(lambda _: self.update_mask())
        for item in (fade, slide):
            item.setDuration(420)
            item.setEasingCurve(QEasingCurve.OutQuint)
            self.animation.addAnimation(item)
        self.animation.start()

    def show_text(self, text: str, wide: bool | None = None) -> None:
        if wide is None:
            wide = len(text) > 360 or len(text.splitlines()) > 8 or any(line.lstrip().startswith(('- ', '1. ', '• ')) for line in text.splitlines())
        self.card.set_wide(wide)
        self.card.set_text(text)
        self.reveal(wide=wide, mode='text')

    def collapse(self) -> None:
        if self.screen_capture_pending:
            self.screen_capture_pending = False
            self.busy = self.modal_open = False
            self.show()
        self.voice_cancelled.set()
        self.pill.set_listening(False)
        if hasattr(self, 'speech'):
            self.speech.stop()
        if self.chat_job is not None:
            self.cancelled.set()
        if self.pending:
            self.pending.resolve(False)
            self.pending = None
        self.attachments.clear()
        self.attachment_size = 0
        self.pill.input.clear()
        self.pill.input.clearFocus()
        self.setFocus(Qt.OtherFocusReason)
        self.mode = 'idle'
        if hasattr(self, 'animation'):
            self.animation.stop()
            self.animation.deleteLater()
            del self.animation
        if not self.panel_visible:
            self.reflow()
            return
        self.animation = QParallelAnimationGroup(self)
        fade = QPropertyAnimation(self.opacity, b'opacity')
        fade.setStartValue(self.opacity.opacity())
        fade.setEndValue(0)
        slide = QPropertyAnimation(self.card, b'pos')
        slide.setStartValue(self.card.pos())
        slide.setEndValue(self.card.pos() + QPoint(0, -6))
        for effect in (fade, slide):
            effect.setDuration(220)
            effect.setEasingCurve(QEasingCurve.InOutCubic)
            self.animation.addAnimation(effect)
        self.animation.finished.connect(self.finish_collapse)
        self.animation.start()

    def finish_collapse(self) -> None:
        self.panel_visible = False
        self.card.hide()
        self.reflow()

    def eventFilter(self, watched, event) -> bool:
        if event.type() == QEvent.KeyPress and event.key() == Qt.Key_Escape and self.isActiveWindow():
            self.wake_paused = True
            self.wake_cancelled.set()
            self.collapse()
            return True
        if watched is self and event.type() == QEvent.WindowDeactivate:
            QTimer.singleShot(0, self.deactivated)
        return super().eventFilter(watched, event)

    def deactivated(self) -> None:
        if self.dock.state != 'open':
            return
        if not self.modal_open and not self.app.activePopupWidget() and not self.isActiveWindow():
            self.collapse()

    def submit(self) -> None:
        if self.busy:
            return
        if not self.config.name:
            self.show_settings(onboarding=True)
            return
        message = self.pill.input.toPlainText().strip()
        if not message and not self.attachments:
            return
        self.busy = True
        self.wake_cancelled.set()
        self.cancelled = Event()
        attachments, self.attachments = self.attachments, []
        self.attachment_size = 0
        self.pill.input.clear()
        self.pill.set_busy(True)
        self.show_text(self.t('working'))
        provider = self.provider
        def answer():
            local = local_reply(message, dispatcher, self.config.language) if not attachments else None
            return local if local is not None else provider.reply(message or self.t('attachment_prompt'), attachments, dispatcher, self.cancelled)
        job = Job(answer)
        def ask(description: str, args: dict, remember: bool) -> tuple[bool, bool]:
            decision = Decision(description, remember)
            job.signals.permission.emit(decision)
            while not decision.event.wait(0.1):
                if self.cancelled.is_set():
                    return False, False
            return decision.allowed, decision.remember
        manager = PermissionManager(self.config, ask, self.cancelled)
        dispatcher = ToolDispatcher(manager, job.signals.progress.emit)
        dispatcher.confirmed_paths = self.confirmed_paths
        job.signals.permission.connect(self.permission_prompt)
        job.signals.progress.connect(self.progress)
        self.chat_job = job
        def completed(answer: object) -> None:
            self.modal_open = False
            self.busy = False
            self.chat_job = None
            self.pending = None
            self.pill.set_busy(False)
            self.apply_config()
            if self.cancelled.is_set():
                return
            last = dispatcher.calls[-1] if dispatcher.calls else ''
            wide = True if last in {'search_files', 'list_notes'} else False if last == 'create_note' else None
            self.show_text(str(answer), wide)
            if self.config.save_history:
                self.start_job(Job(lambda: database.save_exchange(message, str(answer)), 'storage_error'), lambda _: None)
            if self.config.speak_answers:
                self.speak(str(answer))
        self.start_job(job, completed)

    def progress(self, name: str) -> None:
        self.current_tool = name
        if not self.pending and not self.cancelled.is_set():
            self.show_text(self.t('working_step', step=self.t(name)), wide=True)

    def permission_prompt(self, decision: Decision) -> None:
        if self.closing or self.cancelled.is_set():
            decision.resolve(False)
            return
        self.pending = decision
        prompt = PermissionPrompt(self.config.name, decision.description, self.config.language, decision.remember_allowed)
        self.card.set_content(prompt, 260)
        def decide(allowed: bool, remember: bool) -> None:
            if self.pending is decision:
                self.pending = None
                self.modal_open = allowed and getattr(self, 'current_tool', '') in (DESKTOP_TOOLS | {'recycle_file'})
                decision.resolve(allowed, remember)
                self.show_text(self.t('working'))
        prompt.decided.connect(decide)
        self.reveal(wide=True, mode='permission')
        self.raise_()
        self.activateWindow()
        prompt.deny.setFocus()

    def attach(self) -> None:
        if self.busy:
            return
        self.modal_open = True
        path, _ = QFileDialog.getOpenFileName(self, self.t('attach'), '', self.t('attachment_filter'))
        self.modal_open = False
        if not path:
            return
        self.busy = True
        self.pill.set_busy(True)
        def loaded(value: object) -> None:
            block, size = value
            self.busy = False
            self.pill.set_busy(False)
            self.apply_config()
            if self.attachment_size + size > 20 * 1024 * 1024:
                self.show_text(self.t('attachment_large'))
                return
            self.attachments.append(block)
            self.attachment_size += size
            self.confirmed_paths.add(str(Path(path).resolve()))
            self.show_text(self.t('attached', name=Path(path).name))
            self.pill.focus_input()
        self.start_job(Job(lambda: load_attachment(path, local=isinstance(self.provider, OllamaProvider)), 'attachment_error'), loaded)

    def show_settings(self, onboarding: bool = False) -> None:
        if self.busy:
            return
        form = OnboardingForm(self.config, bool(self.key)) if onboarding or not self.config.name else SettingsForm(self.config, bool(self.key))
        form.saved.connect(self.save_settings)
        form.local_check_requested.connect(lambda model: self.check_local(form, model))
        form.vision_check_requested.connect(lambda model: self.check_local(form, model, vision=True))
        form.audit_requested.connect(self.show_audit)
        form.permissions_requested.connect(self.show_permissions)
        form.reset_requested.connect(self.reset_prompt)
        form.about_requested.connect(lambda: self.show_text(self.t('about_body'), True))
        self.card.set_content(form)
        self.reveal(wide=True, mode='settings')
        self.activateWindow()

    def check_local(self, form, model, vision=False):
        candidate = copy.deepcopy(self.config)
        if vision:
            candidate.local_vision_model = model
        else:
            candidate.local_model = model
        button = form.vision_check if vision else form.local_check
        button.setEnabled(False)
        form.local_hint.setText(self.t('local_checking'))
        def done(text):
            if self.card.content is form:
                button.setEnabled(True)
                form.local_hint.setText(text)
        self.start_job(Job(lambda: OllamaProvider(candidate).check(vision), 'local_error'), done, lambda key: done(self.t(key)))

    def save_settings(self, candidate: Config, new_key: str, remove_key: bool) -> None:
        self.busy = True
        self.wake_cancelled.set()
        self.wake_paused = False
        self.credentials_changed = True
        def save() -> str:
            key = self.key
            if new_key:
                storage.set_api_key(new_key)
                key = new_key
            elif remove_key:
                storage.remove_api_key()
                key = ''
            if self.integration and candidate.startup != self.config.startup:
                platform_win.set_startup(candidate.startup)
            save_config(candidate)
            return key
        def saved(key: str) -> None:
            self.busy = False
            self.config = candidate
            self.key = key
            self.rebuild_provider()
            self.apply_config()
            registered = self.hotkey.register(candidate.hotkey) if self.integration else True
            self.show_text(self.t('key_saved' if registered else 'hotkey_failed'))
        self.start_job(Job(save, 'storage_error'), saved)

    def show_permissions(self) -> None:
        if self.busy:
            return
        widget = QWidget()
        box = QVBoxLayout(widget)
        hint = QLabel(self.t('permissions_hint'))
        hint.setWordWrap(True)
        box.addWidget(hint)
        checks = {}
        for name, tool in TOOLS.items():
            if tool.tier == Tier.CONFIRM:
                check = QCheckBox(self.t(name))
                check.setChecked(name in self.config.allowed_tools)
                box.addWidget(check)
                checks[name] = check
        save = QPushButton(self.t('save'))
        def commit() -> None:
            self.config.allowed_tools = [name for name, check in checks.items() if check.isChecked()]
            self.start_job(Job(lambda: save_config(self.config), 'storage_error'), lambda _: self.show_text(self.t('key_saved')))
        save.clicked.connect(commit)
        box.addWidget(save)
        self.card.set_content(widget)
        self.reveal(wide=True, mode='permissions')

    def show_audit(self) -> None:
        self.start_job(Job(storage.read_audit, 'storage_error'), lambda value: self.show_text(str(value) or self.t('no_audit'), True))

    def reset_prompt(self) -> None:
        prompt = PermissionPrompt('', self.t('reset_confirm'), self.config.language, False)
        def decide(allowed: bool, remember: bool) -> None:
            if not allowed:
                self.show_settings()
                return
            self.busy = True
            self.credentials_changed = True
            candidate = Config()
            def reset() -> None:
                storage.remove_api_key()
                if self.integration:
                    platform_win.set_startup(False)
                save_config(candidate)
            def reset_done(_: object) -> None:
                self.busy = False
                self.config = candidate
                self.key = ''
                self.confirmed_paths.clear()
                self.rebuild_provider()
                self.apply_config()
                if self.integration:
                    self.hotkey.register(candidate.hotkey)
                self.show_settings(True)
            self.start_job(Job(reset, 'storage_error'), reset_done)
        prompt.decided.connect(decide)
        self.card.set_content(prompt, 260)
        self.reveal(wide=True, mode='reset')

    def clear_chat(self) -> None:
        if self.busy:
            return
        self.provider.clear()
        self.start_job(Job(database.clear_history, 'storage_error'), lambda _: None)
        self.confirmed_paths.clear()
        self.collapse()

    def build_menu(self) -> QMenu:
        menu = QMenu(self)
        header = menu.addAction(self.config.name or 'Do AI')
        header.setEnabled(False)
        menu.addSeparator()
        menu.addAction(self.t('show_hide'), self.toggle)
        menu.addAction(self.t('camera_dock'), self.dock.dock)
        for key, callback in (('planner', self.show_organizer), ('memory', lambda: self.show_organizer('memory')), ('reminders', lambda: self.show_organizer('reminders')), ('history', lambda: self.show_organizer('history')), ('screen_vision', self.screen_prompt), ('settings', self.show_settings), ('permissions', self.show_permissions), ('clear_chat', self.clear_chat)):
            action = menu.addAction(self.t(key), callback)
            action.setEnabled(not self.busy)
        menu.addSeparator()
        menu.addAction(self.t('quit'), self.quit)
        return menu

    def show_organizer(self, section='planner') -> None:
        if self.busy:
            return
        if not isinstance(section, str):
            section = 'planner'
        loaders = {'planner': database.list_tasks, 'memory': database.list_memory, 'reminders': database.list_reminders, 'history': database.history}
        self.busy = True
        def loaded(items):
            self.busy = False
            panel = Organizer(self.config.language, section, items)
            panel.requested.connect(self.organizer_action)
            self.card.set_content(panel)
            self.reveal(wide=True, mode=section)
        self.start_job(Job(loaders[section], 'storage_error'), loaded)

    def organizer_action(self, action, item) -> None:
        if self.busy:
            return
        if action == 'view':
            self.show_organizer(item)
            return
        if action.startswith('edit_'):
            section = action[5:]
            editor = OrganizerEditor(self.config.language, section, item)
            editor.cancelled.connect(lambda: self.show_organizer(section))
            editor.saved.connect(lambda values: self.save_organizer(section, values))
            self.card.set_content(editor)
            self.reveal(wide=True, mode='edit_' + section)
            return
        if action == 'toggle_task':
            self.organizer_job('planner', lambda: database.update_task(item['id'], status='todo' if item['status'] == 'done' else 'done'))
            return
        section = 'history' if action == 'clear_history' else action[7:]
        functions = {'planner': database.delete_task, 'memory': database.forget_fact, 'reminders': database.delete_reminder}
        prompt = PermissionPrompt('', self.t('delete_confirm', title=item.get('title', item.get('text', self.t('history')))), self.config.language, False)
        def decide(allow, remember):
            if allow:
                operation = database.clear_history if section == 'history' else lambda: functions[section](item['id'])
                self.organizer_job(section, operation)
            else:
                self.show_organizer(section)
        prompt.decided.connect(decide)
        self.card.set_content(prompt, 260)
        self.reveal(wide=True, mode='confirm_delete')

    def save_organizer(self, section, values):
        def save():
            fields = dict(values)
            if section == 'planner':
                if fields.get('id'):
                    return database.update_task(**fields)
                status = fields.pop('status')
                task = database.create_task(**fields)
                return database.update_task(task['id'], status=status) if status != 'todo' else task
            if section == 'memory':
                return database.remember_fact(**fields)
            return database.create_reminder(**fields)
        self.organizer_job(section, save)

    def organizer_job(self, section, operation):
        self.busy = True
        def done(_):
            self.busy = False
            self.show_organizer(section)
        self.start_job(Job(operation, 'storage_error'), done)

    def check_reminders(self):
        if self.closing or not self.config.notifications or self.reminder_check_running or not self.tray:
            return
        self.reminder_check_running = True
        def failed(_):
            self.reminder_check_running = False
        def ready(items):
            self.reminder_check_running = False
            if items and self.config.notifications and self.tray and QSystemTrayIcon.supportsMessages():
                self.tray.showMessage(self.t('reminders'), '\n'.join(row['text'] for row in items), QSystemTrayIcon.Information, 15000)
                self.start_job(Job(lambda: database.mark_delivered([row['id'] for row in items]), 'storage_error'), lambda _: None, failed)
        self.start_job(Job(database.due_reminders, 'storage_error'), ready, failed)

    def speak(self, text):
        from PySide6.QtTextToSpeech import QTextToSpeech
        from PySide6.QtCore import QLocale
        if not hasattr(self, 'speech'):
            self.speech = QTextToSpeech(self)
            self.speech.stateChanged.connect(lambda state: self.pill.set_speaking(state == QTextToSpeech.Speaking))
            self.speech.sayingWord.connect(self.pill.avatar.spoken_word)
        self.speech.setLocale(QLocale(self.config.language))
        self.wake_cancelled.set()
        self.speech.say(text[:6000])

    def start_voice(self):
        if self.busy:
            return
        if self.wake_job:
            self.wake_cancelled.set()
            QTimer.singleShot(150, self.start_voice)
            return
        self.busy = self.listening = True
        self.voice_cancelled = Event()
        self.pill.set_busy(True)
        self.pill.set_listening(True)
        voice_panel = VoicePanel(self.config.language)
        voice_panel.stopped.connect(self.collapse)
        self.card.set_content(voice_panel, 346)
        self.reveal(wide=False, mode='voice')
        def done(text):
            self.busy = self.listening = False
            self.pill.set_listening(False)
            self.pill.set_busy(False)
            self.apply_config()
            if self.voice_cancelled.is_set():
                return
            self.pill.input.setPlainText(text)
            self.show_text(self.t('voice_review' if text else 'voice_empty'))
            self.pill.focus_input()
        def failed(key):
            self.listening = False
            self.pill.set_listening(False)
            if self.voice_cancelled.is_set():
                self.busy = False
                self.pill.set_busy(False)
                self.apply_config()
            else:
                self.job_error(key)
        self.start_job(Job(lambda: platform_win.recognize_speech(self.config.language, self.voice_cancelled), 'voice_error'), done, failed)

    def check_wake(self):
        if self.closing or self.busy or self.wake_job or self.wake_paused or not self.config.wake_word_enabled or not self.config.name or self.mode in {'settings', 'permission'} or self.pill.input.toPlainText():
            return
        if hasattr(self, 'speech') and self.speech.state().name == 'Speaking':
            return
        from .voice import wait_for_wake
        self.wake_cancelled = Event()
        self.wake_job = Job(lambda: wait_for_wake(self.config.name, self.config.language, self.wake_cancelled), 'voice_error')
        self.pill.set_listening(True)
        self.pill.avatar.setToolTip(self.t('wake_active', name=self.config.name))
        if self.tray:
            self.tray.setToolTip(self.t('wake_active', name=self.config.name))
        def finish():
            self.wake_job = None
            self.pill.set_listening(False)
            self.pill.avatar.setToolTip('')
            if self.tray:
                self.tray.setToolTip('Do AI')
        def ready(command):
            finish()
            if command is not None:
                self.activate()
                self.wake_paused = True
                self.pill.input.setPlainText(command)
                self.show_text(self.t('voice_review'))
        def failed(key):
            finish()
            self.wake_paused = True
            self.show_text(self.t(key))
        self.start_job(self.wake_job, ready, failed)

    def screen_prompt(self):
        if self.busy:
            return
        prompt = PermissionPrompt('', self.t('screen_consent_local' if self.config.provider == 'ollama' else 'screen_consent'), self.config.language, False)
        def decide(allow, remember):
            if not allow:
                self.collapse()
                return
            self.busy = True
            self.modal_open = True
            self.screen_capture_pending = True
            self.hide()
            QTimer.singleShot(350, self.capture_screen)
        prompt.decided.connect(decide)
        self.card.set_content(prompt, 280)
        self.reveal(wide=True, mode='screen_consent')

    def capture_screen(self):
        if not self.screen_capture_pending or self.closing:
            return
        self.screen_capture_pending = False
        import base64
        from PySide6.QtCore import QBuffer, QIODevice
        screen = self.screen() or self.app.primaryScreen()
        picture = screen.grabWindow(0)
        self.modal_open = False
        self.busy = False
        self.show()
        if picture.isNull():
            self.show_text(self.t('screen_error'))
            return
        picture = picture.scaled(1280, 800, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        buffer = QBuffer()
        buffer.open(QIODevice.WriteOnly)
        if not picture.save(buffer, 'PNG'):
            self.show_text(self.t('screen_error'))
            return
        self.attachments = [{'type': 'image', 'source': {'type': 'base64', 'media_type': 'image/png', 'data': base64.b64encode(bytes(buffer.data())).decode('ascii')}}]
        self.attachment_size = buffer.size()
        self.pill.input.setPlainText(self.t('screen_question'))
        preview = QWidget()
        layout = QVBoxLayout(preview)
        layout.setContentsMargins(0, 0, 0, 0)
        thumbnail = QLabel()
        thumbnail.setAlignment(Qt.AlignCenter)
        thumbnail.setPixmap(picture.scaled(460, 180, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        layout.addWidget(thumbnail)
        hint = QLabel(self.t('screen_ready'))
        hint.setWordWrap(True)
        layout.addWidget(hint)
        analyse = QPushButton(self.t('analyse_screen'))
        analyse.clicked.connect(self.submit)
        layout.addWidget(analyse)
        discard = QPushButton(self.t('cancel'))
        discard.clicked.connect(self.collapse)
        layout.addWidget(discard)
        self.card.set_content(preview, 380)
        self.reveal(wide=True, mode='screen_preview')
        self.activateWindow()
        self.pill.focus_input()

    def show_menu(self) -> None:
        if self.busy or self.pending or (self.panel_visible and isinstance(self.card.content, PermissionPrompt)):
            return
        if not self.config.name:
            self.show_settings(onboarding=True)
            return
        panel = HomePanel(self.config.language, self.config.theme, self.config.name)
        panel.requested.connect(self.home_action)
        self.card.set_content(panel, 380)
        self.reveal(wide=True, mode='home')

    def home_action(self, action):
        if self.busy or self.pending or (self.panel_visible and isinstance(self.card.content, PermissionPrompt)):
            return
        actions = {
            'voice': self.start_voice, 'screen_vision': self.screen_prompt,
            'planner': self.show_organizer, 'memory': lambda: self.show_organizer('memory'),
            'history': lambda: self.show_organizer('history'), 'settings': self.show_settings,
            'permissions': self.show_permissions, 'camera_dock': self.dock.dock,
        }
        if action in actions:
            actions[action]()

    def make_tray(self) -> None:
        self.tray = QSystemTrayIcon(icon('avatar', '#D6D6D6', 32), self)
        self.tray.setToolTip('Do AI')
        self.make_tray_menu()
        self.tray.activated.connect(lambda reason: self.toggle() if reason == QSystemTrayIcon.Trigger else None)
        self.tray.show()

    def make_tray_menu(self) -> None:
        self.tray_menu = self.build_menu()
        self.tray.setContextMenu(self.tray_menu)

    def activate(self) -> None:
        self.dock.restore()
        self.wake_paused = False
        self.show()
        self.raise_()
        self.activateWindow()
        self.app.setActiveWindow(self)
        if not self.config.name:
            self.show_settings(True)
        else:
            self.pill.focus_input()

    def toggle(self) -> None:
        if self.isVisible() and self.dock.state == 'open':
            self.dock.dock()
        else:
            self.activate()

    def quit(self) -> None:
        self.closing = True
        self.dock.close()
        self.cancelled.set()
        self.voice_cancelled.set()
        self.wake_cancelled.set()
        if hasattr(self, 'speech'):
            self.speech.stop()
        if self.pending:
            self.pending.resolve(False)
        self.hotkey.unregister()
        if self.tray:
            self.tray.hide()
        self.hide()
        # Poll instead of blocking the UI while a bounded API call finishes.
        self.shutdown = QTimer(self)
        self.shutdown.timeout.connect(lambda: self.app.quit() if self.pool.activeThreadCount() == 0 else None)
        self.shutdown.start(50)

    def closeEvent(self, event) -> None:
        if self.closing:
            self.dock.close()
            event.accept()
        else:
            event.ignore()
            self.dock.dock()


def main() -> int:
    if '--voice-smoke-test' in sys.argv:
        try:
            import numpy as np
            from .local_voice import transcribe
            from sounddevice import query_devices
            query_devices()
            assert transcribe(np.zeros(16000, dtype=np.float32), 'en', Event()) == ''
            return 0
        except Exception:
            return 1
    app = QApplication(sys.argv)
    app.setApplicationName('Do AI')
    app.setApplicationDisplayName('Do AI')
    app.setQuitOnLastWindowClosed(False)
    smoke = '--smoke-test' in sys.argv
    window = Window(app, integration=not smoke)
    window.show()
    if smoke:
        QTimer.singleShot(800, window.quit)
    return app.exec()
