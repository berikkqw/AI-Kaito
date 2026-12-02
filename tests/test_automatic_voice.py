from threading import Event
from unittest.mock import Mock,patch
import pytest
from test_voice_commands import bridge
from doai.services.voice_text import VoiceText,language_of
from doai import local_voice


@pytest.mark.parametrize('text,language,recognized',[('YouTube аш','kk','ru'),('Открой YouTube','ru','kk'),('Open YouTube','en','ru')])
def test_response_uses_selected_speech_language_without_changing_ui(bridge,text,language,recognized):
    b=bridge;b.config.language='ru';b.config.speech_language=language;jobs=[];b.run_job=lambda *args:jobs.append(args);b.speak=Mock()
    b.command_service.execute=Mock(return_value='Done')
    b.send(VoiceText(text,recognized),spoken=True)
    work,done=jobs.pop(0)[:2];done(work())
    assert b.command_service.execute.call_args.args[2]==language
    assert b.speak.call_args.kwargs['language']==language and b.config.language=='ru'
    assert b.voice_only and b.level==1 and not b.page
    b.speak.call_args.args[1](True)
    assert not b.voice_only and b.level==0


def test_verified_name_acknowledges_once_and_does_not_block_command(bridge):
    b=bridge;b.speak=Mock();b.send=Mock();b.start_capture=Mock();b.wake_active=True
    b.wake_heard();b.wake_heard()
    assert b.voice_only and b.voice_wake_pending and not b.page
    assert b.speak.call_count==1 and b.speak.call_args.args[0]=='Тыңдап тұрмын.'
    b.start_capture.assert_not_called()
    b.wake_active=False;b.wake_detected(VoiceText('YouTube аш','kk'))
    b.send.assert_called_once_with('YouTube аш',spoken=True)
    assert not b.voice_wake_pending and not b.wake_followup
    assert b.speak.call_count==1 and b.voice_ack_pending


def test_command_runs_during_ack_then_speaks_queued_result(bridge):
    b=bridge;b.speak=Mock();jobs=[];b.run_job=lambda *args:jobs.append(args)
    b.command_service.execute=Mock(return_value='YouTube ашылды.')
    b.wake_detected('YouTube аш');assert b.speak.call_count==1
    ack_done=b.speak.call_args.args[1]
    work,done=jobs.pop(0)[:2];done(work())
    assert b.command_service.execute.call_count==1 and b.speak.call_count==1
    assert b.voice_answer=='YouTube ашылды.'
    ack_done(True)
    assert b.speak.call_count==2
    assert b.speak.call_args.args[0]=='YouTube ашылды.' and b.voice_answer is None


def test_confirmed_name_alone_acknowledges_once_then_captures(bridge):
    b=bridge;b.speak=Mock();b.start_capture=Mock();b.send=Mock()
    b.wake_heard();assert b.speak.call_count==1
    b.wake_detected('');b.wake_detected('');b.wake_heard()
    assert b.speak.call_count==1 and b.speak.call_args.args[0]=='Тыңдап тұрмын.'
    b.start_capture.assert_not_called();b.send.assert_not_called()
    b.speak.call_args.args[1](True)
    b.start_capture.assert_called_once_with('wake_chat')
    assert not b.voice_ack_pending and not b.voice_wake_pending


@pytest.mark.parametrize('command',['YouTube аш','Открой YouTube','Open YouTube','What time is it?'])
def test_name_with_command_acknowledges_without_delaying_dispatch(bridge,command):
    b=bridge;b.speak=Mock();b.send=Mock();b.start_capture=Mock()
    b.wake_detected(command)
    b.send.assert_called_once_with(command,spoken=True)
    assert b.speak.call_count==1 and b.voice_ack_pending
    b.start_capture.assert_not_called()


def test_ack_can_finish_before_decoder_without_opening_a_second_microphone(bridge):
    b=bridge;b.speak=Mock();b.send=Mock();b.start_capture=Mock()
    b.wake_heard();b.speak.call_args.args[1](True)
    assert b.voice_wake_pending and not b.voice_ack_pending
    b.start_capture.assert_not_called()
    b.wake_detected(VoiceText('YouTube аш','kk'))
    b.send.assert_called_once_with('YouTube аш',spoken=True)
    assert b.speak.call_count==1
    b.start_capture.assert_not_called()


def test_ack_finished_early_then_name_only_starts_capture_once(bridge):
    b=bridge;b.speak=Mock();b.start_capture=Mock()
    b.wake_heard();b.speak.call_args.args[1](True)
    b.start_capture.assert_not_called()
    b.wake_detected('')
    b.start_capture.assert_called_once_with('wake_chat')


def test_cancelled_ack_cannot_play_queued_answer_or_reopen_capture(bridge):
    b=bridge;b.speak=Mock();b.start_capture=Mock();b.send=Mock()
    b.wake_heard();done=b.speak.call_args.args[1]
    b.wake_detected('YouTube аш');b.speak_voice_answer('Done')
    b.action('collapse');done(True)
    assert b.speak.call_count==1 and b.voice_answer is None
    b.start_capture.assert_not_called()


def test_kazakh_negative_transliteration_keeps_kazakh_reply_language():
    from doai.services.voice_text import has_negation
    assert language_of('Kaito, YouTube, Ashpa','ru')=='kk'
    assert has_negation('Kaito, YouTube, Ashpa')


def test_barge_monitor_waits_for_final_name_only_decision(bridge):
    b=bridge;b.barge_armed=True;b.barge_monitor.start=Mock(return_value=123)
    b.voice_wake_pending=True;b.voice_ack_pending=True
    b.start_barge();b.barge_monitor.start.assert_not_called()
    b.voice_wake_pending=False;b.start_barge();b.barge_monitor.start.assert_not_called()
    b.wake_capture_pending=True;b.start_barge()
    b.barge_monitor.start.assert_called_once()
    b.stop_barge()


def test_fixed_ack_prefetch_requires_voice_wake_and_natural_consent(bridge):
    b=bridge;b.integration=True;b.config.voice_enabled=True;b.config.wake_word_enabled=True
    b.config.natural_voice_consent=True;b.config.tts_voice='natural'
    b.natural_speech.warm_acknowledgement=Mock();b.natural_speech.cancel_warmups=Mock()
    try:
        b.prepare_wake_ack();b.natural_speech.warm_acknowledgement.assert_called_once_with('kk',gender=b.effective_config().natural_voice_gender)
        b.natural_speech.warm_acknowledgement.reset_mock()
        b.config.natural_voice_consent=False;b.prepare_wake_ack();b.config.natural_voice_consent=True
        b.config.voice_enabled=False;b.prepare_wake_ack();b.config.voice_enabled=True
        b.config.wake_word_enabled=False;b.prepare_wake_ack();b.config.wake_word_enabled=True
        b.wake_paused=True;b.prepare_wake_ack();b.wake_paused=False
        b.config.tts_voice='system';b.prepare_wake_ack()
        b.natural_speech.warm_acknowledgement.assert_not_called()
        assert b.natural_speech.cancel_warmups.call_count==5
    finally:b.integration=False


@pytest.mark.parametrize('previous_language',['ru','en'])
def test_kaito_greeting_stays_kazakh_after_startup_or_foreign_conversation(bridge,previous_language):
    b=bridge;b.config.language=previous_language;b.voice_language=previous_language;b.speak=Mock();b.send=Mock()
    b.natural_speech.warm_acknowledgement=Mock()
    b.integration=True;b.config.tts_voice='natural';b.config.natural_voice_consent=True;b.config.wake_word_enabled=True
    try:
        b.prepare_wake_ack()
        assert b.natural_speech.warm_acknowledgement.call_args.args==('kk',)
        b.wake_heard()
        assert b.speak.call_args.args[0]=='Тыңдап тұрмын.'
        assert b.speak.call_args.kwargs['language']=='kk'
        b.wake_detected(VoiceText('Open YouTube', 'en'))
        assert b.voice_language=='en' and b.config.language==previous_language
        b.send.assert_called_once_with('Open YouTube',spoken=True)
    finally:b.integration=False


@pytest.mark.parametrize('action,data',[('wake_toggle','{}'),('voice_stop','{}'),('tts_voice','{"mode":"system"}'),('voice_reset','{}')])
def test_cancelled_ack_resets_state_and_next_name_can_wake(bridge,action,data):
    b=bridge;b.speak=Mock();b.start_capture=Mock();b.run_job=Mock()
    b.config.wake_word_enabled=True
    b.wake_detected('');old_done=b.speak.call_args.args[1]
    b.action(action,data)
    assert not b.voice_ack_pending and not b.voice_wake_pending and not b.wake_capture_pending
    if action=='wake_toggle':b.action('wake_toggle')
    b.wake_cancel=Event();b.wake_detected('')
    assert b.speak.call_count==2
    old_done(True);b.start_capture.assert_not_called()
    b.speak.call_args.args[1](True);b.start_capture.assert_called_once_with('wake_chat')


def test_early_ack_does_not_cancel_in_progress_command_decoder(bridge):
    from PySide6.QtCore import QLocale
    b=bridge;b.speech=Mock();b.speech.availableLocales.return_value=[QLocale('en')];b.speech.availableVoices.return_value=[]
    b.voice_wake_pending=True;b.wake_cancel=Event()
    b.speak('Listening',fast=True,language='en')
    assert not b.wake_cancel.is_set()
    b.voice_wake_pending=False
    b.speak('Answer',language='en')
    assert b.wake_cancel.is_set()


def test_cancelled_old_speech_callback_does_not_hide_a_new_turn(bridge):
    b=bridge;b.speak=Mock();b.voice_cancel=Event();b.speak_voice_answer('Old answer')
    callback=b.speak.call_args.args[1];b.voice_cancel.set();b.voice_cancel=Event();b.voice_only=True;b.level=1
    callback(True)
    assert b.voice_only and b.level==1


def test_microphone_auto_sends_and_does_not_emit_review_text(bridge):
    from PySide6.QtTest import QSignalSpy
    b=bridge;jobs=[];b.run_job=lambda *args:jobs.append(args);b.send=Mock();spy=QSignalSpy(b.reviewText)
    with patch('doai.services.voice.record_and_transcribe',return_value=VoiceText('Open YouTube','en')) as record:
        with patch('doai.local_voice.available',return_value=True):b.action('voice')
        assert b.voice_mode=='wake_chat' and b.voice_only
        work,done=jobs.pop(0)[:2];done(work())
    assert record.call_args.args[-1] is True
    b.send.assert_called_once_with('Open YouTube',spoken=True)
    assert spy.count()==0 and not b.page


def test_available_agent_fallback_is_mandatory_for_voice(bridge):
    b=bridge;b.config.auto_fallback=False;b.config.active_agent='anthropic';b.speak=Mock()
    jobs=[];b.run_job=lambda *args:jobs.append(args);b.blocked_voice_agents=lambda:{'anthropic'}
    b.provider=Mock(last_error_type='',supports_stream=False)
    alternative=Mock(last_error_type='');alternative.reply.return_value='Answer'
    b.send('How are you?',spoken=True)
    with patch('doai.services.agent_router.candidates',return_value=[('ollama',lambda:alternative,b.config)]):
        work,done=jobs.pop(0)[:2];done(work())
    b.provider.reply.assert_called_once()  # selected alternative
    assert b.config.active_agent=='ollama' and b.agent_limits['anthropic']


def test_selector_skips_known_limits_and_missing_local_model():
    from doai.services.agent_router import choose_voice_agent
    from doai.config import Config
    config=Config();config.active_agent='anthropic'
    response=Mock();response.__enter__=Mock(return_value=response);response.__exit__=Mock(return_value=False)
    response.read.return_value=b'{"models":[]}'
    rows=[('anthropic',Mock(),config),('ollama',Mock(),config),('configured',Mock(),config)]
    with patch('doai.services.agent_router.candidates',return_value=rows),patch('urllib.request.build_opener') as opener:
        opener.return_value.open.return_value=response
        assert choose_voice_agent(config,'key',{'anthropic'})=='configured'
    for _,factory,_ in rows:factory.assert_not_called()


def test_auto_keeps_exact_youtube_instead_of_kazakh_dictionary_substitution():
    with patch.object(local_voice,'transcribe',side_effect=[VoiceText('YouTube аш','kk'),'жұтып ал']) as decode,patch('doai.services.kazakh_asr.available',return_value=True):
        text=local_voice.multilingual([0],Event())
    assert text=='YouTube аш' and text.language=='kk' and decode.call_count==1


def test_kazakh_numbers_win_over_uncertain_auto_language():
    def decode(audio,language,*args,**kwargs):
        return VoiceText('timer 10 min.','kk') if language=='auto' else 'таймер бес минут ғой'
    with patch.object(local_voice,'transcribe',side_effect=decode),patch('doai.services.kazakh_asr.available',return_value=True):
        text=local_voice.multilingual([0],Event())
    assert text=='таймер бес минут ғой' and text.language=='kk'
    from doai.services.voice_commands import parse_command
    assert parse_command(text).value=='300'


def test_negation_is_not_replaced_with_an_alternate_positive_command():
    with patch.object(local_voice,'transcribe',return_value=VoiceText('YouTube ашпа','kk')) as decode:
        text=local_voice.multilingual([0],Event())
    assert text=='YouTube ашпа' and decode.call_count==1


@pytest.mark.parametrize('value,language',[('What is the weather?','en'),('Какая сегодня погода?','ru')])
def test_recognized_question_is_not_rewritten_by_forced_kazakh_decode(value,language):
    with patch.object(local_voice,'transcribe',return_value=VoiceText(value,language)) as decode:
        text=local_voice.multilingual([0],Event())
    assert text==value and text.language==language and decode.call_count==1


def test_recognizer_language_survives_wake_word_removal():
    from doai.services.voice import wait_for_phrase
    with patch.object(local_voice,'available',return_value=True),patch.object(local_voice,'prepare'),patch.object(local_voice,'recognize',return_value=VoiceText('Kaito, what time is it?','en')):
        result=wait_for_phrase('Kaito','auto',Event())
    assert result=='what time is it?' and language_of(result)=='en'

def test_name_then_empty_command_keeps_skin_and_retries_once(bridge):
    b=bridge
    b.speak=Mock()
    b.send=Mock()
    jobs=[]
    b.run_job=lambda *args:jobs.append(args)
    b.wake_detected('')
    b.speak.call_args.args[1](True)
    assert b.recording and b.voice_only
    jobs.pop()[1]('')
    assert b.recording and b.voice_only and b.level==1
    jobs.pop()[1]('YouTube аш')
    b.send.assert_called_once_with('YouTube аш',spoken=True)

def test_quiet_wake_capture_closes_without_starting_a_second_wait(bridge):
    from doai.services.voice_text import NoSpeech
    b=bridge
    jobs=[]
    b.run_job=lambda *args:jobs.append(args)
    b.speak=Mock()
    b.send=Mock()
    b.wake_detected('')
    b.speak.call_args.args[1](True)
    jobs.pop()[1](NoSpeech())
    assert not jobs and not b.recording and not b.voice_only and b.level==0
    b.send.assert_not_called()
