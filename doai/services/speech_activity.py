"""Streaming speech detection and conservative microphone noise reduction.

The VAD's recurrent state belongs to the microphone, while its ONNX session may
be shared. Only new 32 ms frames are inferred: replaying a sliding audio window
both wasted CPU and kept old speech alive during the end-of-sentence pause.
"""
from __future__ import annotations

import logging
import math


log = logging.getLogger(__name__)


class SpeechActivity:
    sample_rate = 16000
    frame_samples = 512

    def __init__(self, wake_mode=False):
        import numpy as np

        self.audio = np.zeros(0, dtype=np.float32)
        self.wake_mode = wake_mode
        self.filtered = self.audio.copy()
        self.active = False
        self.score = 0.0
        self.error = ""
        self._pending = self.audio.copy()
        self._context = np.zeros(64, dtype=np.float32)
        self._h = np.zeros((1, 1, 128), dtype=np.float32)
        self._c = np.zeros_like(self._h)
        self._onset_frames = 0
        self._frames_since_speech = None
        self._last_input = 0.0
        self._last_output = 0.0
        self._highpass_alpha = math.exp(-2 * math.pi * 70 / self.sample_rate)
        self._noise_power = None
        self._streaming_session = None
        try:
            from faster_whisper.vad import get_vad_model

            self.model = get_vad_model()
            session = getattr(self.model, "session", None)
            if session is not None:
                # Pin this optimization to the installed Silero v6 signature.
                # Other compatible VAD implementations retain their public API.
                names = {item.name for item in session.get_inputs()}
                if names == {"input", "h", "c"}:
                    self._streaming_session = session
        except (ImportError, RuntimeError, OSError, ValueError) as exc:
            self.model = None
            self.error = str(exc)
        self.available = self.model is not None

    def _highpass(self, audio):
        """Remove DC and low fan/handling rumble without a block boundary jump."""
        import numpy as np

        result = np.empty_like(audio)
        # Short vectorized recurrences avoid a Python loop for every sample and
        # keep the inverse exponential bounded even for long test recordings.
        for start in range(0, len(audio), 512):
            block = audio[start:start + 512].astype(np.float64)
            delta = np.diff(block, prepend=self._last_input)
            weights = self._highpass_alpha ** np.arange(1, len(block) + 1)
            output = weights * (self._last_output + np.cumsum(delta / weights))
            result[start:start + len(block)] = output
            self._last_input = float(block[-1])
            self._last_output = float(output[-1])
        return result

    def _probabilities(self, frames):
        import numpy as np

        if self._streaming_session is not None:
            contexts = np.concatenate((self._context[None, :], frames[:-1, -64:]), axis=0)
            inputs = np.concatenate((contexts, frames), axis=1)
            scores, self._h, self._c = self._streaming_session.run(
                None, {"input": inputs, "h": self._h, "c": self._c}
            )
            self._context = frames[-1, -64:].copy()
            return np.asarray(scores).reshape(-1)
        # Compatibility for public-callable VAD versions. Only this fallback
        # replays a short history, and old probabilities never drive endpointing.
        self.audio = np.concatenate((self.audio, frames.reshape(-1)))[-8192:]
        return np.asarray(self.model(self.audio)).reshape(-1)[-len(frames):]

    def _reduce_noise(self, audio):
        """Learn stationary noise only in confidently non-speech blocks.

        Attenuation is deliberately mild (at most about 4 dB), so an uncertain
        first syllable or a quiet negation stays in the recognizer's pre-roll.
        This is not source separation or cancellation of other people's speech.
        """
        import numpy as np

        if not len(audio):
            return audio
        spectrum = np.fft.rfft(audio)
        power = np.abs(spectrum) ** 2
        if self._noise_power is None or len(self._noise_power) != len(power):
            self._noise_power = np.zeros_like(power)
        if not self.active and self.score < 0.12:
            # About one second of adaptation at the usual 40/100 ms blocks.
            rate = 1 - math.exp(-len(audio) / self.sample_rate / 0.8)
            self._noise_power += rate * (power - self._noise_power)
        gain = np.sqrt(np.maximum(0.65 ** 2, 1 - self._noise_power / (power + 1e-12)))
        return np.fft.irfft(spectrum * gain, n=len(audio)).astype(np.float32)

    def __call__(self, audio):
        import numpy as np

        samples = np.asarray(audio, dtype=np.float32).reshape(-1)
        samples = np.nan_to_num(samples, nan=0.0, posinf=0.0, neginf=0.0)
        clean = self._highpass(np.clip(samples, -1.0, 1.0))
        self._pending = np.concatenate((self._pending, clean))
        count = len(self._pending) // self.frame_samples * self.frame_samples
        if count:
            frames = self._pending[:count].reshape(-1, self.frame_samples)
            self._pending = self._pending[count:].copy()
            if self.available:
                try:
                    for probability in self._probabilities(frames):
                        self.score = float(probability) if np.isfinite(probability) else 0.0
                        if self.active:
                            self.active = self.score >= 0.28
                            self._onset_frames = 0
                        else:
                            onset = 0.65 if self.wake_mode else 0.45
                            self._onset_frames = self._onset_frames + 1 if self.score >= onset else 0
                            # Once a phrase is confirmed, a new strong frame
                            # after a brief word/comma pause resumes it at once.
                            # Requiring a second onset here could expire the
                            # endpoint while the next word has already begun.
                            resuming = self._frames_since_speech is not None and self._frames_since_speech < 15
                            self.active = self._onset_frames >= (3 if self.wake_mode else 2) or (resuming and self.score >= onset)
                        if self.active:
                            self._frames_since_speech = 0
                        elif self._frames_since_speech is not None:
                            self._frames_since_speech += 1
                except Exception as exc:
                    # A broken backend must not turn fan/click energy into a
                    # command. Expose the failure for callers to report/retry.
                    self.available = False
                    self.error = str(exc)
                    log.warning("Speech activity backend unavailable: %s", exc)
            if not self.available:
                self.active = False
                self.score = 0.0
        self.filtered = self._reduce_noise(clean)
        return self.active if len(samples) else False


class SpeechEndpoint:
    """Audio-clock endpoint; processing delays do not lengthen the pause.

    Brief isolated bursts do not accumulate into a sentence. Recording owners
    retain their pre-roll themselves, including audio before ``heard_voice``.
    """

    def __init__(self, sample_rate=16000, silence_ms=360, min_speech_ms=120):
        if sample_rate <= 0 or silence_ms <= 0 or min_speech_ms <= 0:
            raise ValueError("Endpoint durations and sample rate must be positive")
        self.sample_rate = sample_rate
        self._silence_limit = math.ceil(sample_rate * silence_ms / 1000)
        self._speech_minimum = math.ceil(sample_rate * min_speech_ms / 1000)
        self._burst_gap = math.ceil(sample_rate * 200 / 1000)
        self._speech_samples = 0
        self._silence_samples = 0
        self.heard_voice = False
        self.ended = False

    @property
    def silence_ms(self):
        return self._silence_samples * 1000 / self.sample_rate

    @property
    def speech_ms(self):
        return self._speech_samples * 1000 / self.sample_rate

    def feed(self, voiced, n_samples):
        if n_samples < 0:
            raise ValueError("Sample count cannot be negative")
        if self.ended or not n_samples:
            return self.ended
        if voiced:
            self._speech_samples += n_samples
            self._silence_samples = 0
            self.heard_voice = self.heard_voice or self._speech_samples >= self._speech_minimum
        else:
            self._silence_samples += n_samples
            if not self.heard_voice and self._silence_samples >= self._burst_gap:
                self._speech_samples = 0
            self.ended = self.heard_voice and self._silence_samples >= self._silence_limit
        return self.ended
