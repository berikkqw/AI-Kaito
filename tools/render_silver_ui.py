"""Render only Do AI's own widgets with synthetic content for visual QA."""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / '.deps'), str(ROOT)]
os.environ['DOAI_DATA_DIR'] = str(ROOT / '.test-data' / 'silver-ui-preview')
os.environ['QT_QPA_PLATFORM'] = 'windows'

from PySide6.QtCore import Qt, QPoint
from PySide6.QtGui import QColor, QFont, QImage, QPainter
from PySide6.QtWidgets import QApplication
from PySide6.QtTest import QTest

from doai.app import Window
from doai.ui.voice_panel import VoicePanel
from doai.ui.organizer import Organizer

app = QApplication([])
app.setQuitOnLastWindowClosed(False)
w = Window(app, integration=False)
w.modal_open = True
w.config.name = 'Do AI'
w.config.language = 'kk'
w.config.theme = 'light'
w.apply_config()
w.collapse()
QTest.qWait(500)
w.show()
out = ROOT / 'artifacts' / 'silver-07'
out.mkdir(parents=True, exist_ok=True)


def shot(name):
    QTest.qWait(550)
    result = w.grab().toImage()
    result = result.scaled(w.width(), w.height(), Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
    result.setDevicePixelRatio(1)
    result.save(str(out / (name + '.png')))
    return result


try:
    w.show_menu()
    home = shot('home')
    w.card.set_content(VoicePanel('kk'), 346)
    w.pill.set_listening(True)
    w.reveal(wide=False, mode='voice')
    voice = shot('voice')
    w.pill.set_listening(False)
    # Verify all available localizations and both color themes render the new menu.
    for lang in ('kk', 'ru', 'en'):
        w.config.language = lang
        for theme in ('light', 'dark'):
            w.config.theme = theme
            w.apply_config()
            w.show_menu()
            shot('home-' + lang + '-' + theme)
    w.config.language = 'kk'
    w.config.theme = 'light'
    w.apply_config()
    w.collapse()
    QTest.qWait(300)
    w.pill.set_preview(True)
    w.pill.compactness = 1
    compact = shot('compact')
    w.pill.set_preview(False)
    w.pill.compactness = 0
    w.pill.set_speaking(True)
    w.pill.avatar.spoken_word('Сәлем')
    speaking = shot('speaking')

    canvas = QImage(1080, 720, QImage.Format_ARGB32)
    canvas.fill(QColor('#F0F2F5'))
    painter = QPainter(canvas)
    painter.setRenderHint(QPainter.Antialiasing)
    painter.setPen(QColor('#384350'))
    painter.setFont(QFont('Segoe UI', 25, QFont.DemiBold))
    painter.drawText(40, 52, 'Do AI · Silver 0.7')
    painter.setFont(QFont('Segoe UI', 12))
    painter.setPen(QColor('#778595'))
    painter.drawText(42, 84, 'Жаңа мәзір · жұмсақ қозғалыс · 64 × 30 шағын капсула')
    painter.drawImage(QPoint(28, 114), home)
    painter.drawImage(QPoint(690, 114), voice)
    painter.drawImage(QPoint(65, 603), compact)
    painter.drawImage(QPoint(470, 603), speaking)
    painter.drawText(90, 598, 'Камера астындағы режим')
    painter.drawText(490, 598, 'Сөйлейтін көмекші')
    painter.end()
    canvas.save(str(out / 'DoAI-Silver-07.png'))
    print(str(out / 'DoAI-Silver-07.png'), flush=True)
finally:
    w.closing = True
    w.dock.close()
    w.pool.waitForDone(5000)
    app.removeEventFilter(w)
    w.close()
