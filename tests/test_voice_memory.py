"""Recognition weights have a bounded lifetime without evicting active work."""
from threading import Event, Thread
from unittest.mock import Mock

import pytest
from doai import local_voice as voice


@pytest.fixture
def cache(monkeypatch):
    monkeypatch.setattr(voice, '_models', {})
    monkeypatch.setattr(voice, '_last_used', {})
    monkeypatch.setattr(voice, '_prepared', set())
    monkeypatch.setattr(voice, '_model', None)
    monkeypatch.setattr(voice, '_cache_timer', None)
    monkeypatch.setattr(voice, '_wake_key', lambda: ('base', 'cpu'))
    monkeypatch.setattr(voice, 'Timer', Mock())
    return voice


def test_expiry_keeps_wake_and_recent_verifier(cache, monkeypatch):
    monkeypatch.setattr(voice.time, 'monotonic', lambda: 100)
    base, small, old_gpu = Mock(), Mock(), Mock()
    cache._models.update({('base','cpu'):base, ('small','cpu'):small, ('small','cuda'):old_gpu})
    cache._last_used.update({('base','cpu'):0, ('small','cpu'):80, ('small','cuda'):0})
    cache._prepared.add(id(old_gpu))
    cache._model = old_gpu
    cache._expire_models()
    assert set(cache._models) == {('base','cpu'), ('small','cpu')}
    base.release.assert_not_called()
    small.release.assert_not_called()
    old_gpu.release.assert_called_once()
    assert cache._model is None and id(old_gpu) not in cache._prepared
    assert cache.Timer.call_args.args[0] == 25


def test_secondary_is_really_released_and_next_use_reloads(cache, monkeypatch):
    from doai.services import jarvis_speech, speech_acceleration
    monkeypatch.setattr(speech_acceleration, 'device', lambda:'cpu')
    monkeypatch.setattr(cache, 'model_directory', lambda fast=False:'base' if fast else 'small')
    load = Mock(side_effect=[Mock(), Mock()])
    monkeypatch.setattr(jarvis_speech, 'load_model', load)
    first = cache._whisper_model(False)
    cache._last_used[('small','cpu')] = 0
    cache._expire_models()
    first.release.assert_called_once()
    assert cache._whisper_model(False) is not first
    assert load.call_count == 2


def test_disable_waits_for_active_decode_and_clears_alias(cache):
    model = Mock()
    cache._models[('base','cpu')] = model
    cache._model = model
    finished = Event()
    with cache._lock:
        thread = Thread(target=lambda:(cache.release_models(), finished.set()))
        thread.start()
        assert not finished.wait(.05)
        model.release.assert_not_called()
    thread.join(2)
    assert finished.is_set() and not cache._models and cache._model is None
    model.release.assert_called_once()


def test_backend_release_removes_native_wrapper():
    from doai.services.jarvis_speech import LocalWhisper
    import weakref
    backend = LocalWhisper('unused')
    backend._model = Mock()
    reference = weakref.ref(backend._model)
    backend.release()
    assert backend._model is None and reference() is None
