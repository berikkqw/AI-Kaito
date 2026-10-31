from threading import Event
from types import SimpleNamespace
from unittest.mock import Mock,patch

import numpy as np

from doai import local_voice
from doai.services.voice import record_and_transcribe,wake_phrase
from doai.services.voice_text import VoiceText


def test_kazakh_question_does_not_decode_two_unrelated_languages():
    with patch.object(local_voice,'transcribe',side_effect=[VoiceText('Бүгін ауа райы қандай?','kk'),'бүгін ауа райы қандай']) as decode,patch('doai.services.kazakh_asr.available',return_value=True):
        result=local_voice.multilingual([0],Event())
    assert result=='бүгін ауа райы қандай' and result.language=='kk'
    assert [call.args[1] for call in decode.call_args_list]==['auto','kk']


def test_wake_reuses_auto_result_after_first_language_did_not_find_name():
    with patch.object(local_voice,'transcribe',side_effect=[VoiceText('unrecognized','ru'),VoiceText('Kaito, how are you?','en')]) as decode:
        result=local_voice.decode_wake_audio([0],'auto',Event(),'Kaito')
    assert wake_phrase(result,'Kaito')=='how are you?' and result.language=='en'
    assert decode.call_count==2


def test_ambiguous_command_still_recovers_from_audio():
    with patch.object(local_voice,'transcribe',side_effect=[VoiceText('YouTube ваш','kk'),'','открой YouTube']) as decode,patch('doai.services.kazakh_asr.available',return_value=False):
        result=local_voice.multilingual([0],Event())
    assert result=='открой YouTube'
    assert [call.args[1] for call in decode.call_args_list]==['auto','en','ru']


def test_live_english_capture_uses_warmed_model_not_cold_large_cpu_model():
    model=Mock()
    model.transcribe.return_value=([SimpleNamespace(text='open YouTube')],SimpleNamespace(language='en'))
    with patch.object(local_voice,'_whisper_model',return_value=model) as get_model:
        result=local_voice.transcribe(np.zeros(1600),'en',Event(),speech_segment=True,personal=False)
    assert result=='open YouTube'
    get_model.assert_called_once_with(True)


def test_short_pause_retains_following_negative_suffix_and_filtered_audio():
    # A 300 ms hesitation must not dispatch a partial imperative; recognition
    # only starts after the second part and the full 360 ms trailing silence.
    clock=[0.0];position=[0]
    frames=[0]*30+[1]*3+[0]*3+[1]*3+[0]*4
    stream=Mock();stream.__enter__=Mock(return_value=stream);stream.__exit__=Mock(return_value=False)
    class Activity:
        def __call__(self,audio):
            self.filtered=audio*.5
            return bool(np.max(audio))
    def read(_):
        value=frames[position[0]];position[0]+=1;clock[0]+=.1
        return np.full((1600,1),value,dtype=np.float32),False
    stream.read.side_effect=read
    with patch('sounddevice.InputStream',return_value=stream),patch('doai.services.speech_activity.SpeechActivity',Activity),patch('doai.services.voice.time.monotonic',side_effect=lambda:clock[0]),patch.object(local_voice,'transcribe',return_value=VoiceText('YouTube ашпа','kk')) as decode:
        result=record_and_transcribe('auto',Event(),Event(),auto_stop=True)
    assert result=='YouTube ашпа' and position[0]==len(frames)
    audio=decode.call_args.args[0]
    assert len(audio)<16000*2  # Long leading silence excluded.
    assert np.max(audio)==.5  # ASR receives denoised audio, not the raw block.
    assert np.count_nonzero(audio)==6*1600


def test_short_noise_click_does_not_reach_transcription():
    clock=[0.0];position=[0]
    stream=Mock();stream.__enter__=Mock(return_value=stream);stream.__exit__=Mock(return_value=False)
    def read(_):
        position[0]+=1;clock[0]+=.1
        return np.full((1600,1),1 if position[0]==2 else 0,dtype=np.float32),False
    stream.read.side_effect=read
    with patch('sounddevice.InputStream',return_value=stream),patch('doai.services.speech_activity.SpeechActivity',return_value=lambda a:bool(np.max(a))),patch('doai.services.voice.time.monotonic',side_effect=lambda:clock[0]),patch.object(local_voice,'transcribe') as decode:
        assert record_and_transcribe('auto',Event(),Event(),auto_stop=True)==''
    decode.assert_not_called()


def test_click_before_late_command_does_not_keep_seconds_of_silence():
    clock=[0.0];position=[0]
    frames=[1]+[0]*40+[1]*4+[0]*4
    stream=Mock();stream.__enter__=Mock(return_value=stream);stream.__exit__=Mock(return_value=False)
    def read(_):
        value=frames[position[0]];position[0]+=1;clock[0]+=.1
        return np.full((1600,1),value,dtype=np.float32),False
    stream.read.side_effect=read
    with patch('sounddevice.InputStream',return_value=stream),patch('doai.services.speech_activity.SpeechActivity',return_value=lambda a:bool(np.max(a))),patch('doai.services.voice.time.monotonic',side_effect=lambda:clock[0]),patch.object(local_voice,'transcribe',return_value='open YouTube') as decode:
        assert record_and_transcribe('en',Event(),Event(),auto_stop=True)=='open YouTube'
    assert len(decode.call_args.args[0])<16000*2
    assert np.count_nonzero(decode.call_args.args[0])==4*1600
