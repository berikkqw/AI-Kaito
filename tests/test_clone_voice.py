import json
from pathlib import Path
import wave
import pytest
from PySide6.QtCore import QUrl
from doai.config import load_config
from doai.services.clone_voice import CloneSpeech,import_reference

def wav(path,seconds=4,silent=False):
    import numpy as np
    rate=16000;t=np.arange(int(rate*seconds))/rate
    data=(np.zeros(len(t)) if silent else np.sin(2*np.pi*220*t)*8000).astype('<i2')
    with wave.open(str(path),'wb') as file:
        file.setnchannels(1);file.setsampwidth(2);file.setframerate(rate);file.writeframes(data.tobytes())

def test_reference_import_is_local_bounded_and_preserves_original(tmp_path):
    file=tmp_path/'Example.wav';wav(file,34);before=file.read_bytes()
    result=import_reference(QUrl.fromLocalFile(str(file)).toString(),tmp_path/'voices')
    with wave.open(str(tmp_path/'voices'/result['file']),'rb') as saved:
        assert saved.getframerate()==22050 and saved.getnchannels()==1
        assert saved.getnframes()/saved.getframerate()==30
    assert file.read_bytes()==before and result['name']=='Example'
    for bad in ('https://example.com/voice.wav','file://server/share/voice.wav'):
        with pytest.raises(ValueError):import_reference(bad,tmp_path/'voices')

def test_reference_rejects_silence_and_short_clips(tmp_path):
    file=tmp_path/'voice.wav'
    for seconds,silent,key in [(1,False,'voice_clone_sample_length'),(4,True,'voice_clone_sample_silent')]:
        wav(file,seconds,silent)
        with pytest.raises(ValueError,match=key):import_reference(QUrl.fromLocalFile(str(file)).toString(),tmp_path/'voices')

def test_voice_configuration_rejects_path_traversal(tmp_path):
    file=tmp_path/'config.json';file.write_text(json.dumps(dict(tts_voice='clone',voice_reference='../private.wav',voice_name='x'*100)))
    config=load_config(file)
    assert config.tts_voice=='system' and config.voice_reference=='' and len(config.voice_name)==48

def test_no_sample_fails_without_starting_a_worker(qt_app,tmp_path):
    player=CloneSpeech(tmp_path,qt_app);player.runtime=tmp_path/'missing'
    errors=[];finished=[];player.failed.connect(errors.append);player.done.connect(finished.append)
    player.speak('Hello','en',tmp_path/'missing.wav')
    assert errors==['voice_clone_missing'] and finished==[False] and player.process is None and not player.active

def test_voice_cache_cleanup_cannot_remove_other_directories(qt_app,tmp_path):
    player=CloneSpeech(tmp_path,qt_app);outside=tmp_path/'important';outside.mkdir();(outside/'file.txt').write_text('keep')
    player.cleanup(outside);assert (outside/'file.txt').exists()
    owned=tmp_path/'voice-cache'/('a'*32);owned.mkdir(parents=True);(owned/'000.wav').write_bytes(b'')
    player.cleanup(owned);assert not owned.exists()

def test_speech_sentences_are_bounded_without_losing_words():
    from voice_engine.worker import sentences
    text=' '.join(['word']*200)
    parts=sentences(text)
    assert max(map(len,parts))<=220 and ' '.join(parts)==text
    assert ' '.join(sentences('Hello.\nHow are you?'))=='Hello. How are you?'

def test_selecting_reference_enables_cloned_answers_and_persists(qt_app,tmp_path):
    from doai.island import IslandController
    from doai.config import data_dir
    from PySide6.QtTest import QTest
    file=tmp_path/'My voice.wav';wav(file)
    bridge=IslandController(qt_app,integration=False);bridge.clock.stop()
    try:
        bridge.action('voice_reference',json.dumps(dict(url=QUrl.fromLocalFile(str(file)).toString())))
        bridge.pool.waitForDone(5000);QTest.qWait(100);bridge.pool.waitForDone(5000);qt_app.processEvents()
        assert bridge.state['ttsVoice']=='clone' and bridge.state['speakAnswers']
        assert bridge.state['voiceName']=='My voice' and not bridge.state['voiceImporting']
        assert (data_dir()/'voices'/bridge.config.voice_reference).exists()
        assert load_config().tts_voice=='clone'
    finally:bridge.clone_speech.release();bridge.pool.waitForDone(5000);qt_app.processEvents()


def test_character_sample_does_not_replace_other_characters(qt_app,tmp_path):
    from doai.island import IslandController
    from PySide6.QtTest import QTest
    file=tmp_path/'Character sample.wav';wav(file)
    bridge=IslandController(qt_app,integration=False);bridge.clock.stop()
    try:
        bridge.action('voice_reference',json.dumps(dict(url=QUrl.fromLocalFile(str(file)).toString(),skin='naruto')))
        bridge.pool.waitForDone(5000);QTest.qWait(100);bridge.pool.waitForDone(5000);qt_app.processEvents()
        assert bridge.config.character_voices['naruto']['mode']=='clone'
        assert bridge.config.character_voices['naruto']['reference']
        assert bridge.config.voice_reference==''
        assert 'sakura' not in bridge.config.character_voices
        assert load_config().character_voices['naruto']['name']=='Character sample'
        bridge.action('character_voice',json.dumps(dict(skin='sakura',mode='natural',gender='female',consent=True)))
        assert bridge.config.character_voices['sakura']['gender']=='female'
        assert bridge.config.character_voices['naruto']['mode']=='clone'
    finally:
        bridge.clone_speech.release();bridge.pool.waitForDone(5000);qt_app.processEvents()
