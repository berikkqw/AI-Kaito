from threading import Event
from unittest.mock import patch,Mock
import pytest
import numpy as np
from doai.services.voice import wake_phrase,record_and_transcribe


def test_custom_wake_phrase_accepts_name_alone_but_not_partial_names():
    assert wake_phrase('OK Mira hello','Mira')=='hello'
    assert wake_phrase('окей Дос, сәлем','Дос')=='сәлем'
    assert wake_phrase('Mira hello','Mira')=='hello'
    assert wake_phrase('Дос!','Дос')==''
    assert wake_phrase('Mira.','Mira')==''
    assert wake_phrase('Mirabel hello','Mira') is None
    assert wake_phrase('Something OK Mira hello','Mira') is None
    assert wake_phrase('OK Mirabel hello','Mira') is None


def test_wake_ack_before_listening_but_complete_commands_dispatch_immediately(qt_app):
    from doai.island import IslandController
    bridge=IslandController(qt_app,integration=False)
    bridge.config.voice_enabled=True;bridge.config.language='kk'
    bridge.speak=Mock();bridge.start_capture=Mock();bridge.send=Mock()
    bridge.wake_detected('')
    assert bridge.speak.call_args.args[0]=='Тыңдап тұрмын.'
    bridge.start_capture.assert_not_called()
    bridge.speak.call_args.args[1](True)
    bridge.start_capture.assert_called_once_with('wake_chat')
    bridge.wake_detected('hello')
    bridge.send.assert_called_once_with('hello',spoken=True)
    bridge.wake_detected('')
    bridge.voice_cancel.set();bridge.speak.call_args.args[1](True)
    assert bridge.send.call_count==1
    assert bridge.start_capture.call_count==1
    bridge.clock.stop();bridge.pool.waitForDone(5000);qt_app.processEvents()


def test_wake_capture_stops_after_speech_and_silence(monkeypatch):
    from doai.services import voice
    current=[0.0];count=[0]
    monkeypatch.setattr(voice.time,'monotonic',lambda:current[0])
    stream=Mock();stream.__enter__=Mock(return_value=stream);stream.__exit__=Mock(return_value=False)
    def read(_):
        current[0]+=.1;count[0]+=1
        return np.full((1600,1),.1 if count[0]<=3 else 0,dtype=np.float32),False
    stream.read.side_effect=read
    with patch('sounddevice.InputStream',return_value=stream),patch('doai.services.speech_activity.SpeechActivity',return_value=lambda a:float(np.max(a))>.005),patch.object(voice.local_voice,'transcribe',return_value='hello'):
        assert record_and_transcribe('en',Event(),Event(),auto_stop=True)=='hello'
    # Shared endpoint is 360 ms, rounded up to the 100 ms input block.
    assert count[0]==7


@pytest.mark.parametrize('language,ack',[('kk','Тыңдап тұрмын.'),('en','I’m listening.'),('ru','Слушаю вас.')])
def test_language_switch_is_persisted_and_changes_wake_reply(qt_app,language,ack):
    from doai.island import IslandController
    from doai.config import load_config
    bridge=IslandController(qt_app,integration=False)
    bridge.action('set_language','{"language":"'+language+'"}')
    bridge.pool.waitForDone(5000);qt_app.processEvents()
    assert bridge.text('wake_ack')==ack
    assert load_config().language==language
    bridge.clock.stop()


def test_dictation_uses_memory_and_never_inserts_or_sends_by_itself():
    stop=Event();cancel=Event()
    stream=Mock()
    stream.__enter__=Mock(return_value=stream);stream.__exit__=Mock(return_value=False)
    def read(_):stop.set();return np.zeros((1600,1),dtype=np.float32),False
    stream.read.side_effect=read
    with patch('sounddevice.InputStream',return_value=stream),patch('doai.services.voice.local_voice.transcribe',return_value='example') as transcribe:
        assert record_and_transcribe('en',stop,cancel)=='example'
        assert isinstance(transcribe.call_args.args[0],np.ndarray)


def test_meeting_temporary_audio_is_removed_on_failure(tmp_path):
    stop=Event();cancel=Event()
    with patch('sounddevice.InputStream',side_effect=RuntimeError('device missing')):
        try:record_and_transcribe('en',stop,cancel,meeting=True)
        except RuntimeError:pass
    from doai.config import data_dir
    assert not list((data_dir()/'recording-temp').glob('*.wav'))
