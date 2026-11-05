"""Visible, opt-in desktop context. Latest frame stays in RAM; no background AI uploads."""
import base64
import re
import time
from PySide6.QtCore import QObject,Signal,QTimer,QByteArray,QBuffer,QIODevice,Qt
from PySide6.QtGui import QImage


def screen_question(text):
    value=str(text).casefold()
    return bool(re.search(r'экран|на экране|on (?:my |the )?screen|this error|мына қате|не ошибка|қандай қате|что за ошиб|не істеп (?:жатырмын|отырмын)',value))


class ScreenMonitor(QObject):
    changed=Signal()
    def __init__(self,screen_getter,parent=None):
        super().__init__(parent);self.screen_getter=screen_getter
        self.enabled=False;self.image=QImage();self.updated=0.;self.error='';self.interval=3000
        self.timer=QTimer(self);self.timer.setInterval(self.interval);self.timer.timeout.connect(self.capture)

    def start(self,consent=False):
        if consent is not True:return False
        self.enabled=True;self.error='';self.timer.start();self.capture();self.changed.emit();return True

    def stop(self):
        self.timer.stop();self.enabled=False;self.image=QImage();self.updated=0.;self.error='';self.changed.emit()

    def capture(self):
        if not self.enabled:return
        try:
            screen=self.screen_getter()
            if screen is None:raise ValueError('screen_unavailable')
            picture=screen.grabWindow(0)
            if picture.isNull():raise ValueError('screen_unavailable')
            self.image=picture.toImage().scaled(1600,1000,Qt.KeepAspectRatio,Qt.SmoothTransformation)
            self.updated=time.time();self.error=''
        except Exception:
            self.image=QImage();self.updated=0.;self.error='screen_unavailable'
        self.changed.emit()

    def snapshot(self):
        return dict(enabled=self.enabled,hasFrame=not self.image.isNull(),updated=self.updated,error=self.error,localOnly=True)

    def attachment(self):
        if not self.enabled or self.image.isNull() or time.time()-self.updated>12:raise ValueError('screen_unavailable')
        raw=QByteArray();buffer=QBuffer(raw);buffer.open(QIODevice.WriteOnly)
        if not self.image.save(buffer,'PNG'):raise ValueError('screen_unavailable')
        buffer.close()
        return dict(type='image',source=dict(type='base64',media_type='image/png',data=base64.b64encode(bytes(raw)).decode('ascii')))
