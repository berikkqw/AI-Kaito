"""Direct2D Gaussian blur description (IGraphicsEffectD2D1Interop ABI).

The effect graph is compiled once, not evaluated in Python per frame. Keep
this owner alive until its factory and brushes are released. The ABI is the
Windows SDK graphics.effects.interop contract; properties are standard
deviation, balanced optimization, and hard border sampling.
"""
import ctypes as C
from uuid import UUID
from winrt.runtime.interop import as_interface, wrap_interface
from winrt.system import box_single, box_uint32
from winrt.windows.graphics.effects import IGraphicsEffectSource
from winrt.windows.foundation import IPropertyValue
P = C.c_void_p
U = C.c_uint32
H = C.c_long
PP = C.POINTER(P)
getptr = C.pythonapi.PyCapsule_GetPointer
getptr.argtypes = [C.py_object, C.c_char_p]
getptr.restype = P
newcap = C.pythonapi.PyCapsule_New
newcap.argtypes = [P, C.c_char_p, P]
newcap.restype = C.py_object

def ptr(obj, iid):
    return getptr(as_interface(obj, iid), b'winrt.interface')

def addref(p):
    return C.WINFUNCTYPE(U, P)(C.cast(p, C.POINTER(C.POINTER(P))).contents[1])(p)

class BlurEffect:

    def __init__(self, source, amount):
        self.source = source
        self.values = [box_single(amount), box_uint32(1), box_uint32(1)]
        self.refs = 1
        self.callbacks = []

        def fn(restype, args, call):
            f = C.WINFUNCTYPE(restype, P, *args)(call)
            self.callbacks.append(f)
            return C.cast(f, P).value

        def qi(this, iid, out):
            key = UUID(bytes_le=C.string_at(iid, 16))
            out[0] = None
            if key == UUID('2fc57384-a068-44d7-a331-30982fcf7177'):
                out[0] = C.addressof(self.native)
            elif key in [UUID(x) for x in ('00000000-0000-0000-c000-000000000046', 'af86e2e0-b12d-4c6a-9c5a-d7aa65101e90', 'cb51c0ce-8fe6-4636-b202-861faa07d8f3', '2d8f9ddc-4339-4eb9-9216-f9deb75658a2', '94ea2b94-e9cc-49e0-c0ff-ee64ca8f5b90')]:
                out[0] = C.addressof(self.effect)
            else:
                return -2147467262
            self.refs += 1
            return 0

        def ref(this):
            self.refs += 1
            return self.refs

        def unref(this):
            self.refs -= 1
            return self.refs
        unknown = [fn(H, [P, PP], qi), fn(U, [], ref), fn(U, [], unref)]

        def iids(this, n, out):
            n[0] = 0
            out[0] = None
            return 0

        def string(this, out):
            out[0] = None
            return 0

        def trust(this, out):
            out[0] = 0
            return 0
        v = unknown + [fn(H, [C.POINTER(U), PP], iids), fn(H, [PP], string), fn(H, [C.POINTER(H)], trust), fn(H, [PP], string), fn(H, [P], lambda *_: 0)]
        self.ev = (P * len(v))(*v)
        self.effect = P(C.addressof(self.ev))

        def effectid(this, out):
            C.memmove(out, UUID('1feb6d69-2fe6-4ac9-8c58-1d7f93e7a6a5').bytes_le, 16)
            return 0

        def count(this, out):
            out[0] = 3
            return 0

        def prop(this, index, out):
            out[0] = None
            if index >= 3:
                return -2147024809
            p = ptr(self.values[index], IPropertyValue)
            addref(p)
            out[0] = p
            return 0

        def src(this, index, out):
            out[0] = None
            if index:
                return -2147024809
            p = ptr(self.source, IGraphicsEffectSource)
            addref(p)
            out[0] = p
            return 0

        def srccount(this, out):
            out[0] = 1
            return 0
        v = unknown + [fn(H, [P], effectid), fn(H, [P, C.POINTER(U), C.POINTER(U)], lambda *_: -2147024809), fn(H, [C.POINTER(U)], count), fn(H, [U, PP], prop), fn(H, [U, PP], src), fn(H, [C.POINTER(U)], srccount)]
        self.nv = (P * len(v))(*v)
        self.native = P(C.addressof(self.nv))

    def factory(self, compositor):
        from winrt.windows.ui.composition import CompositionEffectFactory
        capsule = as_interface(compositor, UUID('b403ca50-7f8c-4e83-985f-cc45060036d8'))
        cp = getptr(capsule, b'winrt.interface')
        out = P()
        # ICompositor::CreateEffectFactory, slot 11 in the WinRT SDK interface.
        # A raw call is needed for the native-only D2D effect descriptor. The
        # resulting standard WinRT factory is immediately projected normally.
        method = C.cast(cp, C.POINTER(C.POINTER(P))).contents[11]
        hr = C.WINFUNCTYPE(H, P, P, PP)(method)(cp, C.addressof(self.effect), C.byref(out))
        if hr < 0:
            raise OSError('CreateEffectFactory failed ' + hex(hr & 4294967295))
        try:
            return wrap_interface(newcap(out.value, b'winrt.interface', None), CompositionEffectFactory)
        finally:
            C.WINFUNCTYPE(U, P)(C.cast(out, C.POINTER(C.POINTER(P))).contents[2])(out)
