import asyncio
from array import array
from pathlib import Path
import sys
import threading
import time
from types import SimpleNamespace

from PySide6.QtTest import QTest

from doai.services.natural_voice import NaturalSpeech, pcm_level, speech_chunks, voice_for


def wait_until(predicate, timeout=2000):
    deadline = time.monotonic() + timeout / 1000
    while not predicate() and time.monotonic() < deadline:
        QTest.qWait(10)
        time.sleep(.005)
    assert predicate()


def test_native_language_voices_and_sentence_integrity():
    assert voice_for('kk-KZ') == 'kk-KZ-AigulNeural'
    assert voice_for('ru', 'male') == 'ru-RU-DmitryNeural'
    assert voice_for('en_US') == 'en-US-AriaNeural'
    text = 'Сәлем! Қалың қалай? ' + ' '.join(['қазақша'] * 140)
    chunks = speech_chunks(text)
    assert chunks[0] == 'Сәлем!' and max(map(len, chunks)) <= 300
    assert ' '.join(chunks) == text
    assert speech_chunks('   ') == []


def test_meter_handles_silence_loud_audio_and_invalid_floats():
    assert pcm_level(array('h', [0] * 100), 'Int16') == 0
    assert pcm_level(bytes([128] * 100), 'UInt8') == 0
    low = pcm_level(array('h', [2000, -2000] * 100), 'Int16')
    high = pcm_level(array('h', [14000, -14000] * 100), 'Int16')
    assert 0 < low < high <= 1
    assert pcm_level(array('f', [float('nan'), float('inf')]), 'Float') == 0
    assert pcm_level(b'123', 'Unknown') == 0


def fake_backend(monkeypatch, save):
    class Communicate:
        def __init__(self, text, voice, **kwargs):
            self.text = text
            self.voice = voice

        async def save(self, path):
            await save(self.text, self.voice, Path(path))
    monkeypatch.setitem(sys.modules, 'edge_tts', SimpleNamespace(Communicate=Communicate))
    monkeypatch.setattr(NaturalSpeech, 'available', property(lambda self: True))
    # Playback is deliberately stubbed: generated fake bytes are not audio.
    monkeypatch.setattr(NaturalSpeech, 'next_audio', lambda self: None)


def test_only_fixed_ack_is_cached_private_text_is_deleted(qt_app, tmp_path, monkeypatch):
    requests = []

    async def save(text, voice, path):
        requests.append(text)
        path.write_bytes(b'audio' * 100)

    fake_backend(monkeypatch, save)
    speech = NaturalSpeech(tmp_path)
    for text in ['Тыңдап тұрмын.', 'Тыңдап тұрмын.', 'Alice sent a private message.']:
        speech.speak(text, 'kk')
        wait_until(lambda: not speech.generating)
        assert len(speech.queue) == 1
        jobdir = speech.jobdir
        speech.stop()
        assert not jobdir.exists()
    assert requests == ['Тыңдап тұрмын.', 'Alice sent a private message.']
    assert len(list((tmp_path / 'natural-voice-phrases').glob('*.mp3'))) == 1


def test_cancellation_interrupts_download_without_error_or_stale_playback(qt_app, tmp_path, monkeypatch):
    started = threading.Event()
    cancelled = threading.Event()

    async def save(text, voice, path):
        started.set()
        try:
            await asyncio.sleep(10)
        finally:
            cancelled.set()

    fake_backend(monkeypatch, save)
    speech = NaturalSpeech(tmp_path)
    done, errors = [], []
    speech.done.connect(done.append)
    speech.failed.connect(errors.append)
    speech.speak('Cancel this synthetic phrase.', 'en')
    wait_until(started.is_set)
    identifier, jobdir = speech.identifier, speech.jobdir
    speech.stop()
    wait_until(cancelled.is_set)
    wait_until(lambda: not speech._threads)
    speech.receive_chunk(identifier, str(jobdir / '000.mp3'))
    assert done == [False] and errors == [] and speech.last_error == ''
    assert not speech.active and not speech.queue and not jobdir.exists()


def test_network_failure_is_sanitized_and_allows_local_fallback(qt_app, tmp_path, monkeypatch):
    async def save(text, voice, path):
        raise RuntimeError('Server included private text and tokens')

    fake_backend(monkeypatch, save)
    speech = NaturalSpeech(tmp_path)
    done, errors = [], []
    speech.done.connect(done.append)
    speech.failed.connect(errors.append)
    speech.speak('Synthetic test.', 'en')
    wait_until(lambda: bool(done))
    assert done == [False] and errors == ['voice_natural_error']
    assert speech.last_error == 'voice_natural_error' and not speech.has_spoken
    assert not speech.active and not list((tmp_path / 'natural-voice-cache').iterdir())


def test_cache_cleanup_is_confined(qt_app, tmp_path):
    speech = NaturalSpeech(tmp_path)
    outside = tmp_path / 'important'
    outside.mkdir()
    (outside / 'keep.txt').write_text('keep')
    speech.cleanup(outside)
    assert (outside / 'keep.txt').exists()


def test_fixed_acknowledgement_cache_matches_all_interface_languages():
    from doai.i18n import tr
    from doai.services.natural_voice import ACKNOWLEDGEMENTS
    assert ACKNOWLEDGEMENTS == {language: tr('wake_ack', language) for language in ('kk','ru','en')}
