"""No microphone or network: streaming VAD/endpoint and noise regressions."""
from types import SimpleNamespace

import numpy as np
import pytest

from doai.services.speech_activity import SpeechActivity, SpeechEndpoint


class FakeSession:
    def __init__(self, scores):
        self.scores = iter(scores)
        self.calls = []

    def get_inputs(self):
        return [SimpleNamespace(name=name) for name in ("input", "h", "c")]

    def run(self, output_names, inputs):
        self.calls.append({name: value.copy() for name, value in inputs.items()})
        scores = np.asarray([next(self.scores) for _ in inputs["input"]], dtype=np.float32)
        return scores, inputs["h"] + 1, inputs["c"] + 2


def detector(monkeypatch, scores):
    from faster_whisper import vad

    session = FakeSession(scores)
    monkeypatch.setattr(vad, "get_vad_model", lambda: SimpleNamespace(session=session))
    return SpeechActivity(), session


def test_only_new_frames_are_inferred_with_previous_context_and_state(monkeypatch):
    gate, session = detector(monkeypatch, [0.9] * 20)
    audio = np.sin(np.arange(640) * 0.15).astype(np.float32) * 0.02
    for _ in range(4):
        gate(audio)
    assert [len(call["input"]) for call in session.calls] == [1, 1, 1, 2]
    assert sum(len(call["input"]) for call in session.calls) == 5
    np.testing.assert_allclose(session.calls[1]["input"][0, :64], session.calls[0]["input"][-1, -64:])
    assert np.all(session.calls[1]["h"] == 1)
    assert np.all(session.calls[1]["c"] == 2)


def test_two_frame_onset_rejects_isolated_burst_without_silence_hangover(monkeypatch):
    gate, _ = detector(monkeypatch, [0.9, 0.0, 0.9, 0.9, 0.0])
    block = np.ones(512, dtype=np.float32) * 0.02
    assert [gate(block) for _ in range(5)] == [False, False, False, True, False]
    assert gate.score == 0.0


def test_wake_mode_rejects_weak_music_like_activity_but_accepts_sustained_speech(monkeypatch):
    gate, _ = detector(monkeypatch, [.5, .6, .55, .9, .9, .9])
    gate.wake_mode = True
    block = np.ones(512, dtype=np.float32) * .02
    assert [gate(block) for _ in range(6)] == [False, False, False, False, False, True]


def test_shared_model_keeps_per_microphone_state(monkeypatch):
    first, session = detector(monkeypatch, [0.8] * 4)
    second = SpeechActivity()
    first(np.zeros(512, dtype=np.float32))
    second(np.zeros(512, dtype=np.float32))
    first(np.zeros(512, dtype=np.float32))
    assert [float(call["h"][0, 0, 0]) for call in session.calls] == [0, 0, 1]


def test_next_word_resumes_on_its_first_strong_frame_before_endpoint(monkeypatch):
    gate, _ = detector(monkeypatch, [0.9, 0.9] + [0.0] * 10 + [0.9])
    block = np.zeros(512, dtype=np.float32)
    states = [gate(block) for _ in range(13)]
    assert states[:2] == [False, True]
    assert states[2:12] == [False] * 10
    assert states[-1]  # A word after a 320ms pause is not delayed another32ms.


def test_missing_vad_does_not_use_noise_energy_as_speech(monkeypatch):
    from faster_whisper import vad

    def unavailable():
        raise RuntimeError("model unavailable")

    monkeypatch.setattr(vad, "get_vad_model", unavailable)
    gate = SpeechActivity()
    assert not gate.available
    assert not gate(np.random.default_rng(8).normal(0, 0.15, 1600))
    assert gate.error == "model unavailable"


def test_failed_vad_is_exposed_and_fails_closed(monkeypatch):
    gate, _ = detector(monkeypatch, [])
    assert not gate(np.ones(1600, dtype=np.float32) * 0.1)
    assert not gate.available


def test_highpass_is_continuous_across_different_input_boundaries(monkeypatch):
    first, _ = detector(monkeypatch, [0.0] * 100)
    second = SpeechActivity()
    signal = np.random.default_rng(4).normal(0, 0.02, 8000).astype(np.float32)
    together = first._highpass(signal)
    separate = np.concatenate([second._highpass(block) for block in np.array_split(signal, 20)])
    np.testing.assert_allclose(separate, together, atol=1e-7)


def test_noise_reduction_preserves_length_and_quiet_syllable_energy(monkeypatch):
    gate, _ = detector(monkeypatch, [0.0] * 200)
    t = np.arange(1600) / 16000
    noisy = (0.05 * np.sin(2 * np.pi * 300 * t)).astype(np.float32)
    for _ in range(20):
        gate(noisy)
    quiet = noisy * 0.05
    gate(quiet)
    assert gate.filtered.shape == quiet.shape
    assert gate.filtered.dtype == np.float32
    # A quiet word must not be zeroed by an amplitude noise gate, even when the
    # learned noise occupies its band and the VAD has not recognized it yet.
    assert np.linalg.norm(gate.filtered) > 0.60 * np.linalg.norm(quiet)


def test_highpass_reduces_low_rumble_but_retains_speech_band(monkeypatch):
    low, _ = detector(monkeypatch, [0.0] * 100)
    high = SpeechActivity()
    t = np.arange(16000) / 16000
    low_audio = (0.1 * np.sin(2 * np.pi * 20 * t)).astype(np.float32)
    high_audio = (0.1 * np.sin(2 * np.pi * 300 * t)).astype(np.float32)
    assert np.linalg.norm(low._highpass(low_audio)[1000:]) < 0.30 * np.linalg.norm(low_audio[1000:])
    assert np.linalg.norm(high._highpass(high_audio)[1000:]) > 0.90 * np.linalg.norm(high_audio[1000:])


def test_invalid_and_empty_audio_never_produces_nonfinite_output(monkeypatch):
    gate, _ = detector(monkeypatch, [0.0] * 10)
    assert not gate(np.array([], dtype=np.float32))
    assert not gate(np.tile([np.nan, np.inf, -np.inf, 0.0], 160))
    assert np.isfinite(gate.filtered).all()


def test_endpoint_waits_for_sustained_speech_and_360ms_pause():
    endpoint = SpeechEndpoint()
    for _ in range(200):
        assert not endpoint.feed(False, 640)
    assert not endpoint.heard_voice
    for _ in range(3):
        assert not endpoint.feed(True, 640)
    assert endpoint.heard_voice
    for _ in range(8):
        assert not endpoint.feed(False, 640)
    assert endpoint.silence_ms == 320
    assert endpoint.feed(False, 640)
    assert endpoint.silence_ms == 360


def test_short_pause_preserves_sentence_and_isolated_clicks_do_not_accumulate():
    endpoint = SpeechEndpoint()
    for _ in range(8):
        endpoint.feed(True, 640)
        endpoint.feed(False, 3200)
    assert not endpoint.heard_voice
    assert not endpoint.ended
    endpoint.feed(True, 1920)
    endpoint.feed(False, 3200)
    assert not endpoint.feed(True, 640)
    assert endpoint.silence_ms == 0
    assert not endpoint.feed(False, 5120)
    assert endpoint.feed(False, 640)


@pytest.mark.parametrize("kind", ["fan", "white", "clicks"])
def test_real_silero_rejects_synthetic_background_noise(kind):
    gate = SpeechActivity()
    assert gate.available
    rng = np.random.default_rng(10)
    t = np.arange(48000) / 16000
    audio = rng.normal(0, 0.005, len(t))
    if kind == "fan":
        audio += 0.08 * np.sin(2 * np.pi * 50 * t) + 0.015 * np.sin(2 * np.pi * 120 * t)
    elif kind == "white":
        audio += rng.normal(0, 0.02, len(t))
    else:
        audio[::8000] += 0.8
    assert not any(gate(audio[i:i + 640]) for i in range(0, len(audio), 640))
