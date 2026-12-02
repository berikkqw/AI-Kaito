"""GPU backdrop with its own rounded clip, behind Kaito's transparent Qt HWND.

Accent acrylic on the Qt HWND ignores its rounded window region. This small,
non-interactive composition host has no rectangular acrylic of its own: only
the clipped SpriteVisual paints blur. No screen capture or refresh timer.
"""
import ctypes
import sys
from ctypes import wintypes


def clip_geometry(width, height, radius):
    """Extend the rounded rectangle above the viewport for two bottom corners."""
    width, height = max(1., float(width)), max(1., float(height))
    radius = max(0., min(float(radius), width / 2, height))
    return (width, height), (width, height + radius), (0., -radius, 0.), (radius, radius)


class ClippedBackdrop:
    def __init__(self, window):
        if sys.platform != 'win32' or sys.getwindowsversion().build < 22000:
            raise OSError('Clipped host backdrop requires Windows 11')
        from winrt.windows.system import DispatcherQueue
        from winrt.windows.system.interop import create_dispatcher_queue_controller
        from winrt.windows.ui.composition import Compositor
        from winrt.windows.ui.composition.interop import create_desktop_window_target
        self.window = window
        self.queue = None
        self.hwnd = None
        self.mode = 0
        self.geometry = None
        self.closed = False
        self._visible = False
        self.brushes = {}
        self.user = ctypes.WinDLL('user32', use_last_error=True)
        self.dwm = ctypes.WinDLL('dwmapi', use_last_error=True)
        self.user.CreateWindowExW.argtypes = [wintypes.DWORD, wintypes.LPCWSTR,
            wintypes.LPCWSTR, wintypes.DWORD, ctypes.c_int, ctypes.c_int,
            ctypes.c_int, ctypes.c_int, wintypes.HWND, wintypes.HMENU,
            wintypes.HINSTANCE, ctypes.c_void_p]
        self.user.CreateWindowExW.restype = wintypes.HWND
        self.user.SetWindowPos.argtypes = [wintypes.HWND, wintypes.HWND,
            ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, wintypes.UINT]
        self.user.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
        self.user.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
        self.user.DestroyWindow.argtypes = [wintypes.HWND]
        self.user.IsIconic.argtypes = [wintypes.HWND]
        self.dwm.DwmSetWindowAttribute.argtypes = [wintypes.HWND, wintypes.DWORD,
            ctypes.c_void_p, wintypes.DWORD]
        try:
            if DispatcherQueue.get_for_current_thread() is None:
                self.queue = create_dispatcher_queue_controller()
            self.compositor = Compositor()
            # NOREDIRECTIONBITMAP | NOACTIVATE | TOOLWINDOW | TRANSPARENT | TOPMOST.
            # Deliberately not WS_EX_LAYERED, and not an owned popup above Qt.
            self.hwnd = self.user.CreateWindowExW(0x082000A8, 'STATIC',
                'Kaito glass backing', 0x80000000, 0, 0, 1, 1, None, None, None, None)
            if not self.hwnd:
                raise ctypes.WinError(ctypes.get_last_error())
            enabled = ctypes.c_int(1)
            if self.dwm.DwmSetWindowAttribute(self.hwnd, 17, ctypes.byref(enabled), 4) != 0:
                raise OSError('Host backdrop unavailable')
            self.target = create_desktop_window_target(self.compositor, self.hwnd)
            self.root = self.compositor.create_container_visual()
            self.root.clip = self.compositor.create_inset_clip()
            self.sprite = self.compositor.create_sprite_visual()
            self.shape = self.compositor.create_rounded_rectangle_geometry()
            self.clip = self.compositor.create_geometric_clip(self.shape)
            self.sprite.clip = self.clip
            self.root.children.insert_at_bottom(self.sprite)
            self.target.root = self.root
        except Exception:
            self.close()
            raise

    def set_mode(self, mode):
        if self.closed:
            raise OSError('Backdrop closed')
        if mode not in (0, 1, 2):
            raise ValueError('Invalid blur mode')
        if mode and mode not in self.brushes:
            from winrt.windows.ui.composition import CompositionEffectSourceParameter
            from .composition_effect import BlurEffect
            effect = BlurEffect(CompositionEffectSourceParameter('backdrop'),
                                8.0 if mode == 1 else 20.0)
            factory = effect.factory(self.compositor)
            brush = factory.create_brush()
            brush.set_source_parameter('backdrop', self.compositor.create_host_backdrop_brush())
            self.brushes[mode] = (effect, factory, brush)
        self.mode = mode
        if mode:
            self.sprite.brush = self.brushes[mode][2]
            # mask() updates the clip and reveals only after geometry is current.
        else:
            self.hide()

    def update(self, x, y, width, height, radius, dpr):
        if self.closed:
            return
        self.geometry = (x, y, width, height, radius, dpr)
        viewport, size, offset, corner = clip_geometry(width*dpr, height*dpr, radius*dpr)
        self.root.size = viewport
        self.sprite.size = size
        self.sprite.offset = offset
        self.shape.size = size
        self.shape.corner_radius = corner
        self.move()

    def move(self, *_):
        if self.closed or not self.hwnd:
            return
        if not self.mode or not self.geometry or not self.window.isVisible():
            self.hide()
            return
        rect = wintypes.RECT()
        front = int(self.window.winId())
        if self.user.IsIconic(front):
            self.hide()
            return
        if not self.user.GetWindowRect(front, ctypes.byref(rect)):
            self.hide()
            return
        x, y, width, height, _, dpr = self.geometry
        # Directly behind the real panel, without taking focus or mouse input.
        shown = self.user.SetWindowPos(self.hwnd, front, rect.left+round(x*dpr),
            rect.top+round(y*dpr), max(1,round(width*dpr)), max(1,round(height*dpr)), 0x50)
        self._visible = bool(shown)

    def hide(self):
        if self.hwnd and self._visible:
            self.user.ShowWindow(self.hwnd, 0)
            self._visible = False

    def close(self, *_):
        if self.closed:
            return
        self.closed = True
        self.hide()
        target = getattr(self, 'target', None)
        sprite = getattr(self, 'sprite', None)
        if target:
            target.root = None
        if sprite:
            sprite.brush = None
        for name in ('target', 'sprite', 'root', 'clip', 'shape'):
            obj = getattr(self, name, None)
            if obj:
                obj.close()
                setattr(self, name, None)
        # Release factories before their native effect-description callbacks.
        for effect, factory, brush in self.brushes.values():
            brush.close()
            factory.close()
        self.brushes.clear()
        compositor = getattr(self, 'compositor', None)
        if compositor:
            compositor.close()
            self.compositor = None
        if self.hwnd:
            self.user.DestroyWindow(self.hwnd)
            self.hwnd = None
        if self.queue:
            self.shutdown = self.queue.shutdown_queue_async()
            self.queue = None
            # A current-thread DispatcherQueue needs messages pumped to finish
            # shutdown before Python releases native callback objects.
            import time
            from PySide6.QtCore import QCoreApplication, QEventLoop
            deadline = time.monotonic() + .25
            while int(self.shutdown.status) == 0 and time.monotonic() < deadline:
                QCoreApplication.processEvents(QEventLoop.AllEvents, 10)
