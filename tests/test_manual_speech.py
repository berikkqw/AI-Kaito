"""Manual language routing and wake safety; no microphones or accounts."""
from threading import Event
from types import SimpleNamespace
from unittest.mock import Mock,patch

import numpy as np
import pytest

from doai import local_voice
from doai.services.voice import record_and_transcribe,wake_phrase
from doai.services.voice_commands import parse_command
from doai.services.voice_text import VoiceText


def test_kazakh_verifies_name_then_uses_only_selected_command_language():
    heard=Mock()
    with patch.object(local_voice,'transcribe',side_effect=['Кайто, открой Ютуб.','Кайдо, ютуб аш']) as decode:
        result=local_voice.decode_wake_audio([0],'kk',Event(),'Kaito',hint='YouTube',on_detect=heard)
    assert result.language=='kk' and wake_phrase(result,'Kaito')=='ютуб аш'
    assert parse_command(wake_phrase(result,'Kaito')).kind=='website'
    assert [call.args[1] for call in decode.call_args_list]==['ru','kk']
    assert all('hint' not in call.kwargs and call.kwargs['fast'] for call in decode.call_args_list)
    heard.assert_called_once()


@pytest.mark.parametrize('language,text',[('ru','Кайто, как решить задачу?'),('en','Kaito, how do I solve this?')])
def test_russian_and_english_questions_use_one_selected_language_pass(language,text):
    with patch.object(local_voice,'transcribe',return_value=text) as decode:
        result=local_voice.decode_wake_audio([0],language,Event(),'Kaito')
    assert result.language==language and '?' in result
    assert [call.args[1] for call in decode.call_args_list]==[language]


@pytest.mark.parametrize('question',['Бүгін ауа райы қандай?','Маған бүгінгі тапсырманы шешуге көмектесші.','YouTube деген не?'])
def test_verified_kazakh_question_is_not_dropped_when_decoder_omits_name(question):
    with patch.object(local_voice,'transcribe',side_effect=['Кайто, вопрос.',question]):
        result=local_voice.decode_wake_audio([0],'kk',Event(),'Kaito')
    assert wake_phrase(result,'Kaito')==question and result.language=='kk'


@pytest.mark.parametrize('text',['Кайта қос.','Кайтакоз.','Қайта қос.','Hey, do open your zoo.'])
def test_ordinary_words_never_receive_a_wake_name_prompt(text):
    heard=Mock()
    with patch.object(local_voice,'transcribe',return_value=text) as decode:
        result=local_voice.decode_wake_audio([0],'kk',Event(),'Kaito',on_detect=heard)
    assert wake_phrase(result,'Kaito') is None and decode.call_count==1
    heard.assert_not_called()


def test_separated_near_name_requires_a_second_raw_exact_name_verification():
    with patch.object(local_voice,'transcribe',side_effect=['Кайдо, Ютуб ваш','Кайто, Ютуб аш','Кайдо, ютуб аш']) as decode:
        result=local_voice.decode_wake_audio([0],'kk',Event(),'Kaito')
    assert wake_phrase(result,'Kaito')=='ютуб аш'
    assert [call.args[1] for call in decode.call_args_list]==['ru','ru','kk']
    assert decode.call_args_list[1].kwargs['hint'].startswith('Kaito, Кайто')


@pytest.mark.parametrize('negative',['Кайто, YouTube ашпа.','Кайто, не открывай YouTube.'])
def test_negative_verifier_never_gets_redecoded_into_a_positive_action(negative):
    with patch.object(local_voice,'transcribe',return_value=negative) as decode:
        result=local_voice.decode_wake_audio([0],'kk',Event(),'Kaito')
    assert parse_command(wake_phrase(result,'Kaito')) is None
    assert decode.call_count==1 and result.language=='kk'


def test_name_retry_cannot_erase_a_negative_from_unprompted_audio():
    with patch.object(local_voice,'transcribe',side_effect=['Кайдо, Ютуб ашпа','Кайто, Ютуб аш']) as decode:
        result=local_voice.decode_wake_audio([0],'kk',Event(),'Kaito')
    assert parse_command(wake_phrase(result,'Kaito')) is None
    assert 'ашпа' in result and decode.call_count==2


@pytest.mark.parametrize('ambiguous',['Кайдо, YouTube Tash','Кайто, ютуб таш.','YouTube Bash','Ютуб, ваш'])
def test_ambiguous_short_brand_command_does_not_reach_an_agent_for_guessing(ambiguous):
    with patch.object(local_voice,'transcribe',side_effect=['Кайто, Ютуб ваш',ambiguous]):
        result=local_voice.decode_wake_audio([0],'kk',Event(),'Kaito')
    assert wake_phrase(result,'Kaito')==''


def test_name_alone_acknowledges_once_in_selected_language_without_command_decode():
    heard=Mock()
    with patch.object(local_voice,'transcribe',return_value='Кайто.') as decode:
        result=local_voice.decode_wake_audio([0],'kk',Event(),'Kaito',on_detect=heard)
    assert result.language=='kk' and wake_phrase(result,'Kaito')==''
    assert decode.call_count==1
    heard.assert_called_once()


def test_fixed_transcript_language_is_never_overridden_by_text_or_model_metadata():
    with patch.object(local_voice,'_transcribe',return_value=VoiceText('Open YouTube','en')):
        result=local_voice.transcribe([0],'kk',Event(),personal=False)
    assert result=='Open YouTube' and result.language=='kk'


def test_manual_wake_warmup_does_not_load_unused_vosk_model():
    model=Mock();model.transcribe.return_value=([],SimpleNamespace(language='ru'))
    with patch.object(local_voice,'_whisper_model',return_value=model),patch.object(local_voice,'_prepared',set()),patch('doai.services.speech_activity.SpeechActivity'),patch('doai.services.kazakh_asr.prepare') as vosk:
        local_voice.prepare('kk',Event())
    vosk.assert_not_called()


def test_empty_manual_followup_does_not_fall_back_to_another_language():
    clock=[0.0];frames=iter([1]*4+[0]*4)
    stream=Mock();stream.__enter__=Mock(return_value=stream);stream.__exit__=Mock(return_value=False)
    def read(_):
        clock[0]+=.1
        return np.full((1600,1),next(frames,0),dtype=np.float32),False
    stream.read.side_effect=read
    with patch('sounddevice.InputStream',return_value=stream),patch('doai.services.speech_activity.SpeechActivity',return_value=lambda a:bool(np.max(a))),patch('doai.services.voice.time.monotonic',side_effect=lambda:clock[0]),patch.object(local_voice,'transcribe',return_value='') as decode:
        assert record_and_transcribe('kk',Event(),Event(),auto_stop=True)==''
    assert decode.call_count==1 and decode.call_args.args[1]=='kk'
    assert decode.call_args.kwargs['fast'] and 'hint' not in decode.call_args.kwargs



def test_verified_kazakh_youtube_ash_fused_by_headset_transcript():
    with patch.object(local_voice,'transcribe',side_effect=['Кайто, Ютуб ваш','Кайто, Ютуб-таш']):
        result=local_voice.decode_wake_audio([0],'kk',Event(),'Кайто')
    assert wake_phrase(result,'Кайто')=='Ютуб аш'
