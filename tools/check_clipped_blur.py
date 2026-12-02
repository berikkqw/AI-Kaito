"""Exercise real Windows Composition lifecycle in an isolated Kaito window."""
from pathlib import Path
import ctypes
source=Path('tools/check_material_ui.py').read_text(encoding='utf-8')
exec(compile(source.split('import time,ctypes')[0], 'tools/check_material_ui.py', 'exec'))
wait(1600)
assert b.glass_result['backend']=='clipped-composition', b.glass_result
back=b._backdrop
user=ctypes.WinDLL('user32')
user.IsWindowVisible.argtypes=[ctypes.c_void_p]
user.IsWindow.argtypes=[ctypes.c_void_p]
for radius in (8,16,24):
 b.config.panel_radius=radius;b.changed.emit();wait(900)
 assert back.shape.corner_radius.x==radius*w.devicePixelRatio()
 assert back.sprite.offset.y+back.shape.size.y==w.height()*w.devicePixelRatio()
 assert user.IsWindowVisible(back.hwnd)
b.surfaceAnimating(True)
assert not user.IsWindowVisible(back.hwnd)
b.surfaceAnimating(False);w.metaObject();b.mask(0,0,w.width(),w.height(),24);wait(500)
assert user.IsWindowVisible(back.hwnd)
b.config.glass_blur=0;b.apply_glass();wait(200)
assert not user.IsWindowVisible(back.hwnd)
b.config.glass_blur=1;b.apply_glass();b.mask(0,0,w.width(),w.height(),24);wait(500)
assert user.IsWindowVisible(back.hwnd)
w.hide();wait(100);assert not user.IsWindowVisible(back.hwnd)
handle=back.hwnd;back.close();assert not user.IsWindow(handle)
b.cancelled.set();b.spotify.close();b.pool.waitForDone(5000);e.deleteLater();app.processEvents()
print('Real clipped composition: radii 8/16/24, morph hide/show, blur off/on, host destruction PASS')
