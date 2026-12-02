"""Animated character rig with gaze, eyelids, breathing and speech gestures."""
import math
from PySide6.QtCore import QElapsedTimer, QRectF, Qt, QTimer
from PySide6.QtGui import QColor, QCursor, QPainter, QPainterPath, QPen, QRadialGradient
from PySide6.QtWidgets import QWidget


class Avatar(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.activity = 'idle'
        self.phase = 0.0
        self.color = '#FFFFFF'
        self.variant = 'smile'
        self.gaze_x = self.gaze_y = 0.0
        self.word_energy = 0.0
        self.round_mouth = False
        self.mouth_opening = 0.0
        self.mouth_width = 12.0
        self.word_age = 10.0
        self.clock = QElapsedTimer()
        self.clock.start()
        self.timer = QTimer(self)
        self.timer.setInterval(33)
        self.timer.timeout.connect(self.advance)

    def configure(self, color, variant):
        self.color, self.variant = color, variant
        self.update()

    def set_activity(self, activity):
        if self.activity != activity:
            self.word_energy = 0.0
            self.word_age = 10.0
        self.activity = activity
        if self.isVisible():
            self.timer.start()
        self.update()

    def spoken_word(self, word, *positions):
        # Word boundaries come from the OS speech engine when supported.
        if self.activity == 'speaking':
            self.word_energy = 1.0
            self.word_age = 0.0
            self.round_mouth = any(c in str(word).lower() for c in 'оуұүөou')

    def advance(self):
        dt = min(0.1, max(0.001, self.clock.restart() / 1000))
        self.phase += dt * 3.33
        self.word_age += dt
        cursor = self.mapFromGlobal(QCursor.pos())
        dx = max(-1.0, min(1.0, (cursor.x() - self.width() / 2) / 180))
        dy = max(-1.0, min(1.0, (cursor.y() - self.height() / 2) / 180))
        self.gaze_x += (dx - self.gaze_x) * 0.12
        self.gaze_y += (dy - self.gaze_y) * 0.12
        self.word_energy *= math.exp(-dt * 4.5)
        # Follow speech word boundaries when available, with a gentle fallback
        # for Windows voices that do not emit them. This is not phoneme lip-sync.
        pulse = abs(math.sin(self.phase * 2.8) * math.cos(self.phase * 1.7))
        energy = self.word_energy if self.word_age < 1.1 else pulse * 0.7
        target = 1.1 + 7.4 * energy if self.activity == 'speaking' else 0.0
        blend = 1 - math.exp(-dt * 18)
        self.mouth_opening += (target - self.mouth_opening) * blend
        target_width = 8.5 if self.round_mouth and self.activity == 'speaking' else 12.5
        self.mouth_width += (target_width - self.mouth_width) * blend
        self.update()

    def showEvent(self, event):
        self.clock.restart()
        self.timer.start()
        super().showEvent(event)

    def hideEvent(self, event):
        self.timer.stop()
        super().hideEvent(event)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.scale(self.width() / 36, self.height() / 36)
        active = self.activity != 'idle'
        if self.activity == 'thinking':
            p.setBrush(Qt.NoBrush)
            p.setPen(QPen(QColor(133, 153, 185, 95), 1.1))
            p.drawArc(QRectF(0.9, 0.9, 34.2, 34.2), int(-self.phase * 70 * 16), 235 * 16)
        elif active:
            p.setBrush(Qt.NoBrush)
            p.setPen(QPen(QColor(133, 153, 185, int(65 + 35 * math.sin(self.phase))), 1.1))
            p.drawEllipse(QRectF(1.1, 1.1, 33.8, 33.8))
        breath = math.sin(self.phase * 0.45)
        p.translate(18, 18 + 0.45 * breath)
        p.rotate(3 * math.sin(self.phase * 0.65) if active else self.gaze_x * 2)
        squash = 0.02 * breath + (0.025 * math.sin(self.phase * 3) if self.activity == 'speaking' else 0)
        p.scale(1 + squash, 1 - squash)
        p.translate(-18, -18)
        gradient = QRadialGradient(11, 8, 32)
        gradient.setColorAt(0, QColor('#FFFFFF'))
        gradient.setColorAt(0.7, QColor(self.color))
        gradient.setColorAt(1, QColor('#D9DFE9'))
        p.setBrush(gradient)
        p.setPen(QPen(QColor(255, 255, 255, 235), 0.9))
        p.drawEllipse(QRectF(3, 3, 30, 30))
        ink = QColor('#7F8DA3')
        p.setPen(Qt.NoPen)
        p.setBrush(ink)
        if self.variant == 'circle':
            p.setBrush(Qt.NoBrush)
            p.setPen(QPen(ink, 1.6))
            p.drawEllipse(QRectF(11, 11, 14, 14))
            return
        if self.variant == 'spark':
            path = QPainterPath()
            path.moveTo(18, 9)
            for x, y in ((20, 16), (27, 18), (20, 20), (18, 27), (16, 20), (9, 18), (16, 16)):
                path.lineTo(x, y)
            path.closeSubpath()
            p.drawPath(path)
            return
        p.translate(self.gaze_x * 1.3, self.gaze_y * 0.65)
        cycle = self.phase % 19
        blink = max(math.exp(-((cycle - 14) / 0.24) ** 2), math.exp(-((cycle - 15.1) / 0.2) ** 2))
        eye_height = max(0.65, (4.2 if self.activity == 'listening' else 3.5) * (1 - blink))
        for x in (11.2, 22.0):
            p.drawRoundedRect(QRectF(x, 13.5 - eye_height / 2, 2.8, eye_height), 1.4, 1.4)
        if self.activity == 'thinking':
            p.setPen(QPen(ink, 1.5, Qt.SolidLine, Qt.RoundCap))
            p.drawLine(15, 23, 21, 22)
        elif self.activity == 'speaking':
            opening = max(1.1, self.mouth_opening)
            width = self.mouth_width
            p.drawRoundedRect(QRectF(18 - width / 2, 20, width, opening), width / 2, opening / 2)
            if opening > 2.2:
                p.setBrush(QColor('#FFFFFF'))
                p.drawRoundedRect(QRectF(18 - width / 2 + 2, 20.3, width - 4, 1.2), 0.6, 0.6)
            if opening > 5:
                p.setBrush(QColor('#BEC9DA'))
                p.drawEllipse(QRectF(15.5, 20 + opening - 2.4, 5, 1.8))
        else:
            smile = QPainterPath()
            smile.moveTo(11, 21)
            smile.cubicTo(14, 22.5, 22, 22.5, 25, 20.5)
            smile.cubicTo(24, 29, 13, 29, 11, 21)
            p.drawPath(smile)
            p.setBrush(QColor('#FFFFFF'))
            p.drawRoundedRect(QRectF(14, 21.8, 8, 1.4), 0.7, 0.7)
