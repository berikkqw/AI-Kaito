"""Opt-in online neural speech, with cancellable synthesis and local playback.

The controller owns consent. This module never discovers accounts or sends any
data other than the text passed to ``speak``. Speech files are transient; only
the three built-in listening acknowledgements may be cached for quick wake-up.
"""
import asyncio
from array import array
import hashlib
import importlib.util
import math
from pathlib import Path
import re
import shutil
import threading
import uuid

from PySide6.QtCore import QObject, QTimer, QUrl, Signal, Slot


VOICES = {
    'kk': {'female': 'kk-KZ-AigulNeural', 'male': 'kk-KZ-DauletNeural'},
    'ru': {'female': 'ru-RU-SvetlanaNeural', 'male': 'ru-RU-DmitryNeural'},
    'en': {'female': 'en-US-AriaNeural', 'male': 'en-US-GuyNeural'},
}
ACKNOWLEDGEMENTS = {'kk': 'Тыңдап тұрмын.', 'ru': 'Слушаю вас.', 'en': 'I’m listening.'}


def voice_for(language, gender='female'):
    language = str(language).lower().replace('_', '-').split('-')[0]
    return VOICES.get(language, VOICES['kk']).get(gender, VOICES.get(language, VOICES['kk'])['female'])


def speech_chunks(text, limit=300):
    """Start with a short phrase, then batch sentences to avoid extra requests.

    Playback can start as soon as the first file arrives. Keep that request
    small even when an answer begins with a long sentence; subsequent files
    synthesize while the previous one plays.
    """
    text = str(text)[:6000].strip()
    if not text:
        return []
    limit = max(1, int(limit))
    sentences = [part.strip() for part in re.split(r'(?<=[.!?…])\s+|\n+', text)
                 if part.strip()]

    def cut_phrase(phrase, size):
        # Prefer a clause boundary in the latter half of the chunk. A tiny
        # leading clause alone would create another unnecessary round trip.
        boundaries = list(re.finditer(r'[,;:，；：]\s+', phrase[:size + 1]))
        if boundaries and boundaries[-1].start() >= size // 2:
            return boundaries[-1].start() + 1
        cut = phrase.rfind(' ', 0, size + 1)
        return cut if cut > 0 else size

    first = sentences.pop(0)
    first_limit = min(140, limit)
    if len(first) > first_limit:
        cut = cut_phrase(first, first_limit)
        sentences.insert(0, first[cut:].strip())
        first = first[:cut].strip()
    result = [first]
    pending = ''
    for sentence in sentences:
        if pending and len(pending) + 1 + len(sentence) <= limit:
            pending += ' ' + sentence
            continue
        if pending:
            result.append(pending)
            pending = ''
        while len(sentence) > limit:
            cut = cut_phrase(sentence, limit)
            result.append(sentence[:cut].strip())
            sentence = sentence[cut:].strip()
        pending = sentence
    if pending:
        result.append(pending)
    return result


def pcm_level(raw, sample_format):
    """Small bounded RMS meter for Qt decoded PCM; no microphone is opened."""
    formats = {'UInt8': ('B', 1, 128.0), 'Int16': ('h', 2, 32768.0),
               'Int32': ('i', 4, 2147483648.0), 'Float': ('f', 4, 1.0)}
    spec = formats.get(str(sample_format).split('.')[-1])
    if not spec or not raw:
        return 0.0
    code, width, scale = spec
    data = bytes(raw)
    samples = array(code)
    samples.frombytes(data[:len(data) - len(data) % width])
    if not samples:
        return 0.0
    subset = samples[::max(1, len(samples) // 512)]
    offset = 128 if code == 'B' else 0
    values = [(float(value) - offset) / scale for value in subset]
    values = [value for value in values if math.isfinite(value)]
    if not values:
        return 0.0
    rms = math.sqrt(sum(value * value for value in values) / len(values))
    return min(1.0, max(0.0, (rms - .008) * 5.0))


class NaturalSpeech(QObject):
    phaseChanged = Signal(str)
    levelChanged = Signal(float)
    done = Signal(bool)
    failed = Signal(str)
    _chunk = Signal(str, str)
    _generated = Signal(str, str)

    def __init__(self, directory, parent=None):
        super().__init__(parent)
        self.directory = Path(directory)
        self.active = False
        self.muted = False
        self.player = None
        self.output = None
        self.buffer_output = None
        self.identifier = ''
        self.jobdir = None
        self.cancelled = threading.Event()
        self.queue = []
        self.generating = False
        self.playing = False
        self.has_spoken = False
        self.last_error = ''
        self.level = 0.0
        self._threads = {}
        self._chunk.connect(self.receive_chunk)
        self._generated.connect(self.generation_finished)
        self.timeout = QTimer(self)
        self.timeout.setSingleShot(True)
        self.timeout.setInterval(45000)
        self.timeout.timeout.connect(lambda: self.error('voice_natural_timeout'))

    @property
    def available(self):
        return importlib.util.find_spec('edge_tts') is not None

    def audio(self):
        if self.player:
            return
        from PySide6.QtMultimedia import QMediaPlayer, QAudioOutput, QAudioBufferOutput
        self.output = QAudioOutput(self)
        self.output.setMuted(self.muted)
        self.player = QMediaPlayer(self)
        self.player.setAudioOutput(self.output)
        self.buffer_output = QAudioBufferOutput(self)
        self.player.setAudioBufferOutput(self.buffer_output)
        self.buffer_output.audioBufferReceived.connect(self.audio_buffer)
        self.player.mediaStatusChanged.connect(self.media_status)
        self.player.errorOccurred.connect(lambda *_: self.error('voice_natural_playback_error'))
        self.player.playbackStateChanged.connect(self.playback_state)

    def audio_buffer(self, buffer):
        if not self.active or not self.playing:
            return
        measured = pcm_level(buffer.constData(), buffer.format().sampleFormat()) if buffer.isValid() else 0.0
        self.level = measured if measured > self.level else self.level * .4 + measured * .6
        self.levelChanged.emit(self.level)

    def playback_state(self, state):
        from PySide6.QtMultimedia import QMediaPlayer
        if self.active and state == QMediaPlayer.PlayingState:
            self.has_spoken = True
            self.phaseChanged.emit('speaking')

    def speak(self, text, language='kk', gender='female'):
        self.stop()
        self.last_error = ''
        chunks = speech_chunks(text)
        if not chunks:
            self.done.emit(True)
            return
        self.active = True
        self.has_spoken = False
        self.identifier = uuid.uuid4().hex
        self.cancelled = threading.Event()
        self.queue = []
        self.generating = True
        self.jobdir = self.directory / 'natural-voice-cache' / self.identifier
        self.phaseChanged.emit('loading')
        if not self.available:
            self.error('voice_natural_missing')
            return
        try:
            self.jobdir.mkdir(parents=True, exist_ok=True)
        except OSError:
            self.error('voice_natural_error')
            return
        self.timeout.start()
        identifier, directory, cancelled = self.identifier, self.jobdir, self.cancelled
        voice = voice_for(language, gender)
        worker = threading.Thread(target=self.generate, args=(identifier, directory, cancelled, chunks, voice), daemon=True, name='DoAI natural speech')
        self._threads[identifier] = worker
        worker.start()

    def generate(self, identifier, directory, cancelled, chunks, voice):
        error = ''
        async def download():
            import edge_tts
            for index, text in enumerate(chunks):
                if cancelled.is_set():
                    return
                target = directory / f'{index:03}.mp3'
                # Only public, fixed acknowledgement phrases can survive a job.
                phrase_key = hashlib.sha256(text.encode('utf-8')).hexdigest()[:16]
                cached = self.directory / 'natural-voice-phrases' / (voice + '-' + phrase_key + '.mp3')
                cacheable = len(chunks) == 1 and text in ACKNOWLEDGEMENTS.values()
                if cacheable and cached.is_file() and cached.stat().st_size > 256:
                    shutil.copyfile(cached, target)
                else:
                    speech = edge_tts.Communicate(text, voice, connect_timeout=8, receive_timeout=20)
                    await speech.save(str(target))
                    if cacheable and not cancelled.is_set():
                        cached.parent.mkdir(parents=True, exist_ok=True)
                        temporary = cached.with_suffix('.' + identifier + '.tmp')
                        shutil.copyfile(target, temporary)
                        temporary.replace(cached)
                if cancelled.is_set():
                    return
                self._chunk.emit(identifier, str(target))

        async def run():
            task = asyncio.create_task(download())
            try:
                while not task.done():
                    if cancelled.is_set():
                        task.cancel()
                        break
                    await asyncio.sleep(.05)
                await task
            finally:
                if not task.done():
                    task.cancel()
                    try:
                        await task
                    except asyncio.CancelledError:
                        pass

        try:
            asyncio.run(run())
        except asyncio.CancelledError:
            pass
        except Exception:
            # Server responses may contain text. Never surface or log them.
            error = 'voice_natural_error'
        finally:
            if cancelled.is_set():
                self.cleanup(directory)
            try:
                self._generated.emit(identifier, error)
            except RuntimeError:
                self.cleanup(directory)

    @Slot(str, str)
    def receive_chunk(self, identifier, path):
        if not self.active or identifier != self.identifier:
            return
        path = Path(path)
        if path.parent != self.jobdir or not re.fullmatch(r'\d{3}\.mp3', path.name):
            self.error('voice_natural_error')
            return
        self.queue.append(path)
        self.timeout.start()
        self.next_audio()

    @Slot(str, str)
    def generation_finished(self, identifier, error):
        self._threads.pop(identifier, None)
        if not self.active or identifier != self.identifier:
            return
        self.generating = False
        if error:
            self.error(error)
        elif not self.playing and not self.queue:
            self.finish(True)

    def next_audio(self):
        if not self.active or self.playing or not self.queue:
            return
        self.audio()
        self.playing = True
        self.output.setMuted(self.muted)
        self.player.setSource(QUrl.fromLocalFile(str(self.queue.pop(0))))
        self.player.play()

    def media_status(self, status):
        from PySide6.QtMultimedia import QMediaPlayer
        if status != QMediaPlayer.EndOfMedia or not self.active:
            return
        self.playing = False
        self.level = 0.0
        self.levelChanged.emit(0.0)
        self.timeout.start()
        if self.queue:
            self.next_audio()
        elif self.generating:
            self.phaseChanged.emit('loading')
        else:
            self.finish(True)

    def cleanup(self, path):
        if path and re.fullmatch(r'[a-f0-9]{32}', path.name) and path.resolve().parent == (self.directory / 'natural-voice-cache').resolve():
            shutil.rmtree(path, ignore_errors=True)

    def finish(self, success):
        if not self.active:
            return
        self.active = False
        self.playing = False
        self.generating = False
        self.queue = []
        self.timeout.stop()
        self.cancelled.set()
        if self.player:
            self.player.stop()
            self.player.setSource(QUrl())
        path, self.jobdir = self.jobdir, None
        self.cleanup(path)
        self.level = 0.0
        self.levelChanged.emit(0.0)
        self.phaseChanged.emit('idle')
        self.done.emit(success)

    def error(self, key):
        if not self.active:
            return
        self.last_error = key
        self.failed.emit(key)
        self.finish(False)

    def stop(self):
        self.last_error = ''
        self.finish(False)

    def release(self):
        self.stop()


def smoke_test():
    """Opt-in release check: synthetic phrases, muted output, no account data."""
    import json
    from PySide6.QtWidgets import QApplication
    from ..config import data_dir
    app = QApplication.instance() or QApplication([])
    app.setQuitOnLastWindowClosed(False)
    speaker = NaturalSpeech(data_dir(), app)
    speaker.muted = True
    phrases = [('kk', 'Сәлем! Бұл дауыс сапасын тексеру.'),
               ('ru', 'Привет! Это проверка голоса.'),
               ('en', 'Hello! This is a voice check.')]
    index = [0]
    rows = []
    events, levels, failures = [], [], []
    speaker.phaseChanged.connect(events.append)
    speaker.levelChanged.connect(levels.append)
    speaker.failed.connect(failures.append)

    def start():
        events.clear()
        levels.clear()
        failures.clear()
        if index[0] < len(phrases):
            language, text = phrases[index[0]]
            speaker.speak(text, language)
        else:
            speaker.speak('A synthetic cancellation check.', 'en')
            QTimer.singleShot(50, speaker.stop)

    def finish(success):
        if index[0] < len(phrases):
            rows.append(dict(language=phrases[index[0]][0], passed=bool(success and 'speaking' in events and max(levels, default=0) > 0), error=list(failures), audio_level=max(levels, default=0)))
            index[0] += 1
            QTimer.singleShot(0, start)
        else:
            passed = all(row['passed'] for row in rows) and not success and not failures
            report = dict(passed=passed, languages=rows, muted=True, cancelled=not success)
            (data_dir() / 'natural-voice-smoke.json').write_text(json.dumps(report), encoding='utf-8')
            QTimer.singleShot(200, lambda: app.exit(0 if passed else 2))

    speaker.done.connect(finish)
    QTimer.singleShot(0, start)
    QTimer.singleShot(90000, lambda: app.exit(2))
    code = app.exec()
    speaker.release()
    return code
