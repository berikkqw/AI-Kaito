"""Fixed wake-phrase prefetch: fake synthesis, no playback or microphone."""
import asyncio
import threading
import wave

import numpy as np
import pytest

from doai.services.natural_voice import ACKNOWLEDGEMENTS, NaturalSpeech
from test_natural_voice import fake_backend, wait_until


def test_trim_only_long_padding_preserves_quiet_last_phoneme():
    from doai.services.natural_voice import trim_acknowledgement_tail
    rate = 16000
    tone = lambda duration, volume: np.sin(2 * np.pi * 220 * np.arange(int(duration * rate)) / rate).astype(np.float32) * volume
    speech = np.concatenate([tone(.5, .4), np.zeros(1600), tone(.2, .006)])
    padded = np.concatenate([speech, np.full(rate * 3, .001, dtype=np.float32)])
    trimmed = trim_acknowledgement_tail(padded, rate)
    assert .98 <= len(trimmed) / rate <= 1.02
    np.testing.assert_array_equal(trimmed[:len(speech)], speech)
    # Quiet utterances use their own relative threshold, not a loud-voice gate.
    quiet = padded * .001
    assert len(trim_acknowledgement_tail(quiet, rate)) == len(trimmed)
    short_pause = np.concatenate([speech, np.zeros(int(.3 * rate))])
    np.testing.assert_array_equal(trim_acknowledgement_tail(short_pause, rate), short_pause)


def test_prepared_audio_is_atomic_pcm_and_cancelled_decode_does_not_publish(tmp_path):
    from doai.services.natural_voice import prepare_acknowledgement_audio
    rate = 24000
    body = (np.sin(2 * np.pi * 180 * np.arange(rate // 2) / rate) * .2)
    source, target = tmp_path / 'source.wav', tmp_path / 'prepared.wav'
    with wave.open(str(source), 'wb') as writer:
        writer.setnchannels(1); writer.setsampwidth(2); writer.setframerate(rate)
        writer.writeframes((np.concatenate([body, np.zeros(rate * 2)]) * 32767).astype('<i2').tobytes())
    prepare_acknowledgement_audio(source, target, threading.Event())
    with wave.open(str(target), 'rb') as reader:
        assert reader.getnchannels() == 1 and reader.getsampwidth() == 2
        assert .69 <= reader.getnframes() / reader.getframerate() <= .73
    cancelled = threading.Event(); cancelled.set()
    unopened = tmp_path / 'cancelled.wav'
    with pytest.raises(InterruptedError):
        prepare_acknowledgement_audio(source, unopened, cancelled)
    assert not unopened.exists() and not list(tmp_path.glob('*.tmp'))


def test_cancellation_during_decode_never_publishes_prepared_audio(tmp_path, monkeypatch):
    import av
    from doai.services.natural_voice import prepare_acknowledgement_audio
    cancelled = threading.Event()

    class Container:
        def __enter__(self): return self
        def __exit__(self, *args): return False
        def decode(self, **kwargs):
            cancelled.set()
            yield None

    monkeypatch.setattr(av, 'open', lambda *args: Container())
    target = tmp_path / 'prepared.wav'
    with pytest.raises(InterruptedError):
        prepare_acknowledgement_audio(tmp_path / 'source.mp3', target, cancelled)
    assert not target.exists() and not list(tmp_path.glob('*.tmp'))


def test_existing_raw_ack_cache_is_prepared_without_redownload(qt_app, tmp_path, monkeypatch):
    requests = []

    async def save(text, voice, path):
        requests.append(text)
        path.write_bytes(b'audio' * 100)

    fake_backend(monkeypatch, save)
    speech = NaturalSpeech(tmp_path)
    raw = speech.phrase_path(ACKNOWLEDGEMENTS['kk'], 'kk-KZ-AigulNeural')
    raw.parent.mkdir(parents=True)
    raw.write_bytes(b'previously authorized audio' * 30)
    assert not speech.acknowledgement_ready('kk')
    speech.warm_acknowledgement('kk')
    wait_until(lambda: not speech._warmups)
    assert requests == [] and speech.acknowledgement_ready('kk')
    assert speech.prepared_phrase_path(ACKNOWLEDGEMENTS['kk'], 'kk-KZ-AigulNeural').name.endswith('-trim-v1.wav')
    speech.release()


def test_warm_ack_is_silent_and_ready_speak_has_no_worker_or_network(qt_app, tmp_path, monkeypatch):
    requests = []

    async def save(text, voice, path):
        requests.append((text, voice))
        path.write_bytes(b'audio' * 100)

    fake_backend(monkeypatch, save)
    speech = NaturalSpeech(tmp_path)
    phases, done, errors = [], [], []
    speech.phaseChanged.connect(phases.append)
    speech.done.connect(done.append)
    speech.failed.connect(errors.append)
    assert not speech.warm_acknowledgement('kk')
    wait_until(lambda: not speech._warmups)
    assert speech.acknowledgement_ready('kk')
    assert not speech.active and speech.player is None
    assert phases == done == errors == []
    assert speech.warm_acknowledgement('kk')
    speech.speak(ACKNOWLEDGEMENTS['kk'], 'kk')
    # This assertion is immediate: ready audio is queued without the 50 ms
    # generation worker poll or a fresh connection to the voice service.
    assert len(speech.queue) == 1 and not speech.generating and not speech._threads
    assert requests == [(ACKNOWLEDGEMENTS['kk'], 'kk-KZ-AigulNeural')]
    speech.release()


def test_prefetch_cannot_replace_or_finish_current_answer(qt_app, tmp_path, monkeypatch):
    requests = []

    async def save(text, voice, path):
        requests.append(text)
        path.write_bytes(b'audio' * 100)

    fake_backend(monkeypatch, save)
    speech = NaturalSpeech(tmp_path)
    done = []
    speech.done.connect(done.append)
    speech.speak('Private current answer.', 'en')
    wait_until(lambda: not speech.generating)
    identifier, queue, jobdir = speech.identifier, list(speech.queue), speech.jobdir
    speech.warm_acknowledgement('kk', 'male')
    wait_until(lambda: not speech._warmups)
    assert speech.identifier == identifier and speech.jobdir == jobdir
    assert speech.queue == queue and speech.active and done == []
    assert requests == ['Private current answer.', ACKNOWLEDGEMENTS['kk']]
    assert speech.acknowledgement_ready('kk', 'male')
    speech.release()


def test_repeated_calls_share_download_and_revocation_cancels_without_audio(qt_app, tmp_path, monkeypatch):
    started, cancelled = threading.Event(), threading.Event()
    requests = []

    async def save(text, voice, path):
        requests.append(text)
        path.write_bytes(b'incomplete')
        started.set()
        try:
            await asyncio.sleep(10)
        finally:
            cancelled.set()

    fake_backend(monkeypatch, save)
    speech = NaturalSpeech(tmp_path)
    for _ in range(5):
        assert not speech.warm_acknowledgement('ru', 'male')
    wait_until(started.is_set)
    speech.cancel_warmups()
    wait_until(cancelled.is_set)
    wait_until(lambda: not speech._warmups)
    assert requests == [ACKNOWLEDGEMENTS['ru']]
    assert not speech.acknowledgement_ready('ru', 'male')
    assert not list((tmp_path / 'natural-voice-phrases').iterdir())
    assert speech.player is None and not speech.active
    speech.release()


def test_playback_stop_is_independent_but_release_cancels_prefetch(qt_app, tmp_path, monkeypatch):
    started, cancelled = threading.Event(), threading.Event()

    async def save(text, voice, path):
        if text in ACKNOWLEDGEMENTS.values():
            started.set()
            try:
                await asyncio.sleep(10)
            finally:
                cancelled.set()
        else:
            path.write_bytes(b'audio' * 100)

    fake_backend(monkeypatch, save)
    speech = NaturalSpeech(tmp_path)
    speech.warm_acknowledgement('kk')
    wait_until(started.is_set)
    speech.speak('Synthetic answer.', 'en')
    wait_until(lambda: not speech.generating)
    speech.stop()
    assert not cancelled.is_set() and speech._warmups
    speech.release()
    wait_until(cancelled.is_set)
    wait_until(lambda: not speech._warmups)
    assert not speech.warm_acknowledgement('kk')


def test_failed_prefetch_is_silent_and_backed_off(qt_app, tmp_path, monkeypatch):
    requests = []

    async def save(text, voice, path):
        requests.append(text)
        raise RuntimeError('private service payload must not escape')

    fake_backend(monkeypatch, save)
    speech = NaturalSpeech(tmp_path)
    errors, done = [], []
    speech.failed.connect(errors.append)
    speech.done.connect(done.append)
    speech.warm_acknowledgement('en')
    wait_until(lambda: not speech._warmups)
    speech.warm_acknowledgement('en')
    assert requests == [ACKNOWLEDGEMENTS['en']]
    assert errors == done == [] and speech.last_error == ''
    assert not speech._warmups and not speech.acknowledgement_ready('en')
    speech.release()


def test_only_built_in_text_and_supported_voice_can_be_prefetched(qt_app, tmp_path, monkeypatch):
    requests = []

    async def save(text, voice, path):
        requests.append((text, voice))
        path.write_bytes(b'audio' * 100)

    fake_backend(monkeypatch, save)
    speech = NaturalSpeech(tmp_path)
    speech.warm_acknowledgement('ru_RU', 'male')
    speech.warm_acknowledgement('My private message', 'Private voice')
    wait_until(lambda: not speech._warmups)
    assert sorted(requests) == sorted([
        (ACKNOWLEDGEMENTS['ru'], 'ru-RU-DmitryNeural'),
        (ACKNOWLEDGEMENTS['kk'], 'kk-KZ-AigulNeural'),
    ])
    assert speech.acknowledgement_ready('ru-RU', 'male')
    assert speech.acknowledgement_ready('kk')
    speech.release()


def test_ordinary_answer_never_uses_fixed_phrase_trimming(qt_app, tmp_path, monkeypatch):
    async def save(text, voice, path):
        path.write_bytes(b'audio' * 100)

    fake_backend(monkeypatch, save)
    def forbidden(*args):
        raise AssertionError('Ordinary answers must not be trimmed')
    monkeypatch.setattr('doai.services.natural_voice.prepare_acknowledgement_audio', forbidden)
    speech = NaturalSpeech(tmp_path)
    speech.speak('A regular answer with its own pauses.', 'en')
    wait_until(lambda: not speech.generating)
    assert speech.active and len(speech.queue) == 1 and speech.queue[0].suffix == '.mp3'
    assert not (tmp_path / 'natural-voice-phrases').exists()
    speech.release()
