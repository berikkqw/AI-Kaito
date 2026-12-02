import numpy as np
from types import SimpleNamespace
from doai.services.playback_filter import PlaybackFilter
from doai.services.barge_in import ReferenceResampler

def test_playback_echo_is_removed_without_losing_independent_voice():
    rng=np.random.default_rng(83)
    music=rng.normal(0,.07,1600).astype(np.float32)
    f=PlaybackFilter();f.reference=SimpleNamespace(read=lambda:music)
    f.resampler=ReferenceResampler(16000)
    for _ in range(8):near,clean=f.process(music*.6)
    assert not near and np.sqrt(np.mean(clean**2))<.008
    voice=rng.normal(0,.08,1600).astype(np.float32)
    near,clean=f.process(music*.6+voice)
    assert near and np.sqrt(np.mean(clean**2))>.03

def test_no_reference_preserves_microphone_for_vad():
    f=PlaybackFilter();audio=np.array([.1,-.1],dtype=np.float32)
    near,clean=f.process(audio)
    assert near and np.array_equal(clean,audio)

def test_silent_output_does_not_delay_first_short_word():
    f=PlaybackFilter();f.reference=SimpleNamespace(read=lambda:np.zeros(1600,dtype=np.float32))
    f.resampler=ReferenceResampler(16000)
    audio=np.full(1600,.003,dtype=np.float32)
    near,clean=f.process(audio)
    assert near and np.allclose(clean,audio)

def test_paused_player_does_not_gate_quiet_speech_against_stale_music():
    music=np.random.default_rng(98).normal(0,.06,1600).astype(np.float32)
    packets=iter([music]*5+[np.empty(0,dtype=np.float32)]*5)
    f=PlaybackFilter();f.reference=SimpleNamespace(read=lambda:next(packets))
    f.resampler=ReferenceResampler(16000)
    for _ in range(5):f.process(music*.6)
    quiet=np.full(1600,.003,dtype=np.float32)
    for _ in range(5):near,clean=f.process(quiet)
    assert near and np.allclose(clean,quiet)
