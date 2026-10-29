import math
from PySide6.QtCore import Qt, QRectF, QTimer, Signal
from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel, QPushButton
from ..i18n import tr
from .avatar import Avatar


class VoiceOrb(QWidget):
    """Breathing halo around the listening character (decorative, not a level meter)."""
    def __init__(self):
        super().__init__()
        self.setFixedSize(100, 100)
        self.character = Avatar(self)
        self.character.setFixedSize(62, 62)
        self.character.move(19, 19)
        self.character.set_activity('listening')
        self.character.timer.timeout.connect(self.update)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(Qt.NoPen)
        phase = self.character.phase
        for size, alpha in ((94, 16), (80, 25), (68, 32)):
            diameter = size + 3 * math.sin(phase * 0.65)
            p.setBrush(QColor(139, 157, 181, alpha))
            p.drawEllipse(QRectF((100 - diameter) / 2, (100 - diameter) / 2, diameter, diameter))


class VoiceWaves(QWidget):
    def __init__(self):
        super().__init__()
        self.phase = 0.0
        self.setFixedHeight(46)
        self.timer = QTimer(self)
        self.timer.setInterval(40)
        self.timer.timeout.connect(self.advance)

    def advance(self):
        self.phase += 0.18
        self.update()

    def showEvent(self, event):
        self.timer.start()

    def hideEvent(self, event):
        self.timer.stop()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(Qt.NoPen)
        for i in range(19):
            envelope = math.sin(math.pi * (i + 1) / 20)
            height = 4 + 28 * envelope * (0.35 + 0.65 * abs(math.sin(self.phase + i * 0.52)))
            p.setBrush(QColor(137, 151, 173, 110 + int(120 * envelope)))
            p.drawRoundedRect(QRectF(self.width() / 2 + (i - 9) * 8 - 2, (46 - height) / 2, 4, height), 2, 2)


class VoicePanel(QWidget):
    stopped = Signal()

    def __init__(self, language):
        super().__init__()
        box = QVBoxLayout(self)
        box.setContentsMargins(0, 0, 0, 0)
        box.setSpacing(8)
        orb = VoiceOrb()
        self.character = orb.character
        box.addWidget(orb, 0, Qt.AlignCenter)
        title = QLabel(tr('voice_listening_title', language))
        title.setAlignment(Qt.AlignCenter)
        title.setStyleSheet('font-size:18px;font-weight:600;')
        box.addWidget(title)
        box.addWidget(VoiceWaves())
        hint = QLabel(tr('voice_local_hint', language))
        hint.setAlignment(Qt.AlignCenter)
        hint.setObjectName('muted')
        hint.setWordWrap(True)
        box.addWidget(hint)
        stop = QPushButton(tr('cancel', language))
        stop.setMinimumHeight(38)
        stop.clicked.connect(self.stopped)
        box.addWidget(stop)
