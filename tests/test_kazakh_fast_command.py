from threading import Event
from types import SimpleNamespace
from unittest.mock import Mock,patch
import numpy as np
import pytest
from doai import local_voice
from doai.services.voice import confirmed_kazakh_command,wake_phrase
from doai.services.voice_commands import parse_command
from doai.services.voice_text import has_negation


def test_brand_command_is_redecoded_from_audio_in_kazakh_only_once():
    heard=Mock();audio=np.ones(1600,dtype=np.float32)
    with patch.object(local_voice,'transcribe',side_effect=['Кайто, YouTube, Ваш.','Кайдо, Ютубаш?']) as decoder:
        result=local_voice.decode_wake_audio(audio,'auto',Event(),'Kaito',on_detect=heard)
    assert parse_command(wake_phrase(result,'Kaito')).value=='https://www.youtube.com/'
    assert result.language=='kk' and decoder.call_count==2
    assert decoder.call_args.args[0] is audio and decoder.call_args.args[1]=='kk'
    assert 'hint' not in decoder.call_args.kwargs
    heard.assert_called_once()


@pytest.mark.parametrize('text',['ютубашпа','Ютуб-ташпа','YouTube, Ashpa','ютуб ашба','YouTube ашпа','не открывай YouTube'])
def test_negative_command_never_becomes_positive_during_redecode(text):
    assert has_negation(text) and parse_command(text) is None
    with patch.object(local_voice,'transcribe',return_value='Кайто, '+text) as decoder:
        result=local_voice.decode_wake_audio([0],'auto',Event(),'Kaito')
    assert decoder.call_count==1 and parse_command(wake_phrase(result,'Kaito')) is None


def test_ambiguous_brand_phrase_does_not_go_to_an_agent_for_guessing():
    with patch.object(local_voice,'transcribe',side_effect=['Кайто, YouTube, Ваш.','Қайдо, бөтен сөз']) as decoder:
        assert local_voice.decode_wake_audio([0],'auto',Event(),'Kaito')=='Kaito'
    assert decoder.call_count==2


def test_question_about_youtube_remains_a_question():
    with patch.object(local_voice,'transcribe',return_value='Кайто, что такое YouTube?') as decoder,patch.object(local_voice,'multilingual',return_value=SimpleText('что такое YouTube?')) as questions:
        result=local_voice.decode_wake_audio([0],'auto',Event(),'Kaito')
    assert 'что такое' in result and decoder.call_count==1
    questions.assert_called_once()


def SimpleText(value):
    from doai.services.voice_text import VoiceText
    return VoiceText(value,'ru')


def test_name_substitution_only_accepted_after_independent_wake_verification():
    assert wake_phrase('Кайдо ютуб аш','Kaito') is None
    assert wake_phrase('қайта қос','Kaito') is None
    assert confirmed_kazakh_command('Қайдо, ютуб-таш','Kaito')=='ютуб-таш'
    assert parse_command('ютуб-таш').value=='https://www.youtube.com/'
    assert parse_command('youtube, аш').value=='https://www.youtube.com/'


def test_gpu_load_failure_falls_back_to_small_cpu_model(monkeypatch):
    from doai.services import speech_acceleration as acceleration
    monkeypatch.setattr(acceleration,'_device','cuda');monkeypatch.setattr(local_voice,'_models',{})
    monkeypatch.setattr(local_voice,'model_directory',lambda fast=False:'base' if fast else 'small')
    cpu=Mock()
    with patch('faster_whisper.WhisperModel',side_effect=[RuntimeError('CUDA out of memory'),cpu]) as create:
        assert local_voice._whisper_model(True) is cpu
    assert create.call_args.args[0]=='base' and create.call_args.kwargs['device']=='cpu'
    assert acceleration.device()=='cpu'


def test_gpu_decode_failure_retries_cpu_and_returns_transcript(monkeypatch):
    from doai.services import speech_acceleration as acceleration
    monkeypatch.setattr(acceleration,'_device','cuda');monkeypatch.setattr(local_voice,'_models',{})
    gpu=Mock();gpu.transcribe.side_effect=RuntimeError('CUDA out of memory')
    cpu=Mock();cpu.transcribe.return_value=([SimpleNamespace(text='Кайто',avg_logprob=-.1,compression_ratio=1)],SimpleNamespace(language='ru'))
    with patch.object(local_voice,'_whisper_model',side_effect=[gpu,cpu]):
        assert local_voice.transcribe(np.zeros(1600),'ru',Event(),fast=True)=='Кайто'
    assert acceleration.device()=='cpu'


def test_no_cuda_devices_keeps_cpu_without_loading_dlls(monkeypatch):
    from doai.services import speech_acceleration as acceleration
    monkeypatch.setattr(acceleration,'_device',None)
    with patch('ctranslate2.get_cuda_device_count',return_value=0),patch('ctypes.WinDLL') as load:
        assert acceleration.device()=='cpu'
    load.assert_not_called()
