from threading import Event
from types import SimpleNamespace as NS
from unittest.mock import MagicMock,patch
import numpy as np
import pytest
from doai import local_voice as voice

@pytest.mark.parametrize('language,first,second,expected',[
    ('ru','открой ютуб','открой гугл',''),
    ('ru','открой ютуб','открой YouTube','открой YouTube'),
    ('kk','Ютуб аш','Ютуб ашпа',''),
    ('kk','Кайто, ютуб аш','ютуб аш',''),
    ('ru','сколько времени','создай задачу',''),
])
def test_uncertain_live_audio(language,first,second,expected):
    def model(text,score):
        m=MagicMock()
        m.transcribe.return_value=([NS(text=text,avg_logprob=score)],NS(language=language))
        return m
    with patch.object(voice,'_whisper_model',side_effect=[model(first,-.7),model(second,-.3)]):
        assert voice._transcribe(np.zeros(1600),language,Event(),fast=True)==expected
