"""Top-centre desktop docking. The physical webcam is never accessed."""
from PySide6.QtCore import QObject, QPoint, QRect, QPropertyAnimation, QParallelAnimationGroup, QEasingCurve, QTimer, Qt
from PySide6.QtGui import QCursor


class CameraDock(QObject):
    def __init__(self, window):
        super().__init__(window)
        self.window = window
        self.state = 'open'
        self.screen_name = window.config.position.get('screen', '')
        self.animation = None
        self.away_ticks = 0
        self.timer = QTimer(self)
        self.timer.setInterval(100)
        self.timer.timeout.connect(self.poll)

    def screen(self):
        return next((s for s in self.window.app.screens() if s.name() == self.screen_name), self.window.app.primaryScreen())

    def zone(self):
        area = self.screen().geometry()
        return QRect(area.center().x() - 54, area.top(), 108, 20)

    def anchor(self, hidden=False):
        area = self.screen().geometry()
        return QPoint(area.center().x() - self.window.width() // 2, area.top() - self.window.height() - 8 if hidden else area.top() + 1)

    def stop_animation(self):
        if self.animation:
            self.animation.stop()
            self.animation.deleteLater()
            self.animation = None

    def animate(self, target, completed, compact=True):
        self.stop_animation()
        self.window.pill.morph.stop()
        self.animation = QParallelAnimationGroup(self)
        slide = QPropertyAnimation(self.window, b'pos')
        slide.setDuration(440)
        slide.setStartValue(self.window.pos())
        slide.setEndValue(target)
        slide.setEasingCurve(QEasingCurve.OutQuint if self.state == 'peeking' else QEasingCurve.InOutCubic)
        shape = QPropertyAnimation(self.window.pill, b'compactness')
        shape.setDuration(360)
        shape.setStartValue(self.window.pill.compactness)
        shape.setEndValue(1.0 if compact else 0.0)
        shape.setEasingCurve(QEasingCurve.InOutCubic)
        self.animation.addAnimation(slide)
        self.animation.addAnimation(shape)
        self.animation.finished.connect(completed)
        self.animation.start()

    def near_camera(self, point):
        screen = self.window.app.screenAt(point) or self.screen()
        area = screen.geometry()
        return abs(point.x() - area.center().x()) <= 150 and area.top() <= point.y() <= area.top() + 38

    def finish_drag(self):
        point = QCursor.pos()
        if self.near_camera(point):
            self.screen_name = (self.window.app.screenAt(point) or self.screen()).name()
            self.dock()
        else:
            self.window.save_position()

    def persist(self, docked):
        self.window.config.camera_docked = docked
        if docked:
            self.window.config.position = {'screen': self.screen_name, 'x': 0.5, 'y': 0.0}
        self.window.persist_preferences()

    def dock(self):
        if self.window.closing:
            return
        self.stop_animation()
        self.state = 'open'
        self.window.collapse()
        if hasattr(self.window, 'animation'):
            self.window.animation.stop()
        self.window.finish_collapse()
        self.state = 'docking'
        self.window.pill.set_preview(True)
        self.window.setAttribute(Qt.WA_ShowWithoutActivating, True)
        self.window.show()
        self.persist(True)
        self.animate(self.anchor(True), self.hidden)
        self.timer.start()

    def hidden(self):
        self.state = 'hidden'
        self.window.hide()
        self.away_ticks = 0

    def peek(self):
        if self.state != 'hidden':
            return
        self.state = 'peeking'
        self.window.move(self.anchor(True))
        self.window.setAttribute(Qt.WA_ShowWithoutActivating, True)
        self.window.show()
        self.window.raise_()
        self.animate(self.anchor(), lambda: setattr(self, 'state', 'peek'))

    def retract(self):
        if self.state not in {'peek', 'peeking'}:
            return
        self.state = 'retracting'
        self.animate(self.anchor(True), self.hidden)

    def poll(self):
        if self.window.closing:
            self.timer.stop()
            return
        point = QCursor.pos()
        if self.state == 'hidden' and self.zone().contains(point):
            self.peek()
        elif self.state in {'peek', 'peeking'}:
            # The invisible expanded window is wider than the compact capsule.
            # Hover tracking must follow the visible pill, not that empty area.
            pill = self.window.pill
            visible = QRect(pill.mapToGlobal(QPoint(0, 0)), pill.size())
            inside = self.zone().contains(point) or visible.adjusted(-12, -16, 12, 10).contains(point)
            self.away_ticks = 0 if inside else self.away_ticks + 1
            if self.away_ticks >= 6 and self.window.pill._drag is None:
                self.retract()

    def restore(self):
        if self.state == 'open':
            return
        self.stop_animation()
        self.timer.stop()
        self.state = 'open'
        self.window.pill.set_preview(False)
        self.window.pill.expand()
        self.window.setAttribute(Qt.WA_ShowWithoutActivating, False)
        self.window.move(self.anchor())
        self.window.show()
        self.persist(False)

    def open_clicked(self):
        if self.state != 'open':
            self.restore()
            self.window.activate()

    def close(self):
        self.timer.stop()
        self.stop_animation()
        self.window.pill.morph.stop()
