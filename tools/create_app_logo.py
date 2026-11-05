"""Render the monochrome Do AI vector mark and Windows multi-size icon."""
import os,sys
from pathlib import Path
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
sys.path[:0]=['.deps','.']
from PySide6.QtGui import QGuiApplication,QPainter,QPainterPath,QFont,QColor,QPen,QImage,QFontDatabase
from PySide6.QtCore import QRectF,QSize
from PySide6.QtSvg import QSvgGenerator
from PIL import Image

def draw(p):
    p.setRenderHint(QPainter.Antialiasing)
    p.setBrush(QColor('#000000'));p.setPen(QPen(QColor('#FFFFFF'),6))
    p.drawEllipse(QRectF(18,18,476,476))
    p.setPen(QPen(QColor('#FFFFFF'),1));p.setBrush(QColor('#FFFFFF'))
    for word,size,baseline in [('Do',168,247),('AI',155,397)]:
        font=QFont(FONT_FAMILY);font.setPixelSize(size);font.setWeight(QFont.Bold)
        path=QPainterPath();path.addText(0,0,font,word)
        box=path.boundingRect();path.translate(256-box.center().x(),baseline)
        p.drawPath(path)

if __name__=='__main__':
    app=QGuiApplication([])
    font_id=QFontDatabase.addApplicationFont('C:/Windows/Fonts/segoeuib.ttf')
    assert font_id>=0,'Segoe UI Bold font unavailable'
    FONT_FAMILY=QFontDatabase.applicationFontFamilies(font_id)[0]
    dest=Path('doai/ui/icons');dest.mkdir(parents=True,exist_ok=True)
    svg=QSvgGenerator();svg.setFileName(str(dest/'doai-monochrome.svg'));svg.setSize(QSize(512,512));svg.setViewBox(QRectF(0,0,512,512))
    p=QPainter(svg);draw(p);p.end()
    canvas=QImage(512,512,QImage.Format_ARGB32);canvas.fill(0)
    p=QPainter(canvas);draw(p);p.end();canvas.save(str(dest/'doai-monochrome.png'))
    with Image.open(dest/'doai-monochrome.png') as image:
        image.save(dest/'doai-monochrome.ico',format='ICO',sizes=[(s,s) for s in [16,20,24,32,40,48,64,96,128,256]])
    print('Created SVG, PNG and 10-size ICO')
