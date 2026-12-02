"""Synthetic audio only: no microphone, speakers, account, or network access."""
from threading import Event
from types import SimpleNamespace
from unittest.mock import Mock

import numpy as np
import pytest

from doai.services.barge_in import BLOCK, RATE, BargeInMonitor, EchoGate, ReferenceResampler


def stream(gate, microphone, reference):
    results = []
    for offset in range(0, len(microphone), BLOCK):
        results.append(gate.process(microphone[offset:offset + BLOCK], reference[offset:offset + BLOCK]))
    return results


def test_delayed_volume_scaled_playback_never_interrupts():
    random = np.random.default_rng(26)
    reference = random.normal(0, .08, RATE * 3).astype(np.float32)
    delay = 1237  # Deliberately not a packet boundary.
    microphone = np.concatenate((np.zeros(delay), reference[:-delay] * .38)).astype(np.float32)
    microphone += random.normal(0, .0004, len(microphone))
    results = stream(EchoGate(), microphone, reference)
    assert not any(near for near, _ in results)
    assert np.sqrt(np.mean(np.concatenate([audio for _, audio in results[20:]]) ** 2)) < .001


def test_independent_user_speech_interrupts_and_retains_first_syllable():
    random = np.random.default_rng(31)
    reference = random.normal(0, .05, RATE * 3).astype(np.float32)
    delay = 900
    echo = np.concatenate((np.zeros(delay), reference[:-delay] * .3)).astype(np.float32)
    user = np.zeros_like(echo)
    user[RATE:RATE * 2] = random.normal(0, .045, RATE)
    results = stream(EchoGate(), echo + user, reference)
    detections = [index for index, (near, _) in enumerate(results) if near]
    assert detections
    assert RATE // BLOCK <= detections[0] <= RATE // BLOCK + 3
    recovered = np.concatenate([audio for _, audio in results])
    assert np.corrcoef(recovered[RATE:RATE * 2], user[RATE:RATE * 2])[0, 1] > .97


def test_headphones_allow_near_speech_while_render_reference_is_loud():
    random = np.random.default_rng(5)
    reference = random.normal(0, .15, RATE * 2).astype(np.float32)
    microphone = np.zeros_like(reference)
    microphone[RATE:] = random.normal(0, .025, RATE)
    results = stream(EchoGate(), microphone, reference)
    assert any(near for near, _ in results[RATE // BLOCK:])
    assert not any(near for near, _ in results[:RATE // BLOCK])


def test_speech_during_initial_calibration_is_not_learned_as_background():
    random = np.random.default_rng(55)
    reference = random.normal(0, .1, RATE).astype(np.float32)
    microphone = random.normal(0, .03, RATE).astype(np.float32)
    results = stream(EchoGate(), microphone, reference)
    assert any(near for near, _ in results[8:12])


def test_moderate_room_reflections_are_rejected():
    random = np.random.default_rng(77)
    reference = random.normal(0, .08, RATE * 3).astype(np.float32)
    microphone = np.zeros_like(reference)
    for delay, gain in [(987, .4), (1010, .09), (1104, .04)]:
        microphone[delay:] += reference[:-delay] * gain
    results = stream(EchoGate(), microphone, reference)
    assert not any(near for near, _ in results)


def test_fan_noise_and_single_click_do_not_form_three_speech_blocks():
    reference = np.zeros(RATE * 2, dtype=np.float32)
    microphone = np.full_like(reference, .001)
    microphone[RATE] = .5
    detections = [near for near, _ in stream(EchoGate(), microphone, reference)]
    assert sum(detections) <= 1  # The worker requires three speech packets.


def test_reference_resampling_is_continuous_across_irregular_packets():
    source = np.sin(np.arange(48001) * .05).astype(np.float32)
    whole = ReferenceResampler(48000).feed(source)
    split = ReferenceResampler(48000)
    pieces = [split.feed(source[start:start + 517]) for start in range(0, len(source), 517)]
    assert np.allclose(np.concatenate(pieces), whole)


def test_stop_discards_queued_interruption_and_result(qt_app):
    monitor = BargeInMonitor()
    monitor.active = True
    token = monitor.generation
    interrupted, recognized, failed, finished = Mock(), Mock(), Mock(), Mock()
    monitor.interrupted.connect(interrupted)
    monitor.recognized.connect(recognized)
    monitor.failed.connect(failed)
    monitor.finished.connect(finished)
    monitor.stop()
    monitor._on_interrupt(token)
    monitor._on_result(token, 'old command')
    monitor._on_error(token, 'voice_barge_unavailable')
    monitor._on_finished(token)
    assert not monitor.active and not monitor.capturing
    for callback in (interrupted, recognized, failed, finished):
        callback.assert_not_called()


def test_start_replaces_cancel_token_without_reusing_worker_state(qt_app, monkeypatch):
    threads = []
    class Worker:
        def __init__(self, **kwargs):
            self.args = kwargs['args']
            threads.append(self)
        def start(self):
            pass
    monkeypatch.setattr('doai.services.barge_in.threading.Thread', Worker)
    monitor = BargeInMonitor()
    first = monitor.start('kk')
    cancelled = monitor.cancelled
    second = monitor.start('ru')
    assert cancelled.is_set() and second != first
    assert threads[0].args == (first, 'kk', cancelled)
    assert threads[1].args == (second, 'ru', monitor.cancelled)
    monitor._on_interrupt(first)
    assert not monitor.capturing
    monitor._on_interrupt(second)
    assert monitor.capturing
    monitor.stop()


def test_missing_loopback_fails_without_opening_a_microphone(qt_app, monkeypatch):
    from doai import platform_win
    from doai.services import speech_activity
    import sounddevice
    monitor = BargeInMonitor()
    monitor.active = True
    failed = Mock()
    monitor.failed.connect(failed)
    monkeypatch.setattr(speech_activity, 'SpeechActivity', lambda: Mock())
    monkeypatch.setattr(platform_win, 'LoopbackCapture', Mock(side_effect=OSError('private device')))
    microphone = Mock()
    monkeypatch.setattr(sounddevice, 'InputStream', microphone)
    monitor._run(monitor.generation, 'auto', Event())
    microphone.assert_not_called()
    failed.assert_called_once_with(monitor.generation, 'voice_barge_unavailable')
    assert not monitor.active


@pytest.mark.parametrize('filtered_gain', [1.0, 0.7])
def test_one_mic_stream_spans_interruption_and_transcription(qt_app, monkeypatch, filtered_gain):
    from doai import local_voice, platform_win
    from doai.services import speech_activity
    import sounddevice
    random = np.random.default_rng(41)
    utterance = random.normal(0, .05, BLOCK * 12).astype(np.float32)
    microphone_audio = np.concatenate((np.zeros(BLOCK * 12), utterance, np.zeros(BLOCK * 30)))
    position = [0]
    class Microphone:
        def __enter__(self):
            return self
        def __exit__(self, *_):
            pass
        def read(self, count):
            start = position[0]
            position[0] += count
            assert position[0] <= len(microphone_audio)
            return microphone_audio[start:position[0], None], False
    class Reference(Microphone):
        format = SimpleNamespace(contents=SimpleNamespace(nSamplesPerSec=RATE))
        def read(self):
            return np.zeros(BLOCK, dtype=np.float32)
    microphone = Mock(return_value=Microphone())
    monkeypatch.setattr(sounddevice, 'InputStream', microphone)
    monkeypatch.setattr(platform_win, 'LoopbackCapture', Reference)
    activity_calls = []
    def activity(audio):
        activity_calls.append(audio.copy())
        activity.filtered = audio * filtered_gain
        return True
    monkeypatch.setattr(speech_activity, 'SpeechActivity', lambda: activity)
    monkeypatch.setattr('doai.services.barge_in.time.monotonic', lambda: position[0] / RATE)
    transcribe = Mock(return_value='тоқта')
    monkeypatch.setattr(local_voice, 'transcribe', transcribe)
    monitor = BargeInMonitor()
    monitor.active = True
    events = []
    monitor.interrupted.connect(lambda _: events.append('interrupt'))
    monitor.recognized.connect(lambda _, text: events.append(text))
    monitor._run(monitor.generation, 'auto', Event())
    assert events == ['interrupt', 'тоқта']
    microphone.assert_called_once()
    captured = transcribe.call_args.args[0]
    # The whole first packet precedes trigger confirmation, but is retained.
    onset = np.flatnonzero(abs(captured) > .0001)[0]
    assert np.allclose(captured[onset:onset + len(utterance)], utterance * filtered_gain)
    # Every packet advances VAD, even when the echo gate says it is not near
    # speech. Endpointing counts nine 40 ms silent packets, independent of CPU.
    assert len(activity_calls) == position[0] // BLOCK == 12 + 12 + 9
    assert not monitor.active and not monitor.capturing


def test_missing_speech_backend_fails_before_microphone_access(qt_app, monkeypatch):
    from doai import platform_win
    from doai.services import speech_activity
    import sounddevice

    monitor = BargeInMonitor()
    monitor.active = True
    failed = Mock()
    monitor.failed.connect(failed)
    monkeypatch.setattr(speech_activity, 'SpeechActivity', lambda: SimpleNamespace(available=False))
    microphone, reference = Mock(), Mock()
    monkeypatch.setattr(sounddevice, 'InputStream', microphone)
    monkeypatch.setattr(platform_win, 'LoopbackCapture', reference)
    monitor._run(monitor.generation, 'auto', Event())
    microphone.assert_not_called()
    reference.assert_not_called()
    failed.assert_called_once_with(monitor.generation, 'voice_barge_unavailable')
