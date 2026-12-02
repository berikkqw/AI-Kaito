from threading import Event
from unittest.mock import Mock,patch
import numpy as np
import pytest
from doai import local_voice
from doai.services.voice import wake_phrase

@pytest.fixture(autouse=True)
def fake_speech_activity():
    # Capture timing is tested independently of the neural VAD's acoustics.
    with patch('doai.services.speech_activity.SpeechActivity',return_value=lambda a:float(np.max(a))>.005),patch('doai.services.kazakh_asr.available',return_value=False):yield

@pytest.mark.parametrize('onset',[40,118])
def test_long_leading_silence_is_not_sent_to_decoder(onset):
    clock=[0.0];index=[0]
    stream=Mock();stream.__enter__=Mock(return_value=stream);stream.__exit__=Mock(return_value=False)
    def read(_):
        index[0]+=1;clock[0]+=.1
        return np.full((1600,1),.006 if onset<=index[0]<onset+6 else 0,dtype=np.float32),False
    stream.read.side_effect=read;heard=Mock()
    with patch('sounddevice.InputStream',return_value=stream),patch('doai.local_voice.time.monotonic',side_effect=lambda:clock[0]),patch('doai.local_voice.transcribe',return_value='Кайто') as decode:
        result=local_voice.recognize('kk',Event(),wake_name='Kaito',on_detect=heard)
        assert wake_phrase(result,'Kaito')=='' and result.language=='kk'
    audio=decode.call_args.args[0]
    assert len(audio)<16000*2 and decode.call_args.kwargs['fast']
    assert np.count_nonzero(audio)==6*1600
    assert decode.call_args.args[1]=='ru'
    heard.assert_called_once()

def test_recognized_russian_command_does_not_wait_for_second_language_decode():
    clock=[0.0];index=[0];stream=Mock();stream.__enter__=Mock(return_value=stream);stream.__exit__=Mock(return_value=False)
    def read(_):
        index[0]+=1;clock[0]+=.1
        return np.full((1600,1),.02 if index[0]<8 else 0,dtype=np.float32),False
    stream.read.side_effect=read
    with patch('sounddevice.InputStream',return_value=stream),patch('doai.local_voice.time.monotonic',side_effect=lambda:clock[0]),patch('doai.local_voice.transcribe',return_value='Кайто, открой Ютуб') as decode:
        result=local_voice.recognize('ru',Event(),wake_name='Kaito')
    assert wake_phrase(result,'Kaito')=='открой Ютуб' and result.language=='ru' and decode.call_count==1
