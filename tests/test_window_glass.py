import ctypes
from unittest.mock import Mock
import pytest
from doai.services import window_glass as glass


@pytest.fixture
def native(monkeypatch):
    api = Mock()
    api.valid.return_value = True
    api.composed.return_value = True
    api.accent.return_value = True
    api.backdrop.return_value = True
    monkeypatch.setattr(glass.sys, 'platform', 'win32')
    monkeypatch.setattr(glass, '_Native', lambda: api)
    monkeypatch.setattr(glass, '_transparency_enabled', lambda: True)
    return api


@pytest.mark.parametrize('mode', [0, 1, 2])
def test_supported_materials(native, mode):
    result = glass.apply_glass(321, mode)
    assert result['applied'] and result['mode'] == mode
    native.accent.assert_called_once_with(321, mode)
    native.backdrop.assert_called_once_with(321, False)


def test_failed_native_call_uses_acrylic_fallback_only(native):
    native.accent.return_value = False
    assert glass.apply_glass(321, 2)['backend'] == 'dwm'
    native.reset_mock()
    assert not glass.apply_glass(321, 1)['applied']
    native.backdrop.assert_called_once_with(321, False)


def test_disabled_transparency_clears_old_effect(native, monkeypatch):
    monkeypatch.setattr(glass, '_transparency_enabled', lambda: False)
    result = glass.apply_glass(321, 2)
    assert not result['applied'] and result['reason'] == 'transparency_disabled'
    native.accent.assert_called_once_with(321, 0)
    native.backdrop.assert_called_once_with(321, False)


def test_invalid_window_is_never_mutated(native):
    native.valid.return_value = False
    assert glass.apply_glass(321, 2)['reason'] == 'invalid_window'
    native.accent.assert_not_called()
    native.backdrop.assert_not_called()


@pytest.mark.parametrize('mode', [-1, 3, .5, True, '2', None])
def test_invalid_mode_never_calls_windows(native, mode):
    assert glass.apply_glass(321, mode)['reason'] == 'invalid_mode'
    native.valid.assert_not_called()


def test_missing_api_falls_back_to_opaque(monkeypatch):
    monkeypatch.setattr(glass.sys, 'platform', 'win32')
    monkeypatch.setattr(glass, '_Native', Mock(side_effect=OSError('unavailable')))
    assert not glass.apply_glass(321, 2)['applied']


def test_acrylic_is_translucent_and_disable_clears_tint():
    policies = []

    def composition(_hwnd, pointer):
        data = ctypes.cast(pointer, ctypes.POINTER(glass._CompositionData)).contents
        policy = ctypes.cast(data.data, ctypes.POINTER(glass._AccentPolicy)).contents
        policies.append((policy.state, policy.flags, policy.gradient))
        return 1

    api = glass._Native.__new__(glass._Native)
    api.composition = composition
    assert api.accent(321, 2)
    state, flags, color = policies[-1]
    assert state == 4 and flags == 0
    # A highly opaque white native tint defeats the UI transparency control.
    assert 0 < color >> 24 <= 32
    channels = [(color >> shift) & 255 for shift in (0, 8, 16)]
    assert max(channels) - min(channels) < 10
    assert api.accent(321, 0)
    assert policies[-1] == (0, 0, 0)
