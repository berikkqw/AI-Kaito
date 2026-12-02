"""The visual meter reports real filtered speech, without retaining audio."""
import numpy as np
from doai.services import voice


def test_loud_filtered_speech_has_stronger_meter_than_soft_speech():
    voice.publish_input_level(np.full(1600,.012,dtype=np.float32))
    quiet=voice.input_level()
    voice.publish_input_level(np.full(1600,.065,dtype=np.float32))
    loud=voice.input_level()
    assert 0 < quiet < loud <= 1
    assert isinstance(voice._input_level[0],float)


def test_rejected_music_and_invalid_samples_do_not_light_meter():
    voice.publish_input_level(np.full(1600,.5,dtype=np.float32),voiced=False)
    assert voice.input_level()==0
    voice.publish_input_level(np.array([float('nan')],dtype=np.float32))
    assert voice.input_level()==0
    voice.publish_input_level(np.array([],dtype=np.float32))
    assert voice.input_level()==0


def test_meter_expires_if_capture_stops(monkeypatch):
    monkeypatch.setattr(voice.time,'monotonic',lambda:100.)
    voice.publish_input_level(np.full(1600,.02,dtype=np.float32))
    assert voice.input_level()>0
    monkeypatch.setattr(voice.time,'monotonic',lambda:100.4)
    assert voice.input_level()==0
