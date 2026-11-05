"""Opt-in clipboard collection. Qt clipboard access stays on the GUI thread."""
import hashlib
import uuid
from pathlib import Path
from PySide6.QtCore import QObject, Signal, QUrl, Qt
from PySide6.QtGui import QImage
from .. import platform_win


class ClipboardService(QObject):
    captured=Signal(object)
    def __init__(self,clipboard,cache:Path,enabled):
        super().__init__()
        self.clipboard=clipboard;self.cache=cache;self.enabled=enabled;self.last_hash='';self.own_change=False
        clipboard.dataChanged.connect(self.capture)

    def capture(self):
        if not self.enabled() or self.own_change or platform_win.clipboard_excluded():return
        mime=self.clipboard.mimeData()
        if mime is None:return
        if any(x in mime.formats() for x in ('application/x-keepassxc','application/x-password-manager')):return
        if mime.hasImage():
            image=self.clipboard.image().scaled(1024,1024,Qt.KeepAspectRatio,Qt.SmoothTransformation)
            if image.isNull():return
            digest=hashlib.sha256(bytes(image.constBits())).hexdigest()
            if digest==self.last_hash:return
            self.last_hash=digest
            self.captured.emit({'type':'image','image':image,'hash':digest,'pinned':False})
        elif mime.hasText():
            text=mime.text()[:100000]
            if not text:return
            digest=hashlib.sha256(text.encode()).hexdigest()
            if digest==self.last_hash:return
            self.last_hash=digest
            self.captured.emit({'type':'text','text':text,'hash':digest,'pinned':False})

    def prepare(self,item):
        item=dict(item)
        image=item.pop('image',None)
        if image is not None:
            self.cache.mkdir(parents=True,exist_ok=True)
            path=self.cache/(str(uuid.uuid4())+'.png')
            if not image.save(str(path),'PNG'):raise OSError('image_save_failed')
            item.update(path=str(path),url=QUrl.fromLocalFile(str(path)).toString(),text='')
        return item

    def copy(self,item):
        self.own_change=True
        try:
            if item['type']=='image':self.clipboard.setImage(QImage(item['path']))
            else:self.clipboard.setText(item['text'])
            self.last_hash=item['hash']
        finally:self.own_change=False
