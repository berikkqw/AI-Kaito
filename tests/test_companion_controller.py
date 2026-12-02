"""Companion turn tests use fake speech/recognition and never open a microphone."""
import json
from threading import Event
from unittest.mock import Mock, patch

import pytest
from PySide6.QtCore import QLocale

from test_voice_commands import bridge
from doai.services.voice_text import VoiceText


@pytest.fixture
def companion(bridge):
    b = bridge
    b.config.companion_enabled = True
    b.config.natural_voice_consent = False
    b.config.tts_voice = 'system'
    b.config.speak_answers = False
    b.blocked_voice_agents = lambda: set()
    b.provider = Mock(last_error_type='', supports_stream=False)
    b.provider.history = []
    b.provider.reply.return_value = 'Hello. How was your day?'
    b.speak = Mock()
    b.refresh_notes = Mock()
    jobs = []
    b.run_job = lambda *args: jobs.append(args)
    b.test_jobs = jobs
    yield b
    b.reaction_timer.stop()
    b.natural_speech.release()


def finish_reply(b):
    work, done = b.test_jobs.pop(0)[:2]
    done(work())


def test_conversation_continues_after_speech_without_an_extra_ack(companion):
    b = companion
    timers = []
    b.start_capture = Mock()
    with patch('doai.island.QTimer.singleShot', side_effect=lambda ms, fn: timers.append((ms, fn))):
        b.send(VoiceText('How was your day?', 'en'), spoken=True)
        finish_reply(b)
        assert b.companion_turn and b.speak.call_count == 1
        b.start_capture.assert_not_called()
        b.speak.call_args.args[1](True)
        followups = [fn for ms, fn in timers if ms == 350]
        assert len(followups) == 1 and b.wake_followup
        followups[0]()
    b.start_capture.assert_called_once_with('wake_chat')
    assert b.followup_capture and b.speak.call_count == 1
    assert b.speak.call_args.args[0] == 'Hello. How was your day?'


def test_direct_command_closes_after_answer_instead_of_listening_again(companion):
    b = companion
    b.command_service.execute = Mock(return_value='YouTube opened.')
    b.start_capture = Mock()
    timers = []
    with patch('doai.island.QTimer.singleShot', side_effect=lambda ms, fn: timers.append((ms, fn))):
        b.send(VoiceText('Open YouTube', 'en'), spoken=True)
        finish_reply(b)
        b.speak.call_args.args[1](True)
    assert not b.companion_turn and not b.voice_only and b.level == 0
    assert all(ms != 350 for ms, _ in timers)
    b.start_capture.assert_not_called()
    b.provider.reply.assert_not_called()


@pytest.mark.parametrize('change', ['disabled', 'paused', 'cancelled', 'closing'])
def test_delayed_followup_rechecks_cancel_and_preferences(companion, change):
    b = companion
    b.companion_turn = True
    b.start_capture = Mock()
    timers = []
    with patch('doai.island.QTimer.singleShot', side_effect=lambda ms, fn: timers.append(fn)):
        b.speak_voice_answer('Hello')
        b.speak.call_args.args[1](True)
    if change == 'disabled': b.config.companion_enabled = False
    elif change == 'paused': b.wake_paused = True
    elif change == 'cancelled': b.voice_cancel.set()
    else: b._closing = True
    for callback in timers: callback()
    b.start_capture.assert_not_called()


def test_silent_followup_returns_to_wake_mode_without_error_speech(companion):
    b = companion
    b.companion_turn = True
    b.followup_capture = True
    b.send = Mock()
    with patch('doai.local_voice.available', return_value=True):
        b.start_capture('wake_chat')
    assert b.recording
    b.test_jobs.pop(0)[1]('')
    assert not b.recording and not b.busy and not b.companion_turn
    assert not b.voice_only and b.level == 0
    b.send.assert_not_called()
    b.speak.assert_not_called()


def test_stop_button_discards_pending_followup_transcript(companion):
    b = companion
    b.companion_turn = True
    b.followup_capture = True
    b.send = Mock()
    with patch('doai.local_voice.available', return_value=True):
        b.start_capture('wake_chat')
    finished = b.test_jobs.pop(0)[1]
    b.action('voice_stop')
    finished(VoiceText('Open YouTube', 'en'))
    b.send.assert_not_called()
    assert not b.companion_turn and not b.recording


def test_failed_followup_microphone_does_not_create_an_error_retry_loop(companion):
    b = companion
    b.companion_turn = True
    b.followup_capture = True
    with patch('doai.local_voice.available', return_value=True):
        b.start_capture('wake_chat')
    failed = b.test_jobs.pop(0)[3]
    b.start_capture = Mock()
    with patch('doai.island.QTimer.singleShot') as timer:
        failed('voice_error')
        assert not b.companion_turn and not b.followup_capture
        b.speak.call_args.args[1](True)
    b.start_capture.assert_not_called()
    timer.assert_not_called()


def test_cancelled_followup_failure_does_not_start_speech(companion):
    b = companion
    b.companion_turn = True
    b.followup_capture = True
    with patch('doai.local_voice.available', return_value=True):
        b.start_capture('wake_chat')
    failed = b.test_jobs.pop(0)[3]
    b.voice_cancel.set()
    failed('voice_error')
    b.speak.assert_not_called()


def test_wake_shutdown_retry_cannot_reopen_mic_after_collapse(companion):
    b = companion
    b.wake_active = True
    b.companion_turn = True
    b.followup_capture = True
    retries = []
    with patch('doai.local_voice.available', return_value=True), patch('doai.island.QTimer.singleShot', side_effect=lambda ms, fn: retries.append(fn)):
        b.start_capture('wake_chat')
        assert retries and not b.recording
        b.action('collapse')
        b.wake_active = False
        for callback in retries: callback()
    assert not b.recording and not b.test_jobs


def test_wake_listener_waits_while_natural_tts_is_loading(companion):
    b = companion
    b.mood = 'thinking'
    b.natural_speech.active = True
    try:
        with patch('doai.local_voice.available', return_value=True):
            b.start_wake()
        assert not b.wake_active and not b.test_jobs
    finally:
        b.natural_speech.active = False


def test_spoken_stop_intent_is_local_and_does_not_restart_capture(companion):
    b = companion
    b.start_capture = Mock()
    timers = []
    with patch('doai.island.QTimer.singleShot', side_effect=lambda ms, fn: timers.append((ms, fn))):
        b.send(VoiceText('Stop listening', 'en'), spoken=True)
        finish_reply(b)
        b.speak.call_args.args[1](True)
    assert not b.companion_turn and not b.voice_only
    assert all(ms != 350 for ms, _ in timers)
    b.provider.reply.assert_not_called()


def test_poke_animates_without_interrupting_current_work(companion):
    b = companion
    b.busy = True
    b.recording = True
    b.mood = 'listening'
    b.speech_callback = callback = Mock()
    cancel, voice_cancel = b.cancelled, b.voice_cancel
    b.action('poke')
    assert b.expression == 'surprised' and b.reaction_serial == 1
    assert b.busy and b.recording and b.mood == 'listening'
    assert b.speech_callback is callback
    assert not cancel.is_set() and not voice_cancel.is_set()
    b.speak.assert_not_called()


@pytest.mark.parametrize('consent', [None, False, 'false', 1])
def test_natural_voice_selection_requires_explicit_boolean_consent(companion, consent):
    b = companion
    b.action('tts_voice', json.dumps(dict(mode='natural', consent=consent)))
    assert b.config.tts_voice == 'system' and not b.config.natural_voice_consent


def test_natural_voice_cannot_send_text_without_saved_consent(companion):
    from doai.island import IslandController
    b = companion
    b.config.tts_voice = 'natural'
    b.config.natural_voice_consent = False
    b.speech = Mock()
    b.speech.availableLocales.return_value = [QLocale('en')]
    b.speech.availableVoices.return_value = []
    b.natural_speech.speak = Mock()
    IslandController.speak(b, 'Local synthetic test.', language='en')
    b.natural_speech.speak.assert_not_called()
    b.speech.say.assert_called_once_with('Local synthetic test.')


def test_private_briefing_stays_out_of_primary_and_fallback_history(companion):
    from doai.services.agent_chat import QuotaReached
    b = companion
    b.config.messenger_services = ['telegram']
    b.messengers.states['telegram'].update(status='connected', error='', chats=[
        dict(id='test', name='Private Test Sender', unread=1, preview='Private message body')])
    primary = b.provider
    primary.history = [dict(role='user', content='Earlier ordinary conversation')]
    with patch('doai.island.QTimer.singleShot'):
        b.send('Who messaged me?', spoken=True)
        finish_reply(b)
    assert 'Private Test Sender' in b.messages[-1]['text']
    assert 'Private message body' not in b.messages[-1]['text']
    assert all(row.get('local_only') for row in b.messages[-2:])
    primary.reply.assert_not_called()
    assert primary.history == [dict(role='user', content='Earlier ordinary conversation')]
    b.test_jobs.clear()
    primary.reply.side_effect = QuotaReached()
    alternative = Mock(last_error_type='')
    alternative.reply.return_value = 'An ordinary answer'
    alternative.history = []
    b.config.active_agent = 'primary'
    with patch('doai.services.agent_router.candidates', return_value=[('other', lambda: alternative, b.config)]), patch('doai.island.QTimer.singleShot'):
        b.send('Tell me something about stars', spoken=True)
        finish_reply(b)
    assert 'Private Test Sender' not in repr(alternative.history)
    assert 'Who messaged me?' not in repr(alternative.history)
    assert 'Private message body' not in repr(alternative.reply.call_args)


def test_startup_briefing_waits_for_active_work_without_touching_provider(companion):
    import time
    b = companion
    b.config.startup_briefing = True
    b.startup_deadline = time.monotonic() + 30
    b.busy = True
    with patch('doai.island.QTimer.singleShot') as timer:
        b.startup_companion()
    timer.assert_called_once()
    b.speak.assert_not_called()
    b.provider.reply.assert_not_called()
