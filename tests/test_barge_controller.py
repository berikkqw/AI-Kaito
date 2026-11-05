"""Controller interruption checks without opening audio devices or calling AI."""
from threading import Event
from unittest.mock import Mock, patch

import pytest

from test_voice_commands import bridge
from doai.services.voice_text import VoiceText


@pytest.fixture
def talking(bridge):
    b = bridge
    b.config.barge_in_enabled = True
    b.voice_only = True
    b.level = 1
    b.mood = 'speaking'
    b.speech = Mock()
    b.clone_speech.stop = Mock()
    b.natural_speech.stop = Mock()
    b.speak = Mock()
    b.send = Mock()
    b.start_capture = Mock()
    b.run_job = Mock()
    b.barge_monitor.active = True
    b.barge_generation = b.barge_monitor.generation
    yield b
    b.barge_monitor.release()
    b.natural_speech.release()


def interrupt(b):
    generation = b.barge_generation
    assert b.barge_monitor._mark_capturing(generation)
    b.on_barge_interrupted(generation)
    return generation


def test_interruption_invalidates_old_voice_turn_and_never_repeats_ack(talking):
    b = talking
    old_cancel = b.voice_cancel
    old_callback = Mock()
    b.speech_callback = old_callback
    b.voice_ack_pending = b.voice_wake_pending = b.wake_followup = True
    b.followup_capture = True
    token = interrupt(b)
    assert old_cancel.is_set() and b.voice_cancel is not old_cancel
    assert b.speech_callback is None and b.recording and b.busy
    assert b.voice_only and b.mood == 'listening' and b.level == 1
    assert not any((b.voice_ack_pending, b.voice_wake_pending, b.wake_followup, b.followup_capture))
    b.speech.stop.assert_called_once()
    b.speak.assert_not_called()
    b.start_capture.assert_not_called()  # The monitor still owns the same stream.
    assert b.barge_monitor.current(token)
    b.clone_finished(False)  # A stop-induced TTS callback must not end capture.
    old_callback.assert_not_called()
    assert b.barge_interrupted and b.barge_generation == token


def test_utterance_is_submitted_once_without_enter_or_extra_listening_message(talking):
    b = talking
    token = interrupt(b)
    text = VoiceText('YouTube аш', 'kk')
    b.on_barge_recognized(token, text)
    b.on_barge_recognized(token, text)
    b.on_barge_finished(token)
    b.send.assert_called_once_with(text, spoken=True)
    b.speak.assert_not_called()
    assert not b.recording and not b.busy and b.barge_generation is None


def test_empty_interruption_closes_quietly_without_transcribing_into_chat(talking):
    b = talking
    token = interrupt(b)
    b.on_barge_recognized(token, '')
    assert not b.voice_only and not b.recording and not b.busy and b.level == 0
    b.send.assert_not_called()
    b.speak.assert_not_called()


def test_detected_user_audio_wins_over_a_queued_tts_completion(talking):
    b = talking
    callback = Mock()
    b.speech_callback = callback
    # Worker has detected speech, but its queued Qt signal has not run yet.
    assert b.barge_monitor._mark_capturing(b.barge_generation)
    assert not b.barge_interrupted
    b.clone_finished(True)
    assert b.barge_interrupted and b.recording and b.barge_monitor.active
    callback.assert_not_called()


def test_normal_tts_completion_stops_monitor_and_calls_followup_once(talking):
    b = talking
    callback = Mock()
    b.speech_callback = callback
    b.clone_finished(True)
    b.clone_finished(True)
    callback.assert_called_once_with(True)
    assert not b.barge_monitor.active and b.barge_generation is None


def test_stop_button_cancels_monitor_and_discards_queued_text(talking):
    b = talking
    token = interrupt(b)
    b.action('voice_stop')
    b.on_barge_recognized(token, 'Open YouTube')
    assert not b.barge_monitor.active and not b.recording and not b.busy
    assert b.barge_generation is None
    b.send.assert_not_called()
    b.speak.assert_not_called()


def test_collapse_cancels_pending_interruption_and_hides_voice_skin(talking):
    b = talking
    token = interrupt(b)
    b.action('collapse')
    b.on_barge_recognized(token, 'Open YouTube')
    assert not b.barge_monitor.active and not b.recording and not b.busy
    assert not b.voice_only and b.wake_paused
    b.send.assert_not_called()


@pytest.mark.parametrize('preference', ['voice_enabled', 'barge_in_enabled'])
def test_disabled_preference_discards_new_detection(talking, preference):
    b = talking
    setattr(b.config, preference, False)
    b.on_barge_interrupted(b.barge_generation)
    assert not b.barge_monitor.active and not b.recording
    b.speech.stop.assert_not_called()


def test_disabling_voice_during_capture_discards_result_and_unlocks_ui(talking):
    b = talking
    token = interrupt(b)
    b.config.voice_enabled = False
    b.on_barge_recognized(token, 'Open YouTube')
    assert not b.busy and not b.recording and not b.voice_only
    b.send.assert_not_called()


def test_failure_during_capture_closes_without_speaking_an_error(talking):
    b = talking
    token = interrupt(b)
    b.on_barge_failed(token, 'voice_barge_unavailable')
    b.on_barge_recognized(token, 'Open YouTube')
    assert not b.barge_monitor.active and not b.busy and not b.recording
    assert b.voice_status == 'voice_barge_unavailable' and not b.voice_only
    b.send.assert_not_called()
    b.speak.assert_not_called()


def test_camera_conversation_keeps_ownership_and_receives_interrupted_phrase(talking):
    b = talking
    call = b.conversation_service
    call.active = True
    call.owns_turn = True
    call.generation = 17
    old_cancel = call.cancel
    call.ask = Mock()
    call.listen = Mock()
    token = interrupt(b)
    assert old_cancel.is_set() and call.generation == 18
    assert call.phase == 'call_listening' and call.active
    b.on_barge_recognized(token, VoiceText('What is this?', 'en'))
    call.ask.assert_called_once_with('What is this?', 18)
    assert b.busy and not b.recording
    b.send.assert_not_called()
    b.speak.assert_not_called()


def test_camera_conversation_resumes_listening_on_empty_interruption(talking):
    b = talking
    call = b.conversation_service
    call.active = call.owns_turn = True
    call.ask = Mock()
    call.listen = Mock()
    token = interrupt(b)
    b.on_barge_recognized(token, '')
    call.listen.assert_called_once_with(call.generation)
    call.ask.assert_not_called()


def test_start_waits_for_wake_worker_and_observes_cancellation(talking):
    b = talking
    b.barge_monitor.stop()
    b.barge_generation = None
    b.barge_monitor.start = Mock(return_value=999)
    b.barge_armed = True
    b.wake_active = True
    with patch('doai.island.QTimer.singleShot') as timer:
        b.start_barge()
        b.barge_monitor.start.assert_not_called()
        callback = timer.call_args.args[1]
        b.stop_speech()
        b.wake_active = False
        callback()
    b.barge_monitor.start.assert_not_called()


def test_manual_capture_waits_for_interruption_mic_to_close_and_cancels_retry(talking):
    from doai.island import IslandController
    b = talking
    b.barge_monitor._microphone_busy.set()
    with patch('doai.local_voice.available', return_value=True), patch('doai.island.QTimer.singleShot') as timer:
        IslandController.start_capture(b, 'wake_chat')
        assert not b.recording
        b.run_job.assert_not_called()
        callback = timer.call_args.args[1]
        b.voice_cancel.set()
        b.barge_monitor._microphone_busy.clear()
        callback()
    b.start_capture.assert_not_called()
