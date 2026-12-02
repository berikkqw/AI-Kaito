from types import SimpleNamespace
from unittest.mock import Mock
import pytest
from doai.services.clipped_backdrop import clip_geometry, ClippedBackdrop


@pytest.mark.parametrize('width,height,radius,scale', [
    (420,225,16,1), (420,225,24,1.25), (46,30,16,1.5), (244,44,24,2),
])
def test_blur_clip_matches_bottom_corners_at_each_dpi(width,height,radius,scale):
    viewport,size,offset,corner = clip_geometry(width*scale,height*scale,radius*scale)
    r = min(radius,width/2,height)*scale
    assert viewport == (width*scale,height*scale)
    # The rounded top lies above the viewport. Only the bottom curves remain;
    # the root inset clip cuts everything outside the native window bounds.
    assert offset[1] + size[1] == height*scale
    assert corner == (r,r)
    assert offset[1] == -r
    assert size[0] == width*scale


def test_disabling_hides_backdrop_without_rebuilding_factory():
    backing=ClippedBackdrop.__new__(ClippedBackdrop)
    backing.closed=False;backing.brushes={2:(Mock(),Mock(),Mock())}
    backing.sprite=Mock();backing.hide=Mock()
    backing.set_mode(2)
    assert backing.sprite.brush is backing.brushes[2][2]
    backing.set_mode(0)
    backing.hide.assert_called_once()
    assert len(backing.brushes)==1


def test_invisible_main_window_never_leaves_floating_blur():
    backing=ClippedBackdrop.__new__(ClippedBackdrop)
    backing.closed=False;backing.hwnd=44;backing.mode=2
    backing.geometry=(0,0,420,225,16,1.25)
    backing.window=Mock();backing.window.isVisible.return_value=False
    backing.hide=Mock();backing.user=Mock()
    backing.move()
    backing.hide.assert_called_once()
    backing.user.SetWindowPos.assert_not_called()
