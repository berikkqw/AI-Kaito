"""User-started webcam. Keep one frame in RAM; never record or upload it."""
import base64
import time
from PySide6.QtCore import QObject, Property, Signal, Slot, QByteArray, QBuffer, QIODevice, Qt
from PySide6.QtMultimedia import QCamera, QMediaCaptureSession, QMediaDevices, QVideoSink, QVideoFrame


class CameraService(QObject):
    changed = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.device = None
        self.session = QMediaCaptureSession(self)
        self.sink = QVideoSink(self)
        self.session.setVideoSink(self.sink)
        self.sink.videoFrameChanged.connect(self._frame)
        self.preview = None
        self.latest = QVideoFrame()
        self.frame_time = 0.0
        self.preview_time = 0.0
        self.requested = False
        self.error = ''
        self.selected = ''
        self.devices = QMediaDevices(self)
        self.devices.videoInputsChanged.connect(self._devices_changed)

    @Property('QVariantMap', notify=changed)
    def state(self):
        return dict(active=bool(self.device and self.device.isActive()), starting=self.requested,
                    error=self.error, selected=self.selected,
                    devices=[dict(id=bytes(d.id()).hex(), name=d.description()) for d in QMediaDevices.videoInputs()])

    def _devices_changed(self):
        if self.requested and self.selected not in {bytes(d.id()).hex() for d in QMediaDevices.videoInputs()}:
            self.stop(); self.error = 'camera_missing'
        self.changed.emit()

    @Slot(str)
    def start(self, identifier=''):
        self.stop(); self.error = ''
        inputs = QMediaDevices.videoInputs()
        chosen = next((d for d in inputs if bytes(d.id()).hex() == identifier), None)
        if chosen is None and not identifier:
            chosen = QMediaDevices.defaultVideoInput() if inputs else None
        if chosen is None:
            self.error = 'camera_missing'; self.changed.emit(); return
        self.selected = bytes(chosen.id()).hex()
        self.device = QCamera(chosen, self)
        formats = [f for f in chosen.videoFormats() if 320 <= f.resolution().width() <= 960 and f.maxFrameRate() <= 30]
        if formats:
            self.device.setCameraFormat(min(formats, key=lambda f:abs(f.resolution().width()-640)))
        self.device.activeChanged.connect(lambda *_:self.changed.emit())
        self.device.errorOccurred.connect(self._failed)
        self.session.setCamera(self.device)
        self.requested = True
        self.device.start(); self.changed.emit()

    def _failed(self, *_):
        self.stop(); self.error = 'camera_error'; self.changed.emit()

    @Slot()
    def stop(self):
        self.requested = False
        if self.device:
            device, self.device = self.device, None
            device.errorOccurred.disconnect(self._failed)
            device.stop(); self.session.setCamera(None); device.deleteLater()
        self.latest = QVideoFrame(); self.frame_time = 0
        self._show_frame(self.latest)
        self.changed.emit()

    @Slot(QObject)
    def attachPreview(self, sink):
        self.preview = sink
        self._show_frame(self.latest)

    def _show_frame(self, frame):
        if self.preview:
            try:self.preview.setVideoFrame(frame)
            except RuntimeError:self.preview = None

    def _frame(self, frame):
        if not self.requested or not frame.isValid():return
        self.latest = frame; self.frame_time = time.monotonic()
        if self.frame_time-self.preview_time >= 1/15:
            self.preview_time = self.frame_time; self._show_frame(frame)

    def snapshot(self):
        if not self.requested or not self.latest.isValid() or time.monotonic()-self.frame_time > 2:
            raise ValueError('camera_wait')
        image = self.latest.toImage()
        if image.isNull():raise ValueError('camera_error')
        image = image.scaled(960, 720, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        data = QByteArray(); buffer = QBuffer(data); buffer.open(QIODevice.WriteOnly)
        if not image.save(buffer, 'JPEG', 82):raise ValueError('camera_error')
        return dict(type='image', source=dict(type='base64', media_type='image/jpeg',
                                            data=base64.b64encode(bytes(data)).decode('ascii')))
