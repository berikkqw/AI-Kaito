"""Compact, keyboard-accessible shortcuts for the floating assistant."""
from PySide6.QtCore import QSize, Qt, Signal
from PySide6.QtWidgets import QWidget, QLabel, QPushButton, QVBoxLayout, QHBoxLayout, QGridLayout

from ..i18n import tr
from .icons import icon
from .theme import palette


class HomePanel(QWidget):
    requested = Signal(str)

    def __init__(self, language, theme, name):
        super().__init__()
        colors = palette(theme)
        box = QVBoxLayout(self)
        box.setContentsMargins(0, 0, 0, 0)
        box.setSpacing(12)
        title = QLabel(name or 'Do AI')
        title.setTextFormat(Qt.PlainText)
        title.setObjectName('sectionTitle')
        box.addWidget(title)
        hint = QLabel(tr('home_hint', language))
        hint.setObjectName('muted')
        hint.setWordWrap(True)
        box.addWidget(hint)
        grid = QGridLayout()
        grid.setSpacing(8)
        self.buttons = {}
        actions = (
            ('voice', 'mic'), ('screen_vision', 'screen'),
            ('planner', 'document'), ('memory', 'spark'),
            ('history', 'history'), ('settings', 'hexagon'),
            ('permissions', 'shield'), ('camera_dock', 'dock'),
        )
        for index, (key, glyph) in enumerate(actions):
            button = QPushButton()
            button.setObjectName('menuTile')
            button.setMinimumHeight(50)
            button.setMinimumWidth(0)
            button.setCursor(Qt.PointingHandCursor)
            button.setAccessibleName(tr(key, language))
            row = QHBoxLayout(button)
            row.setContentsMargins(13, 8, 10, 8)
            row.setSpacing(10)
            picture = QLabel()
            picture.setPixmap(icon(glyph, colors['accent']).pixmap(QSize(22, 22)))
            picture.setAttribute(Qt.WA_TransparentForMouseEvents)
            row.addWidget(picture)
            text = QLabel(tr(key, language))
            text.setWordWrap(True)
            text.setAttribute(Qt.WA_TransparentForMouseEvents)
            row.addWidget(text, 1)
            button.clicked.connect(lambda checked=False, action=key: self.requested.emit(action))
            grid.addWidget(button, index // 2, index % 2)
            self.buttons[key] = button
        grid.setColumnStretch(0, 1)
        grid.setColumnStretch(1, 1)
        box.addLayout(grid)
        box.addStretch()
