"""Render a silent animation preview from native Qt widgets, never the desktop."""
import os
import sys
from io import BytesIO
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / '.deps'), str(ROOT)]
os.environ['DOAI_DATA_DIR'] = str(ROOT / 'artifacts' / 'motion-preview-data')
os.environ['QT_QPA_PLATFORM'] = 'windows'
from PySide6.QtCore import Qt, QBuffer, QIODevice, QPoint
from PySide6.QtGui import QColor, QFont, QImage, QPainter
from PySide6.QtWidgets import QApplication
from PySide6.QtTest import QTest
from PIL import Image
from doai.app import Window
from doai.ui.voice_panel import VoicePanel

app = QApplication([])
w = Window(app, integration=False)
w.config.name = 'Do AI'
w.config.language = 'kk'
w.apply_config()
w.modal_open = True
w.collapse()
QTest.qWait(500)
w.pill.set_preview(True)
w.pill.compactness = 1.0
w.show()
frames = []
label = 'Камера астындағы шағын капсула'
for frame in range(170):
    if frame == 20:
        label = 'Бір басқанда жұмсақ ашылады'
        w.pill.set_preview(False)
        w.pill.expand()
    if frame == 45:
        label = 'Тыңдайды · көзін жыпылықтатады'
        w.pill.set_listening(True)
        w.card.set_content(VoicePanel('kk'), 346)
        w.reveal(wide=False, mode='voice')
    if frame == 95:
        label = 'Сөйлейді · аузы мен мимикасы қимылдайды'
        w.pill.set_listening(False)
        w.pill.set_speaking(True)
        w.show_text('Сәлем! Мен осындамын.\n\nБүгін нені бірге жасаймыз?', False)
    if 95 <= frame < 140 and frame % 7 == 0:
        w.pill.avatar.spoken_word('Сәлем' if frame % 2 else 'Оқу')
    if frame == 140:
        label = 'Қайтадан ықшамдалады'
        w.pill.set_speaking(False)
        w.collapse()
    if frame == 147:
        w.pill.set_preview(True)
        w.pill.morph.stop()
        w.pill.morph.setStartValue(0.0)
        w.pill.morph.setEndValue(1.0)
        w.pill.morph.start()
    QTest.qWait(50)
    canvas = QImage(800, 720, QImage.Format_ARGB32)
    canvas.fill(QColor('#F0F3F8'))
    p = QPainter(canvas)
    p.setRenderHint(QPainter.Antialiasing)
    p.setPen(QColor('#46546A'))
    p.setFont(QFont('Segoe UI', 24, QFont.DemiBold))
    p.drawText(44, 56, 'Do AI / Silver Motion')
    p.setFont(QFont('Segoe UI', 13))
    p.setPen(QColor('#8290A6'))
    p.drawText(44, 91, label)
    shot = w.grab().toImage()
    shot.setDevicePixelRatio(1)
    shot = shot.scaled(round(w.width() * 1.15), round(w.height() * 1.15), Qt.KeepAspectRatio, Qt.SmoothTransformation)
    p.drawImage((800 - shot.width()) // 2, 126, shot)
    p.setFont(QFont('Segoe UI', 10))
    p.drawText(44, 694, '64 × 30 → 252 × 48 px   ·   Native desktop animation   ·   0.7')
    p.end()
    buffer = QBuffer()
    buffer.open(QIODevice.WriteOnly)
    canvas.save(buffer, 'PNG')
    frames.append(Image.open(BytesIO(bytes(buffer.data()))).convert('RGB'))
output = ROOT / 'artifacts' / 'silver-07' / 'DoAI-Motion.gif'
output.parent.mkdir(parents=True, exist_ok=True)
frames[0].save(output, save_all=True, append_images=frames[1:], duration=50, loop=0, optimize=True)
w.closing = True
w.dock.close()
w.pool.waitForDone(3000)
w.close()
print(output)
