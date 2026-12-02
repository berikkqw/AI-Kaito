"""Render actual new panels with isolated sample data; no API or desktop capture."""
import os
import sys
from pathlib import Path
from time import monotonic

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / '.deps'), str(ROOT)]
os.environ['DOAI_DATA_DIR'] = str(ROOT / 'artifacts' / 'assistant-preview-data')
from PySide6.QtWidgets import QApplication
from PySide6.QtTest import QTest
from PySide6.QtCore import Qt
from PySide6.QtGui import QImage, QPainter
from doai.app import Window
from doai import database

app = QApplication([])
window = Window(app, integration=False)
window.config.name = 'Do AI'
window.config.language = 'kk'
window.apply_config()
if not database.list_tasks():
    database.create_task('Жобаның таныстырылымын дайындау', description='Негізгі мүмкіндіктерді көрсетіп, қорытындыны жазу.', priority='high', duration='60', category='Do AI')
    database.create_task('Жаңа идеяларды жазу', duration='20')
    database.remember_fact('Негізгі жоба', 'Do AI — Windows жүйесіне арналған жеке AI көмекші.')
images = []
for section in ('planner', 'memory', 'reminders'):
    window.show_organizer(section)
    deadline = monotonic() + 5
    while window.busy and monotonic() < deadline:
        QTest.qWait(20)
    QTest.qWait(250)
    images.append(window.grab().toImage())
window.organizer_action('edit_planner', database.list_tasks()[0])
QTest.qWait(250)
images.append(window.grab().toImage())
for index, image in enumerate(images):
    image.save(str(ROOT / 'artifacts' / f'assistant-panel-{index}.png'))
width = 760
canvas = QImage(1520, 1300, QImage.Format_ARGB32_Premultiplied)
canvas.fill(Qt.white)
painter = QPainter(canvas)
for index, image in enumerate(images):
    scaled = image.scaled(720, 620, Qt.KeepAspectRatio, Qt.SmoothTransformation)
    painter.drawImage((index % 2) * width + (width - scaled.width()) // 2, (index // 2) * 650 + 15, scaled)
painter.end()
canvas.save(str(ROOT / 'artifacts' / 'assistant-preview.png'))
window.closing = True
window.pool.waitForDone(3000)
window.close()
print(ROOT / 'artifacts' / 'assistant-preview.png')
