"""Opt-in online neural speech, with cancellable synthesis and local playback.

The controller owns consent. This module never discovers accounts. It sends
only text passed to ``speak`` or a built-in wake phrase requested by the
controller. Speech files are transient; only the three fixed listening
acknowledgements may be cached for quick wake-up.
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
import time
import uuid
import wave

from .spoken_text import spoken_text

from PySide6.QtCore import QObject, QTimer, QUrl, Signal, Slot


VOICES = {
    'kk': {'female': 'kk-KZ-AigulNeural', 'male': 'kk-KZ-DauletNeural'},
    'ru': {'female': 'ru-RU-SvetlanaNeural', 'male': 'ru-RU-DmitryNeural'},
    'en': {'female': 'en-US-AriaNeural', 'male': 'en-US-GuyNeural'},
}
ACKNOWLEDGEMENTS = {'kk': 'Тыңдап тұрмын.', 'ru': 'Слушаю вас.', 'en': 'I’m listening.'}


def trim_acknowledgement_tail(audio, sample_rate):
    """Remove long TTS padding, retaining quiet speech and a 200 ms release.

    Only fixed wake phrases use this helper. The threshold follows this file's
    strongest 20 ms speech frame, so a quiet recording is not treated as silence.
    A short natural pause at the end is kept unchanged.
    """
    import numpy as np
    samples = np.asarray(audio, dtype=np.float32).reshape(-1)
    block = max(1, int(sample_rate * .02))
    if len(samples) < block:
        return samples
    frames = np.pad(samples, (0, (-len(samples)) % block)).reshape(-1, block)
    rms = np.sqrt(np.mean(frames.astype(np.float64) ** 2, axis=1))
    peak = float(np.max(rms))
    if not np.isfinite(peak) or peak <= 0:
        return samples
    voiced = np.flatnonzero(rms >= peak * .01)
    if not len(voiced):
        return samples
    end = min(len(samples), (int(voiced[-1]) + 1) * block + int(sample_rate * .2))
    return samples[:end] if len(samples) - end >= sample_rate * .45 else samples


def prepare_acknowledgement_audio(source, target, cancelled):
    """Decode/trim to PCM in a synthesis worker, never on the GUI thread."""
    import av
    import numpy as np
    if cancelled.is_set():
        raise InterruptedError()
    rate = 24000
    chunks = []
    count = 0
    with av.open(str(source)) as container:
        resampler = av.AudioResampler(format='fltp', layout='mono', rate=rate)
        for frame in container.decode(audio=0):
            if cancelled.is_set():
                raise InterruptedError()
            for output in resampler.resample(frame):
                chunk = output.to_ndarray().reshape(-1).copy()
                count += len(chunk)
                if count > rate * 30:
                    raise ValueError('Wake phrase is too long')
                chunks.append(chunk)
        for output in resampler.resample(None):
            chunks.append(output.to_ndarray().reshape(-1).copy())
    if not chunks or cancelled.is_set():
        raise InterruptedError() if cancelled.is_set() else ValueError('Empty wake phrase')
    samples = trim_acknowledgement_tail(np.concatenate(chunks), rate)
    temporary = target.with_suffix('.' + uuid.uuid4().hex + '.tmp')
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        with wave.open(str(temporary), 'wb') as writer:
            writer.setnchannels(1)
            writer.setsampwidth(2)
            writer.setframerate(rate)
            writer.writeframes(np.rint(np.clip(samples, -1, 1) * 32767).astype('<i2').tobytes())
        if cancelled.is_set():
            raise InterruptedError()
        temporary.replace(target)
    finally:
        temporary.unlink(missing_ok=True)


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


def acoustic_viseme(raw, sample_format):
    """Bounded acoustic fallback when a voice has no word timestamps."""
    level=pcm_level(raw,sample_format)
    formats={'UInt8':('B',1,128.),'Int16':('h',2,32768.),'Int32':('i',4,2147483648.),'Float':('f',4,1.)}
    spec=formats.get(str(sample_format).split('.')[-1])
    if not spec or level<.01:return (0.,0.,0.)
    code,width,scale=spec;data=bytes(raw)[:4096*width];samples=array(code)
    samples.frombytes(data[:len(data)-len(data)%width])
    values=[(float(v)-(128 if code=='B' else 0))/scale for v in samples]
    values=[v for v in values if math.isfinite(v)]
    if len(values)<2:return (0.,0.,0.)
    crossings=sum(a*b<0 for a,b in zip(values,values[1:]))/(len(values)-1)
    return (min(1.,level*2.2),max(0.,1.-crossings*16),min(1.,crossings*5))


def phoneme_shape(letter):
    """Lightweight KK/RU/EN grapheme-to-viseme approximation, not forced alignment."""
    letter=str(letter).casefold()
    if letter in 'мбпmbp':return (0.,0.,0.)
    if letter in 'оөұүуоуёюouqw':return (.85,1.,0.)
    if letter in 'еэиіыийәeyij':return (.50,0.,1.)
    if letter in 'ааяa':return (1.,0.,.2)
    return (.35,0.,.35)


def timed_viseme(words, position_ms, level):
    """Use playback position (not wall clock); silence always closes the mouth."""
    energy=min(1.,max(0.,float(level))*2.2)
    if energy<.025:return (0.,0.,0.)
    for word in words:
        start,duration,text=word
        if start<=position_ms<start+duration and text:
            letters=[c for c in text if c.isalpha()]
            if not letters:break
            index=min(len(letters)-1,int((position_ms-start)/max(1.,duration)*len(letters)))
            opening,rounded,wide=phoneme_shape(letters[index])
            return (energy*opening,rounded,wide)
    return (energy,0.,0.)


def read_word_timing(path):
    import json
    try:
        if not path.is_file() or path.stat().st_size>1000000:return []
        rows=[]
        for line in path.read_text('utf-8').splitlines():
            row=json.loads(line)
            if row.get('type')!='WordBoundary':continue
            start=float(row['offset'])/10000;duration=float(row['duration'])/10000
            if not math.isfinite(start+duration) or start<0 or duration<=0:continue
            rows.append((start,duration,str(row.get('text',''))[:300]))
        return sorted(rows)[:3000]
    except (OSError,ValueError,TypeError,KeyError):return []


class NaturalSpeech(QObject):
    phaseChanged = Signal(str)
    levelChanged = Signal(float)
    visemeChanged = Signal(float, float, float)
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
        self.word_timing = []
        self.fallback_viseme = (0.,0.,0.)
        self.viseme_clock = QTimer(self)
        self.viseme_clock.setInterval(30)
        self.viseme_clock.timeout.connect(self.update_viseme)
        self._threads = {}
        self._warmups = {}
        self._warm_retry_at = {}
        self._warm_lock = threading.Lock()
        self._released = False
        self._chunk.connect(self.receive_chunk)
        self._generated.connect(self.generation_finished)
        self.timeout = QTimer(self)
        self.timeout.setSingleShot(True)
        self.timeout.setInterval(45000)
        self.timeout.timeout.connect(lambda: self.error('voice_natural_timeout'))

    @property
    def available(self):
        return importlib.util.find_spec('edge_tts') is not None

    def phrase_path(self, text, voice):
        phrase_key = hashlib.sha256(text.encode('utf-8')).hexdigest()[:16]
        return self.directory / 'natural-voice-phrases' / (voice + '-' + phrase_key + '.mp3')

    def prepared_phrase_path(self, text, voice):
        raw = self.phrase_path(text, voice)
        return raw.with_name(raw.stem + '-trim-v1.wav')

    @staticmethod
    def valid_phrase(path):
        try:
            return path.is_file() and path.stat().st_size > 256
        except OSError:
            return False

    def acknowledgement_ready(self, language='kk', gender='female'):
        language = str(language).lower().replace('_', '-').split('-')[0]
        text = ACKNOWLEDGEMENTS.get(language, ACKNOWLEDGEMENTS['kk'])
        return self.valid_phrase(self.prepared_phrase_path(text, voice_for(language, gender)))

    def warm_acknowledgement(self, language='kk', gender='female'):
        """Silently cache one fixed wake phrase; the controller owns consent.

        No user text can be supplied and this never creates a player, changes
        playback state, or emits speaking/done signals. Repeated idle checks
        share the same download. Consent revocation calls cancel_warmups().
        """
        language = str(language).lower().replace('_', '-').split('-')[0]
        text = ACKNOWLEDGEMENTS.get(language, ACKNOWLEDGEMENTS['kk'])
        voice = voice_for(language, gender)
        cached = self.prepared_phrase_path(text, voice)
        if self.valid_phrase(cached):
            return True
        if self._released or not self.available:
            return False
        key = str(cached)
        with self._warm_lock:
            if key in self._warmups or time.monotonic() < self._warm_retry_at.get(key, 0):
                return False
            cancelled = threading.Event()
            worker = threading.Thread(target=self._warm_acknowledgement,
                                      args=(key, cached, text, voice, cancelled),
                                      daemon=True, name='DoAI wake phrase cache')
            self._warmups[key] = (cancelled, worker)
        worker.start()
        return False

    def _warm_acknowledgement(self, key, cached, text, voice, cancelled):
        temporary = cached.with_suffix('.' + uuid.uuid4().hex + '.tmp')
        failed = False

        async def download():
            if cancelled.is_set():
                return
            cached.parent.mkdir(parents=True, exist_ok=True)
            raw = self.phrase_path(text, voice)
            if not self.valid_phrase(raw):
                import edge_tts
                await edge_tts.Communicate(text, voice, connect_timeout=8, receive_timeout=20).save(str(temporary))
                if not self.valid_phrase(temporary):
                    raise ValueError('Incomplete wake phrase')
                with self._warm_lock:
                    if cancelled.is_set():
                        return
                    temporary.replace(raw)
            if cancelled.is_set():
                return
            prepare_acknowledgement_audio(raw, cached, cancelled)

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
            # A silent readiness optimization must never interrupt a reply or
            # expose service errors. Foreground speak retains normal fallback.
            failed = True
        finally:
            try:
                temporary.unlink(missing_ok=True)
            except OSError:
                pass
            with self._warm_lock:
                self._warmups.pop(key, None)
                if failed and not cancelled.is_set():
                    self._warm_retry_at[key] = time.monotonic() + 30

    def cancel_warmups(self):
        with self._warm_lock:
            for cancelled, _ in self._warmups.values():
                cancelled.set()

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
        self.fallback_viseme=acoustic_viseme(buffer.constData(),buffer.format().sampleFormat()) if buffer.isValid() else (0.,0.,0.)

    def update_viseme(self):
        if self.active and self.playing and self.player:
            self.visemeChanged.emit(*(timed_viseme(self.word_timing,self.player.position(),self.level) if self.word_timing else self.fallback_viseme))

    def playback_state(self, state):
        from PySide6.QtMultimedia import QMediaPlayer
        if self.active and state == QMediaPlayer.PlayingState:
            self.has_spoken = True
            self.viseme_clock.start()
            self.phaseChanged.emit('speaking')

    def speak(self, text, language='kk', gender='female'):
        self.stop()
        self.last_error = ''
        chunks = speech_chunks(spoken_text(text, language))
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
        # Prepared wake acknowledgements do not need a thread/network round
        # trip: queue their tiny local file directly on the GUI thread.
        if len(chunks) == 1 and chunks[0] in ACKNOWLEDGEMENTS.values():
            cached = self.prepared_phrase_path(chunks[0], voice)
            if self.valid_phrase(cached):
                try:
                    target = directory / '000.wav'
                    shutil.copyfile(cached, target)
                except OSError:
                    pass
                else:
                    self.generating = False
                    self.receive_chunk(identifier, str(target))
                    return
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
                cached = self.phrase_path(text, voice)
                cacheable = len(chunks) == 1 and text in ACKNOWLEDGEMENTS.values()
                if cacheable and self.valid_phrase(cached):
                    shutil.copyfile(cached, target)
                else:
                    # Give questions a little space and keep short confirmations brisk.
                    rate = '-3%' if text.rstrip().endswith('?') else '+4%' if len(text) <= 75 else '+0%'
                    speech = edge_tts.Communicate(text, voice, rate=rate, boundary='WordBoundary', connect_timeout=8, receive_timeout=20)
                    await speech.save(str(target), str(target.with_suffix('.timing.jsonl')))
                    if cacheable and not cancelled.is_set():
                        cached.parent.mkdir(parents=True, exist_ok=True)
                        temporary = cached.with_suffix('.' + identifier + '.tmp')
                        shutil.copyfile(target, temporary)
                        temporary.replace(cached)
                if cancelled.is_set():
                    return
                if cacheable:
                    prepared = self.prepared_phrase_path(text, voice)
                    if not self.valid_phrase(prepared):
                        prepare_acknowledgement_audio(target, prepared, cancelled)
                    target = directory / f'{index:03}.wav'
                    shutil.copyfile(prepared, target)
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
        if path.parent != self.jobdir or not re.fullmatch(r'\d{3}\.(?:mp3|wav)', path.name):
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
        path=self.queue.pop(0)
        self.word_timing=read_word_timing(path.with_suffix('.timing.jsonl')) if path.suffix=='.mp3' else []
        self.player.setSource(QUrl.fromLocalFile(str(path)))
        self.player.play()

    def media_status(self, status):
        from PySide6.QtMultimedia import QMediaPlayer
        if status != QMediaPlayer.EndOfMedia or not self.active:
            return
        self.playing = False
        self.level = 0.0
        self.levelChanged.emit(0.0)
        self.viseme_clock.stop();self.word_timing=[];self.fallback_viseme=(0.,0.,0.);self.visemeChanged.emit(0.,0.,0.)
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
        self.viseme_clock.stop();self.word_timing=[];self.fallback_viseme=(0.,0.,0.);self.visemeChanged.emit(0.,0.,0.)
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
        self._released = True
        self.cancel_warmups()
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
    index = [-1]  # Prepared wake acknowledgement is exercised first.
    rows = []
    acknowledgement = dict(cached=False, cache_used=False, passed=False, audio_level=0.)
    muted = [True]
    events, levels, failures = [], [], []
    timed_shapes=[]
    speaker.visemeChanged.connect(lambda a,r,w:timed_shapes.append((a,r,w)) if speaker.word_timing and a>0 else None)
    speaker.phaseChanged.connect(events.append)
    speaker.levelChanged.connect(levels.append)
    speaker.failed.connect(failures.append)

    def start():
        timed_shapes.clear()
        events.clear()
        levels.clear()
        failures.clear()
        if index[0] == -1:
            speaker.speak(ACKNOWLEDGEMENTS['kk'], 'kk')
            acknowledgement['cache_used'] = not speaker.generating and not speaker._threads
        elif index[0] < len(phrases):
            language, text = phrases[index[0]]
            speaker.speak(text, language)
        else:
            speaker.speak('A synthetic cancellation check.', 'en')
            QTimer.singleShot(50, speaker.stop)

    def finish(success):
        muted[0] = muted[0] and bool(speaker.output and speaker.output.isMuted())
        if index[0] == -1:
            acknowledgement['audio_level'] = max(levels, default=0)
            acknowledgement['passed'] = bool(success and acknowledgement['cached'] and acknowledgement['cache_used']
                                             and 'speaking' in events and acknowledgement['audio_level'] > 0 and not failures)
            index[0] = 0
            QTimer.singleShot(0, start)
        elif index[0] < len(phrases):
            rows.append(dict(language=phrases[index[0]][0], passed=bool(success and 'speaking' in events and max(levels, default=0) > 0 and timed_shapes), error=list(failures), audio_level=max(levels, default=0),timed_visemes=len(timed_shapes)))
            index[0] += 1
            QTimer.singleShot(0, start)
        else:
            passed = acknowledgement['passed'] and muted[0] and all(row['passed'] for row in rows) and not success and not failures
            report = dict(passed=passed, languages=rows, muted=muted[0], cancelled=not success,
                          ack_cached=acknowledgement['passed'], acknowledgement=acknowledgement)
            (data_dir() / 'natural-voice-smoke.json').write_text(json.dumps(report), encoding='utf-8')
            QTimer.singleShot(200, lambda: app.exit(0 if passed else 2))

    speaker.done.connect(finish)
    warm_deadline = time.monotonic() + 35

    def wait_for_ack():
        if speaker.acknowledgement_ready('kk'):
            acknowledgement['cached'] = True
            start()
        elif time.monotonic() >= warm_deadline:
            (data_dir() / 'natural-voice-smoke.json').write_text(json.dumps(dict(
                passed=False, languages=[], muted=True, cancelled=False, ack_cached=False,
                error='wake_phrase_prepare_timeout')), encoding='utf-8')
            app.exit(2)
        else:
            QTimer.singleShot(50, wait_for_ack)

    speaker.warm_acknowledgement('kk')
    QTimer.singleShot(0, wait_for_ack)
    QTimer.singleShot(90000, lambda: app.exit(2))
    code = app.exec()
    speaker.release()
    return code
