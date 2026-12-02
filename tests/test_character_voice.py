from doai.config import Config, load_config, save_config
from doai.services.character_voice import apply, normalize
from doai.services.agent_preferences import effective_config


def test_character_voice_overrides_agent_without_mutating_global(tmp_path):
    c = Config(mascot_skin='naruto', natural_voice_consent=True)
    c.character_voices = {'naruto': {'mode': 'natural', 'gender': 'male'}}
    result = apply(effective_config(c, 'ollama', {}), c.character_voices)
    assert (result.tts_voice, result.natural_voice_gender) == ('natural', 'male')
    assert c.tts_voice == 'system'
    c.mascot_skin = 'sakura'
    assert apply(effective_config(c, 'ollama', {}), c.character_voices).tts_voice == 'system'


def test_references_are_bounded_and_consent_cannot_be_bypassed():
    assert normalize({'naruto': {'mode':'clone','reference':'../secret.wav'}}) == {}
    c = Config(mascot_skin='naruto')
    assert apply(c, {'naruto':{'mode':'natural','gender':'male'}}).tts_voice == 'system'
    c = Config(mascot_skin='naruto')
    assert apply(c, {'naruto':{'mode':'clone'}}).tts_voice == 'system'


def test_custom_sample_is_per_character_and_persists(tmp_path):
    c = Config(mascot_skin='naruto')
    c.character_voices = {'naruto':dict(mode='clone',gender='male',reference='a'*24+'.wav',name='My voice')}
    path = tmp_path/'config.json'
    save_config(c, path)
    loaded = load_config(path)
    result = apply(effective_config(loaded,'ollama',{}),loaded.character_voices)
    assert result.voice_reference == 'a'*24+'.wav'
    assert result.voice_name == 'My voice'
    assert not loaded.voice_reference
