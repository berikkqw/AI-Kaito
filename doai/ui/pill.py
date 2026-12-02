from PySide6.QtCore import QEvent, QPoint, QSize, Qt, Signal, QTimer, Property, QPropertyAnimation, QEasingCurve
from PySide6.QtGui import QColor, QPalette, QPixmap, QTextCursor
from PySide6.QtWidgets import QGraphicsDropShadowEffect, QHBoxLayout, QLabel, QPlainTextEdit, QPushButton, QWidget

from ..i18n import tr
from .icons import icon
from .theme import AVATAR_SIZE, PILL_HEIGHT, PILL_WIDTH, PEEK_WIDTH, PEEK_HEIGHT, PEEK_AVATAR_SIZE, palette
from .avatar import Avatar


class Input(QPlainTextEdit):
    submitted = Signal()
    escaped = Signal()
    focused = Signal()
    clicked = Signal()

    def mousePressEvent(self, event):
        self.clicked.emit()
        super().mousePressEvent(event)

    def keyPressEvent(self, event) -> None:
        if event.key() in (Qt.Key_Return, Qt.Key_Enter) and not event.modifiers() & Qt.ShiftModifier:
            self.submitted.emit()
        elif event.key() == Qt.Key_Escape:
            self.escaped.emit()
        else:
            super().keyPressEvent(event)

    def focusInEvent(self, event) -> None:
        super().focusInEvent(event)
        self.focused.emit()

    def focusOutEvent(self, event) -> None:
        super().focusOutEvent(event)
        self.focused.emit()


class Pill(QWidget):
    submitted = Signal()
    escaped = Signal()
    attached = Signal()
    voice = Signal()
    resized = Signal()
    moved = Signal(QPoint)
    drag_finished = Signal()
    opened = Signal()
    menu_requested = Signal()

    def __init__(self) -> None:
        super().__init__()
        self.setObjectName('pill')
        self.setAttribute(Qt.WA_StyledBackground)
        self.setFixedSize(PILL_WIDTH, PILL_HEIGHT)
        self.language = 'en'
        self.busy = False
        self.listening = False
        self.speaking = False
        self.preview = False
        self._compactness = 0.0
        self.morph = QPropertyAnimation(self, b'compactness', self)
        self.morph.setDuration(420)
        self.morph.setEasingCurve(QEasingCurve.OutQuint)
        self._drag: QPoint | None = None
        row = QHBoxLayout(self)
        row.setContentsMargins(9, 8, 9, 8)
        row.setSpacing(8)
        self.row = row
        self.avatar = Avatar()
        self.avatar.setFixedSize(AVATAR_SIZE, AVATAR_SIZE)
        self.avatar.installEventFilter(self)
        shadow = QGraphicsDropShadowEffect(self.avatar)
        shadow.setBlurRadius(6)
        shadow.setOffset(0, 2)
        shadow.setColor(QColor(86, 98, 120, 48))
        self.avatar.setGraphicsEffect(shadow)
        row.addWidget(self.avatar)
        self.input = Input()
        self.input.setObjectName('input')
        self.input.setFrameShape(QPlainTextEdit.NoFrame)
        self.input.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.input.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.input.setTabChangesFocus(True)
        self.input.setFixedHeight(28)
        self.input.setMinimumWidth(0)
        self.input.document().setDocumentMargin(4)
        row.addWidget(self.input, 1)
        self.action = QPushButton()
        self.action.setObjectName('action')
        self.action.setFocusPolicy(Qt.NoFocus)
        self.action.setFixedSize(28, 30)
        self.action.setIconSize(QSize(22, 22))
        row.addWidget(self.action)
        self.menu_button = QPushButton()
        self.menu_button.setObjectName('action')
        self.menu_button.setFixedSize(22, 28)
        self.menu_button.setFocusPolicy(Qt.TabFocus)
        self.menu_button.setIconSize(QSize(17, 17))
        self.menu_button.clicked.connect(self.menu_requested)
        row.addWidget(self.menu_button)
        self.input.textChanged.connect(self.update_state)
        self.input.focused.connect(self.update_state)
        self.input.clicked.connect(self.opened)
        self.input.submitted.connect(self.submitted)
        self.input.escaped.connect(self.escaped)
        self.action.clicked.connect(self.click_action)
        self.apply('light', '', 'en', 'smile', '#FFFFFF')

    def get_compactness(self):
        return self._compactness

    def set_compactness(self, value):
        self._compactness = max(0.0, min(1.0, value))
        compact = self._compactness
        self.input.setVisible(compact < 0.02)
        self.action.setVisible(compact < 0.02)
        self.menu_button.setVisible(compact < 0.02)
        self.row.setContentsMargins(9, round(8 - 5 * compact), 9, round(8 - 5 * compact))
        self.row.setAlignment(Qt.AlignCenter if compact >= 0.02 else Qt.Alignment())
        avatar_size = round(AVATAR_SIZE + (PEEK_AVATAR_SIZE - AVATAR_SIZE) * compact)
        self.avatar.setFixedSize(avatar_size, avatar_size)
        expanded_height = PILL_HEIGHT + self.input.height() - 28
        self.setFixedSize(round(PILL_WIDTH + (PEEK_WIDTH - PILL_WIDTH) * compact), round(expanded_height + (PEEK_HEIGHT - expanded_height) * compact))
        self.resized.emit()

    compactness = Property(float, get_compactness, set_compactness)

    def expand(self):
        self.morph.stop()
        self.morph.setStartValue(self._compactness)
        self.morph.setEndValue(0.0)
        self.morph.start()

    def apply(self, theme: str, name: str, language: str, avatar: str, color: str) -> None:
        self.language = language
        c = palette(theme)
        self.placeholder_color = c['placeholder']
        self.setStyleSheet(f"#pill {{background:qlineargradient(x1:0,y1:0,x2:0.4,y2:1,stop:0 {c['card']},stop:1 {c['surface']});border:1px solid {c['border']};border-radius:15px;}} #input {{background:transparent;color:{c['text']};border:0;padding:0;font:13px 'Segoe UI';}} #action {{background:transparent;border:0;border-radius:11px;padding:0;}} #action:hover,#action:focus {{background:{c['selection']};}}")
        self.menu_button.setIcon(icon('hexagon', c['placeholder'], 18))
        self.menu_button.setToolTip(tr('menu', language))
        self.menu_button.setAccessibleName(tr('menu', language))
        p = self.input.palette()
        p.setColor(QPalette.PlaceholderText, QColor(c['placeholder']))
        self.input.setPalette(p)
        self.input.setPlaceholderText(tr('ask', language, name=name) if name else tr('name', language))
        self.avatar.configure(color, avatar)
        self.update_state()

    def update_state(self) -> None:
        self.state = 'typing' if self.input.toPlainText() else 'focused' if self.input.hasFocus() else 'idle'
        p = self.input.palette()
        p.setColor(QPalette.PlaceholderText, QColor(self.placeholder_color))
        self.input.setPalette(p)
        glyph = {'typing': 'paperclip', 'focused': 'mic', 'idle': 'pen'}[self.state]
        if self.listening:
            glyph = 'mic'
        self.action.setIcon(icon(glyph, '#909BAA', size=24))
        self.avatar.set_activity('speaking' if self.speaking else 'listening' if self.listening else 'thinking' if self.busy else 'idle')
        self.action.setToolTip(tr({'typing': 'attach', 'focused': 'voice', 'idle': 'focus'}[self.state], self.language))
        self.action.setAccessibleName(self.action.toolTip())
        metrics = self.input.fontMetrics()
        width = max(1, self.input.viewport().width() - 8)
        lines = sum(max(1, (metrics.horizontalAdvance(line) + width - 1) // width) for line in self.input.toPlainText().split('\n'))
        height = 28 + 18 * (min(3, lines) - 1)
        if not self.preview and self._compactness == 0 and self.input.height() != height:
            self.input.setFixedHeight(height)
            self.setFixedHeight(PILL_HEIGHT + height - 28)
            self.resized.emit()

    def set_busy(self, busy: bool) -> None:
        self.busy = busy
        self.input.setReadOnly(busy or self.preview)
        self.action.setEnabled(not busy)
        if busy:
            self.input.setPlaceholderText(tr('working', self.language))
        self.update_state()

    def set_listening(self, listening: bool) -> None:
        self.listening = listening
        self.update_state()

    def set_speaking(self, speaking: bool) -> None:
        self.speaking = speaking
        self.update_state()

    def set_preview(self, preview: bool) -> None:
        self.preview = preview
        self.input.setFocusPolicy(Qt.NoFocus if preview else Qt.StrongFocus)
        self.input.setReadOnly(self.busy or preview)
        if preview:
            self.input.clearFocus()

    def click_action(self) -> None:
        if self.preview:
            self.opened.emit()
            return
        state = self.state
        self.opened.emit()
        if state == 'typing':
            self.attached.emit()
        elif state == 'focused':
            self.voice.emit()
        else:
            self.focus_input()

    def focus_input(self) -> None:
        if self._compactness > 0:
            QTimer.singleShot(440, self.focus_after_expand)
            return
        self.input.setFocus(Qt.ShortcutFocusReason)
        self.input.moveCursor(QTextCursor.End)
        self.update_state()

    def focus_after_expand(self):
        if not self.preview and self.isVisible() and self._compactness == 0:
            self.focus_input()

    def _press(self, event) -> None:
        if event.button() == Qt.LeftButton:
            if self.preview:
                self.opened.emit()
            self._drag = event.globalPosition().toPoint()
            self._moved = False

    def _move(self, event) -> None:
        if self._drag is not None and event.buttons() & Qt.LeftButton:
            current = event.globalPosition().toPoint()
            delta = current - self._drag
            if delta.manhattanLength() > 2 or self._moved:
                self.moved.emit(delta)
                self._drag = current
                self._moved = True

    def _release(self) -> None:
        if self._drag is not None:
            self._drag = None
            if self._moved:
                self.drag_finished.emit()
            else:
                self.opened.emit()
                self.focus_input()

    def mousePressEvent(self, event) -> None:
        self._press(event)

    def mouseMoveEvent(self, event) -> None:
        self._move(event)

    def mouseReleaseEvent(self, event) -> None:
        self._release()

    def eventFilter(self, watched, event) -> bool:
        if watched is self.avatar:
            if event.type() == QEvent.MouseButtonPress:
                self._press(event)
                return True
            if event.type() == QEvent.MouseMove:
                self._move(event)
                return True
            if event.type() == QEvent.MouseButtonRelease:
                self._release()
                return True
        return super().eventFilter(watched, event)
