from PySide6.QtCore import Qt, QSize
from PySide6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QScrollArea, QVBoxLayout, QWidget

from ..i18n import tr
from .icons import icon
from .theme import CARD_HEIGHT, CARD_WIDTH, SMALL_CARD_WIDTH, stylesheet, palette


class Card(QWidget):
    def __init__(self, wide: bool = False) -> None:
        super().__init__()
        self.wide = wide
        self.setObjectName('card')
        self.setAttribute(Qt.WA_StyledBackground)
        self.setFixedWidth(CARD_WIDTH if wide else SMALL_CARD_WIDTH)
        self.box = QVBoxLayout(self)
        self.box.setContentsMargins(22, 16, 22, 20)
        self.box.setSpacing(10)
        head = QHBoxLayout()
        self.document = QLabel()
        self.document.setPixmap(icon('document', '#9CA7B7', 24).pixmap(22, 26))
        self.document.setFixedSize(22, 26)
        self.document.setAlignment(Qt.AlignCenter)
        head.addWidget(self.document)
        self.brand = QLabel('Do AI')
        self.brand.setStyleSheet('color:#8C9AAF;font-size:12px;font-weight:600;letter-spacing:1px;')
        head.addWidget(self.brand)
        head.addStretch()
        self.menu = QPushButton()
        self.menu.setObjectName('iconButton')
        self.menu.setIcon(icon('hexagon', '#9CA7B7'))
        self.menu.setIconSize(QSize(22, 22))
        self.menu.setFixedSize(26, 26)
        head.addWidget(self.menu)
        self.dismiss = QPushButton()
        self.dismiss.setObjectName('iconButton')
        self.dismiss.setIconSize(QSize(17, 17))
        self.dismiss.setFixedSize(26, 26)
        head.addWidget(self.dismiss)
        self.box.addLayout(head)
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QScrollArea.NoFrame)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.box.addWidget(self.scroll, 1)
        self.content: QWidget | None = None

    def set_wide(self, wide: bool) -> None:
        self.wide = wide
        self.setFixedWidth(CARD_WIDTH if wide else SMALL_CARD_WIDTH)
        self.document.setVisible(not wide)
        self.menu.setVisible(True)

    def apply(self, theme: str, language: str) -> None:
        self.setStyleSheet(stylesheet(theme))
        colors = palette(theme)
        self.brand.setStyleSheet(f"color:{colors['placeholder']};font-size:12px;font-weight:600;letter-spacing:1px;")
        self.document.setPixmap(icon('document', colors['placeholder'], 24).pixmap(22, 26))
        self.menu.setIcon(icon('hexagon', colors['placeholder']))
        self.dismiss.setIcon(icon('close', colors['placeholder']))
        self.dismiss.setToolTip(tr('close', language))
        self.dismiss.setAccessibleName(tr('close', language))
        self.menu.setToolTip(tr('menu', language))
        self.menu.setAccessibleName(tr('menu', language))

    def set_content(self, widget: QWidget, height: int = 400) -> None:
        old = self.scroll.takeWidget()
        if old:
            old.deleteLater()
        self.content = widget
        widget.setObjectName('cardContent')
        self.scroll.setWidget(widget)
        self.setFixedHeight(min(CARD_HEIGHT, max(120, height)))

    def set_text(self, text: str) -> None:
        label = QLabel(text)
        label.setTextFormat(Qt.PlainText)
        label.setWordWrap(True)
        label.setAlignment(Qt.AlignLeft | Qt.AlignTop)
        label.setTextInteractionFlags(Qt.TextSelectableByMouse)
        label.setStyleSheet('font-size:14px;line-height:1.5;')
        available = self.width() - 52
        label.setFixedWidth(available)
        self.set_content(label, CARD_HEIGHT)
        label.ensurePolished()
        self.setFixedHeight(min(CARD_HEIGHT, max(148, label.heightForWidth(available) + 96)))
