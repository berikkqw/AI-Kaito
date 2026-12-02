"""Native Windows backdrop for Kaito's own window; no screen capture.

Modes are real material choices, not a Gaussian-radius slider: 0 clear,
1 blur-behind, 2 acrylic frost. Windows owns the blur kernel. An accepted
native call is reported as ``applied``; it is not a visual-quality assertion.

Accent backdrops cover the complete HWND even when QWindow.setMask has set a
smaller native window region. The caller must size the HWND to the visible
panel; a large transparent host window would blur the desktop outside it.
"""
import ctypes
import sys


def clip_window(hwnd, points):
    """Apply a visual HWND region too: QWindow's mask can be input-only.

    Points are physical pixels. Windows takes ownership only on success.
    This clips the Qt surface and input, not Windows accent acrylic. Desktop
    blur is clipped separately by ClippedBackdrop's CompositionGeometricClip.
    """
    if sys.platform != 'win32' or len(points) < 3:return False
    from ctypes import wintypes
    try:
        user = ctypes.WinDLL('user32', use_last_error=True)
        gdi = ctypes.WinDLL('gdi32', use_last_error=True)
        gdi.CreatePolygonRgn.argtypes = [ctypes.POINTER(wintypes.POINT), ctypes.c_int, ctypes.c_int]
        gdi.CreatePolygonRgn.restype = ctypes.c_void_p
        user.SetWindowRgn.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int]
        user.SetWindowRgn.restype = ctypes.c_int
        gdi.DeleteObject.argtypes = [ctypes.c_void_p]
        polygon = (wintypes.POINT * len(points))(*[wintypes.POINT(x,y) for x,y in points])
        region = gdi.CreatePolygonRgn(polygon, len(points), 1)
        if not region:return False
        if user.SetWindowRgn(int(hwnd), region, True):return True
        gdi.DeleteObject(region)
    except (OSError, ValueError, TypeError):pass
    return False


# ABGR, 9% neutral tint. The material supplies the frost; an opaque white tint
# would wash out the desktop even with a fully transparent Qt surface.
_ACRYLIC_TINT = 0x18F4F2EF


class _AccentPolicy(ctypes.Structure):
    _fields_ = [('state', ctypes.c_int), ('flags', ctypes.c_uint),
                ('gradient', ctypes.c_uint), ('animation', ctypes.c_int)]


class _CompositionData(ctypes.Structure):
    _fields_ = [('attribute', ctypes.c_int), ('data', ctypes.c_void_p),
                ('size', ctypes.c_size_t)]


def _transparency_enabled():
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                r'Software\Microsoft\Windows\CurrentVersion\Themes\Personalize') as key:
            return bool(winreg.QueryValueEx(key, 'EnableTransparency')[0])
    except OSError:
        # A missing user override leaves the compositor's default in control.
        return True


class _Native:
    def __init__(self):
        self.user = ctypes.WinDLL('user32', use_last_error=True)
        self.dwm = ctypes.WinDLL('dwmapi', use_last_error=True)
        self.user.IsWindow.argtypes = [ctypes.c_void_p]
        self.user.IsWindow.restype = ctypes.c_int
        self.dwm.DwmIsCompositionEnabled.argtypes = [ctypes.POINTER(ctypes.c_int)]
        self.dwm.DwmIsCompositionEnabled.restype = ctypes.c_long
        self.dwm.DwmSetWindowAttribute.argtypes = [ctypes.c_void_p, ctypes.c_uint,
                                                  ctypes.c_void_p, ctypes.c_uint]
        self.dwm.DwmSetWindowAttribute.restype = ctypes.c_long
        self.composition = getattr(self.user, 'SetWindowCompositionAttribute', None)
        if self.composition:
            self.composition.argtypes = [ctypes.c_void_p, ctypes.POINTER(_CompositionData)]
            self.composition.restype = ctypes.c_int

    def valid(self, hwnd):
        return bool(self.user.IsWindow(hwnd))

    def composed(self):
        enabled = ctypes.c_int()
        return self.dwm.DwmIsCompositionEnabled(ctypes.byref(enabled)) == 0 and bool(enabled.value)

    def accent(self, hwnd, mode):
        if not self.composition:
            return False
        # ACCENT_DISABLED / ACCENT_ENABLE_BLURBEHIND / ACCENT_ENABLE_ACRYLICBLURBEHIND.
        # No accent border flags: the Qt surface owns its one rounded outline.
        policy = _AccentPolicy((0, 3, 4)[mode], 0, _ACRYLIC_TINT if mode == 2 else 0, 0)
        data = _CompositionData(19, ctypes.cast(ctypes.pointer(policy), ctypes.c_void_p),
                                ctypes.sizeof(policy))
        return bool(self.composition(hwnd, ctypes.byref(data)))

    def backdrop(self, hwnd, enabled):
        # Windows 11 22H2 official Desktop Acrylic fallback. Older builds reject it.
        value = ctypes.c_int(3 if enabled else 1)  # DWMSBT_TRANSIENTWINDOW / NONE
        return self.dwm.DwmSetWindowAttribute(hwnd, 38, ctypes.byref(value),
                                              ctypes.sizeof(value)) == 0


def apply_glass(hwnd, mode=2):
    """Apply a material to a caller-owned HWND on the GUI thread.

    Call on bind/theme changes, not every animation frame. A false ``applied``
    result asks the caller to use an opaque light surface. No registry writes,
    frame-style changes, remote data, screenshots or capture threads are used.
    """
    result = dict(applied=False, mode=0, backend='', reason='unsupported')
    if type(mode) is not int or mode not in (0, 1, 2):
        return dict(result, reason='invalid_mode')
    if sys.platform != 'win32':
        return result
    try:
        hwnd = int(hwnd)
        api = _Native()
        if hwnd <= 0 or not api.valid(hwnd):
            return dict(result, reason='invalid_window')
        # Clear both APIs when disabling or when a user has disabled transparency.
        # This also prevents stale acrylic surviving a switch to dark/light mode.
        allowed = mode == 0 or (_transparency_enabled() and api.composed())
        backdrop_cleared = api.backdrop(hwnd, False)
        if mode == 0 or not allowed:
            cleared = api.accent(hwnd, 0)
            return dict(result, applied=(cleared or backdrop_cleared) if mode == 0 else False,
                        backend='accent' if cleared else 'dwm' if backdrop_cleared else '',
                        reason='' if mode == 0 and (cleared or backdrop_cleared) else 'transparency_disabled' if not allowed else 'unsupported')
        if api.accent(hwnd, mode):
            return dict(result, applied=True, mode=mode, backend='accent', reason='')
        # DWM exposes only the acrylic material, so don't pretend it is mode 1.
        api.accent(hwnd, 0)
        if mode == 2 and api.backdrop(hwnd, True):
            return dict(result, applied=True, mode=2, backend='dwm', reason='')
        return result
    except (OSError, AttributeError, TypeError, ValueError, OverflowError):
        return result
