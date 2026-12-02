"""Local, frozen screen selection. Only the chosen rectangle leaves this widget."""
from PySide6.QtCore import Qt, QRect, QPoint, Signal
from PySide6.QtGui import QPainter, QColor, QPen
from PySide6.QtWidgets import QWidget


class RegionPicker(QWidget):
    selected = Signal(object)
    cancelled = Signal()

    def __init__(self, screen, picture, language='kk'):
        super().__init__(None, Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.picture = picture
        self.origin = None
        self.selection = QRect()
        self.finished = False
        self.setGeometry(screen.geometry())
        self.setCursor(Qt.CrossCursor)
        self.setMouseTracking(True)
        self.setAttribute(Qt.WA_DeleteOnClose)
        self.hint = {'kk':'Қажетті аумақты белгілеңіз · Esc — бас тарту',
                     'ru':'Выделите нужную область · Esc — отмена',
                     'en':'Drag to select an area · Esc to cancel'}.get(language, '')

    def paintEvent(self, event):
        p = QPainter(self)
        p.drawPixmap(self.rect(), self.picture)
        p.fillRect(self.rect(), QColor(8, 12, 22, 145))
        if not self.selection.isEmpty():
            p.save();p.setClipRect(self.selection);p.drawPixmap(self.rect(), self.picture);p.restore()
            p.setPen(QPen(QColor('#8ac5ff'), 2));p.drawRect(self.selection.adjusted(0,0,-1,-1))
        p.setPen(Qt.white)
        p.drawText(QRect(16,16,self.width()-32,42), Qt.AlignHCenter | Qt.AlignVCenter, self.hint)

    def mousePressEvent(self, event):
        if event.button() == Qt.RightButton:self.close();return
        if event.button() == Qt.LeftButton:
            self.origin = event.position().toPoint();self.selection = QRect();self.update()

    def mouseMoveEvent(self, event):
        if self.origin is not None:
            end = event.position().toPoint()
            end = QPoint(max(0,min(self.width()-1,end.x())),max(0,min(self.height()-1,end.y())))
            # QRect.normalized() shifts inclusive edges for a reverse drag.
            first = QPoint(min(self.origin.x(),end.x()),min(self.origin.y(),end.y()))
            last = QPoint(max(self.origin.x(),end.x()),max(self.origin.y(),end.y()))
            self.selection = QRect(first,last).intersected(self.rect());self.update()

    def mouseReleaseEvent(self, event):
        if event.button() != Qt.LeftButton or self.origin is None:return
        self.mouseMoveEvent(event);self.origin = None
        r = self.selection
        if r.width()<8 or r.height()<8:self.selection=QRect();self.update();return
        self.finished = True
        self.selected.emit(dict(x=r.x()/self.width(),y=r.y()/self.height(),
                                width=r.width()/self.width(),height=r.height()/self.height(),operation='help'))
        self.close()

    def keyPressEvent(self,event):
        if event.key()==Qt.Key_Escape:self.close()
        else:super().keyPressEvent(event)

    def closeEvent(self,event):
        if not self.finished:self.cancelled.emit()
        self.picture = None
        super().closeEvent(event)
