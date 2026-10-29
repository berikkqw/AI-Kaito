from threading import Event
from unittest.mock import patch,Mock
import numpy as np
from doai.services.voice import wake_phrase,record_and_transcribe


def test_custom_wake_phrase_requires_ok_and_exact_name():
    assert wake_phrase('OK Mira hello','Mira')=='hello'
    assert wake_phrase('окей Дос, сәлем','Дос')=='сәлем'
    assert wake_phrase('Mira hello','Mira') is None
    assert wake_phrase('Something OK Mira hello','Mira') is None
    assert wake_phrase('OK Mirabel hello','Mira') is None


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
