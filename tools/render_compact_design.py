"""PNG design sheet using the actual Qt components, with no microphone/camera access."""
import os
import sys
from pathlib import Path
from time import monotonic

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / '.deps'), str(ROOT)]
os.environ['DOAI_DATA_DIR'] = str(ROOT / 'artifacts' / 'compact-preview-data')
from PySide6.QtCore import Qt, QRectF
from PySide6.QtGui import QColor, QFont, QImage, QPainter, QPen
from PySide6.QtWidgets import QApplication
from PySide6.QtTest import QTest
from doai.app import Window
from doai.ui.voice_panel import VoicePanel
from doai import database

app = QApplication([])
window = Window(app, integration=False)
window.config.name = 'Do AI'
window.config.language = 'kk'
window.apply_config()
window.modal_open = True
window.show()

def capture(name):
    QTest.qWait(480)
    picture = window.grab().toImage()
    picture.save(str(ROOT / 'artifacts' / (name + '.png')))
    return picture

window.collapse()
idle = capture('compact-idle')
window.pill.set_preview(True)
window.pill.compactness = 1.0
mini = capture('compact-mini')
window.pill.compactness = 0.0
window.pill.set_preview(False)
window.pill.set_listening(True)
window.card.set_content(VoicePanel('kk'), 300)
window.reveal(wide=False, mode='voice')
voice = capture('compact-voice')
window.pill.set_listening(False)
window.pill.set_speaking(True)
window.show_text('Бүгінгі жоспарыңыз дайын.\n\nАлдымен маңызды тапсырманы аяқтайық. Қалған істерді содан кейін реттейміз.', False)
talking = capture('compact-speaking')
window.pill.set_speaking(False)
if not database.list_tasks():
    database.create_task('Таныстырылымды дайындау', priority='high', duration='45', category='Негізгі жоба')
    database.create_task('Жаңа идеяларды жазу', duration='20')
window.show_organizer('planner')
deadline = monotonic() + 5
while window.busy and monotonic() < deadline:
    QTest.qWait(20)
planner = capture('compact-planner')

canvas = QImage(1600, 1300, QImage.Format_ARGB32_Premultiplied)
canvas.fill(QColor('#F4F5F7'))
p = QPainter(canvas)
p.setRenderHint(QPainter.Antialiasing)

def text(x, y, content, size=16, color='#7D8797', weight=QFont.Normal):
    p.setFont(QFont('Segoe UI', size, weight))
    p.setPen(QColor(color))
    p.drawText(x, y, content)

def tile(x, y, w, h):
    p.setPen(QPen(QColor('#FFFFFF'), 1))
    p.setBrush(QColor('#F9FAFB'))
    p.drawRoundedRect(QRectF(x, y, w, h), 28, 28)

def picture(image, x, y, maximum_width, maximum_height):
    scaled = image.scaled(maximum_width, maximum_height, Qt.KeepAspectRatio, Qt.SmoothTransformation)
    p.drawImage(x + (maximum_width - scaled.width()) // 2, y, scaled)

text(68, 83, 'Do AI', 36, '#3B4452', QFont.DemiBold)
text(70, 125, 'Камера астындағы ықшам көмекші', 18)
text(1210, 89, 'SILVER MOTION  /  0.4', 13, '#929BAB')

tile(60, 165, 466, 480)
tile(566, 165, 466, 480)
tile(1072, 165, 466, 480)
text(88, 210, '01  ·  Жақындағанда көрінеді', 16, '#596474')
text(594, 210, '02  ·  Дауысты тыңдайды', 16, '#596474')
text(1100, 210, '03  ·  Сөйлегенде жанданады', 16, '#596474')
p.setPen(Qt.NoPen)
p.setBrush(QColor('#D7DCE3'))
p.drawRoundedRect(QRectF(165, 248, 256, 4), 2, 2)
p.setBrush(QColor('#667181'))
p.drawEllipse(QRectF(287, 241, 12, 12))
picture(idle, 105, 282, 376, 120)
picture(mini, 105, 370, 376, 70)
text(108, 457, '84 × 36 px → 252 × 48', 19, '#697588', QFont.Light)
text(108, 500, 'Жоғары сүйреу → жасыру', 14)
text(108, 533, 'Тышқанды апару → көрсету', 14)
text(108, 566, 'Бір рет басу → ашу', 14)
picture(voice, 600, 246, 398, 358)
picture(talking, 1106, 246, 398, 358)

tile(60, 683, 1478, 550)
text(94, 734, '04  ·  Қажет кезде ғана кеңейеді', 19, '#596474')
picture(planner, 96, 763, 640, 435)
text(840, 855, 'Ашық сұр. Жұмсақ жарық.', 24, '#596474', QFont.Light)
text(842, 913, 'Ықшам жолақ және оқуға ыңғайлы панельдер.', 15)
text(842, 955, 'Дауысқа арналған толқындар мен тірі смайлик.', 15)
text(842, 997, 'Жұмсақ пайда болу және камера астына жасырылу.', 15)
text(842, 1084, 'Нақты қолданба компоненттерінен алынған көрініс.', 13, '#99A2AF')
p.end()
canvas.save(str(ROOT / 'artifacts' / 'DoAI-Silver-Motion.png'))
window.closing = True
window.dock.close()
window.pool.waitForDone(3000)
window.close()
print(ROOT / 'artifacts' / 'DoAI-Silver-Motion.png')
