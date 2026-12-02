"""Local, cancellable speech interruption with a render-audio echo reference.

The controller explicitly arms this worker only while it is speaking to the
user. One microphone stream spans detection and the following utterance: the
first word is retained in a short RAM-only pre-roll. WASAPI loopback is used
only as an echo reference, never transcribed or saved. This is conservative
echo rejection, not a substitute for a hardware echo-cancelling microphone.
"""
from doai.services.microphone import input_stream

from collections import deque
import threading
import time

from PySide6.QtCore import QObject, Signal, Slot


RATE = 16000
BLOCK = 640  # 40 ms; three positive blocks confirm an interruption.


def is_stop_request(text):
    import re
    normalized = re.sub(r'[^\w\s]', ' ', str(text).casefold())
    normalized = ' '.join(normalized.split())
    return normalized in ('тоқта', 'замолчи', 'кайто тоқта', 'кайто замолчи')


def rms(audio):
    import numpy as np
    return float(np.sqrt(np.mean(audio * audio))) if len(audio) else 0.0


class ReferenceResampler:
    """Continuous linear resampling, including fractional packet boundaries."""
    def __init__(self, rate):
        import numpy as np
        self.ratio = float(rate) / RATE
        if not 0 < self.ratio <= 24:
            raise ValueError('invalid_audio_rate')
        self.samples = np.zeros(0, dtype=np.float32)
        self.position = 0.0

    def feed(self, audio):
        import numpy as np
        self.samples = np.concatenate((self.samples, np.asarray(audio, dtype=np.float32)))
        positions = np.arange(self.position, max(0, len(self.samples) - 1), self.ratio)
        if not len(positions):
            return np.zeros(0, dtype=np.float32)
        result = np.interp(positions, np.arange(len(self.samples)), self.samples).astype(np.float32)
        next_position = float(positions[-1] + self.ratio)
        consumed = min(int(next_position), len(self.samples))
        self.samples = self.samples[consumed:]
        self.position = next_position - consumed
        return result


class EchoGate:
    """Reject delay/volume-scaled render echo and preserve independent speech.

    Normalized cross-correlation searches the recent output for the acoustic
    delay. A learned residual floor handles modest room coloration and noise.
    Detection uses the residual, not microphone loudness alone. Calibration is
    short and audio from this period remains in the caller's pre-roll.
    """
    def __init__(self):
        import numpy as np
        self.reference = np.zeros(0, dtype=np.float32)
        self.microphone = np.zeros(0, dtype=np.float32)
        self.samples = 0
        self.echo_floor = .0015
        self.gain = 0.0
        self.frozen = False

    def process(self, audio, reference):
        import numpy as np
        audio = np.nan_to_num(np.asarray(audio, dtype=np.float32).reshape(-1), nan=0., posinf=0., neginf=0.)
        reference = np.nan_to_num(np.asarray(reference, dtype=np.float32).reshape(-1), nan=0., posinf=0., neginf=0.)
        self.samples += len(audio)
        self.reference = np.concatenate((self.reference, reference))[-RATE:]
        self.microphone = np.concatenate((self.microphone, audio))[-BLOCK * 4:]
        microphone = self.microphone
        output = audio.copy()
        mic_rms = rms(audio)
        ref_rms = rms(self.reference[-BLOCK * 3:])
        correlation = 0.0
        echo_rms = 0.0
        if len(self.reference) >= len(microphone) and rms(microphone) > .0001:
            # FFT convolution is bounded and considerably cheaper than a large
            # sliding dot-product on every microphone packet.
            count = len(self.reference) - len(microphone) + 1
            size = 1 << (len(self.reference) + len(microphone) - 2).bit_length()
            dots = np.fft.irfft(np.fft.rfft(self.reference, size) * np.fft.rfft(microphone[::-1], size), size)
            dots = dots[len(microphone) - 1:len(microphone) - 1 + count]
            energy = np.concatenate(([0.], np.cumsum(self.reference.astype(np.float64) ** 2)))
            windows = energy[len(microphone):] - energy[:-len(microphone)]
            denominator = np.sqrt(np.maximum(windows * float(np.dot(microphone, microphone)), 1e-15))
            correlations = np.abs(dots) / denominator
            index = int(np.argmax(correlations))
            correlation = min(1.0, float(correlations[index]))
            aligned = self.reference[index:index + len(microphone)]
            if correlation > .25 and windows[index] > 1e-8:
                gain = float(dots[index] / windows[index])
                output = audio - aligned[-len(audio):] * gain
                echo_rms = rms(aligned[-len(audio):] * gain)
                if correlation > .8 and not self.frozen:
                    self.gain = abs(gain)
        residual = rms(output)
        warmup = self.samples < int(RATE * .32)
        if not self.frozen and (residual < .004 or (correlation > .65 and residual < echo_rms * .6)):
            # Only learn from likely echo, not the user's rising voice.
            self.echo_floor = min(.02, max(.0015, self.echo_floor * .9 + residual * .1))
        reference_active = ref_rms > .001
        threshold = max(.005, self.echo_floor * 2.8)
        if reference_active:
            threshold = max(threshold, echo_rms * .42)
        near = not warmup and residual > threshold and mic_rms > .005
        # A highly correlated signal is still playback, including gain changes.
        if correlation > .93 and residual < max(.008, mic_rms * .25):
            near = False
        # Keep cleaned pre-roll even during calibration, but never retain the
        # directly matched playback for eventual transcription.
        if correlation > .93 and not near:
            output = np.zeros_like(audio)
        return near, output


class BargeInMonitor(QObject):
    interrupted = Signal(int)
    recognized = Signal(int, object)
    failed = Signal(int, str)
    finished = Signal(int)
    _interrupt = Signal(int)
    _result = Signal(int, object)
    _error = Signal(int, str)
    _finished = Signal(int)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.generation = 0
        self.active = False
        self._capturing_generation = None
        self._state_lock = threading.Lock()
        self._microphone_lock = threading.Lock()
        self._microphone_busy = threading.Event()
        self.cancelled = threading.Event()
        self._thread = None
        self._interrupt.connect(self._on_interrupt)
        self._result.connect(self._on_result)
        self._error.connect(self._on_error)
        self._finished.connect(self._on_finished)

    def start(self, language='auto'):
        self.stop()
        self.active = True
        token = self.generation
        cancelled = threading.Event()
        self.cancelled = cancelled
        self._thread = threading.Thread(target=self._run, args=(token, language, cancelled),
                                        name='DoAI speech interruption', daemon=True)
        self._thread.start()
        return token

    def stop(self):
        with self._state_lock:
            self.generation += 1
            self.cancelled.set()
            self.active = False
            self._capturing_generation = None

    @property
    def capturing(self):
        return self._capturing_generation == self.generation and self.current(self.generation)

    @property
    def mic_busy(self):
        return self._microphone_busy.is_set()

    def _mark_capturing(self, token):
        with self._state_lock:
            if not self.current(token):
                return False
            self._capturing_generation = token
            return True

    def release(self):
        self.stop()
        worker = self._thread
        if worker and worker.is_alive() and worker is not threading.current_thread():
            worker.join(.6)

    def current(self, token):
        return token == self.generation and self.active and not self.cancelled.is_set()

    @Slot(int)
    def _on_interrupt(self, token):
        if self._mark_capturing(token):
            self.interrupted.emit(token)

    @Slot(int, object)
    def _on_result(self, token, value):
        if self.current(token):
            self.recognized.emit(token, value)

    @Slot(int, str)
    def _on_error(self, token, key):
        if self.current(token):
            self.failed.emit(token, key)

    @Slot(int)
    def _on_finished(self, token):
        if self.current(token):
            self.active = False
            self._capturing_generation = None
            self.finished.emit(token)

    def _run(self, token, language, cancelled):
        try:
            # New playback can start before a cancelled worker's blocking mic
            # read returns. Keep this service's streams mutually exclusive.
            while not cancelled.is_set():
                if self._microphone_lock.acquire(timeout=.05):
                    try:
                        if not cancelled.is_set():
                            self._microphone_busy.set()
                            self._listen(token, language, cancelled)
                    finally:
                        self._microphone_busy.clear()
                        self._microphone_lock.release()
                    if self._capturing_generation == token:
                        break
        except Exception:
            if not cancelled.is_set():
                # Device/driver exceptions may contain private device names.
                self._error.emit(token, 'voice_barge_unavailable')
        finally:
            self._finished.emit(token)

    def _listen(self, token, language, cancelled):
        import numpy as np
        import sounddevice as sd
        from .. import local_voice, platform_win
        from .speech_activity import SpeechActivity, SpeechEndpoint
        from .voice import recognition_hint

        gate = EchoGate()
        activity = SpeechActivity()
        if getattr(activity, 'available', True) is False:
            raise RuntimeError('voice_barge_unavailable')
        endpoint = SpeechEndpoint(sample_rate=RATE)
        preroll = deque(maxlen=15)  # 600 ms in RAM, never written to disk.
        chunks = []
        positive = 0
        triggered = False
        started = time.monotonic()
        # Opening the reference is required. Never fall back to unprotected
        # microphone VAD, which would interrupt on the assistant's own voice.
        with platform_win.LoopbackCapture() as reference:
            resampler = ReferenceResampler(reference.format.contents.nSamplesPerSec)
            with input_stream(samplerate=RATE, channels=1, dtype='float32', blocksize=BLOCK) as microphone:
                while not cancelled.is_set():
                    audio, overflow = microphone.read(BLOCK)
                    if cancelled.is_set():
                        return
                    if overflow:
                        positive = 0
                    render = resampler.feed(reference.read())
                    near, clean = gate.process(audio[:, 0], render)
                    # Always advance the VAD, including echo/silence packets;
                    # otherwise recurrent speech state can survive a pause.
                    detected = activity(clean)
                    if getattr(activity, 'available', True) is False:
                        raise RuntimeError('voice_barge_unavailable')
                    speaking = near and detected
                    clean = getattr(activity, 'filtered', clean)
                    now = time.monotonic()
                    if not triggered:
                        preroll.append(clean)
                        positive = positive + 1 if speaking else max(0, positive - 1)
                        if positive >= 3:
                            # Publish the token before queuing the Qt signal.
                            # TTS completion may already be queued on the GUI
                            # thread and must preserve this detected utterance.
                            if not self.current(token):
                                return
                            triggered = True
                            gate.frozen = True
                            chunks.extend(preroll)
                            started = now
                            endpoint.feed(True, BLOCK * 3)
                        continue
                    chunks.append(clean)
                    if endpoint.feed(speaking, len(clean)) or now - started > 25:
                        break
        if cancelled.is_set() or not triggered or not chunks:
            return
        audio = np.concatenate(chunks)
        text = local_voice.transcribe(audio, language, cancelled, speech_segment=True, fast=True)
        if not cancelled.is_set() and not is_stop_request(text) and language in ('kk', 'ru'):
            other = 'ru' if language == 'kk' else 'kk'
            text = local_voice.transcribe(audio, other, cancelled, speech_segment=True, fast=True)
        if not cancelled.is_set() and is_stop_request(text):
            if self._mark_capturing(token):
                self._interrupt.emit(token)
                self._result.emit(token, text)
