import pytest

from doai.config import Config
from doai.services.agent_preferences import AgentPreferenceStore, effective_config


def test_individual_styles_persist_and_do_not_mutate_config(tmp_path):
    path = tmp_path / 'styles.json'
    store = AgentPreferenceStore(path)
    config = Config(personality='global', tts_voice='system', mascot_skin='orbit',
                    natural_voice_consent=True, agent_skins={'other': 'moth'})
    store.save('claude_cli', dict(personality='warm and concise', voice='natural',
                                  gender='male', skin='cat'))
    effective = effective_config(config, 'claude_cli', AgentPreferenceStore(path).snapshot())
    assert effective.personality == 'warm and concise'
    assert effective.tts_voice == 'natural'
    assert effective.natural_voice_gender == 'male'
    assert effective.mascot_skin == 'cat'
    assert (config.personality, config.tts_voice, config.mascot_skin) == ('global', 'system', 'orbit')
    other = effective_config(config, 'other', store.snapshot())
    assert other.personality == 'global' and other.mascot_skin == 'moth'
    assert store.delete('claude_cli') and not store.delete('claude_cli')


@pytest.mark.parametrize('voice', ['natural', 'clone'])
def test_style_never_bypasses_voice_consent_or_missing_reference(voice):
    config = Config(tts_voice='system', natural_voice_consent=False, voice_reference='')
    row = {'one': dict(personality='', voice=voice, gender='female', skin='nova')}
    result = effective_config(config, 'one', row)
    assert result.tts_voice == 'system'
    assert not result.natural_voice_consent and result.voice_reference == ''


def test_inherit_preserves_existing_voice_sample_and_credentials():
    config = Config(tts_voice='clone', voice_reference='a' * 24 + '.wav',
                    voice_name='My reference', personality='usual personality',
                    agent_profiles=[dict(id='api', endpoint='https://example.test')])
    row = {'api': dict(personality='', voice='inherit', gender='female', skin='ghost')}
    result = effective_config(config, 'api', row)
    assert result.tts_voice == 'clone' and result.voice_reference == config.voice_reference
    assert result.voice_name == config.voice_name and result.personality == config.personality
    assert result.agent_profiles == config.agent_profiles
    result.agent_profiles.clear()
    assert config.agent_profiles


@pytest.mark.parametrize('style', [dict(voice='unknown'), dict(gender='unknown'),
                                  dict(skin='bad'), dict(personality='x'*1201),
                                  dict(share_memory='yes')])
def test_bad_style_rejected_atomically(tmp_path, style):
    store = AgentPreferenceStore(tmp_path / 'styles.json')
    with pytest.raises(ValueError):
        store.save('one', style)
    assert store.snapshot() == {}


def test_new_remote_fallback_requires_its_own_memory_permission(tmp_path):
    config = Config(share_personal_context=True, agent_profiles=[
        dict(id='remote', kind='compatible', endpoint='https://example.com/v1')])
    store = AgentPreferenceStore(tmp_path / 'styles.json')
    assert effective_config(config, 'claude_cli', {}).share_personal_context
    assert effective_config(config, 'ollama', {}).share_personal_context
    assert not effective_config(config, 'remote', {}).share_personal_context
    store.save('remote', dict(skin='cat'))
    assert not effective_config(config, 'remote', store.snapshot()).share_personal_context
    row = store.get('remote');row['share_memory'] = True;store.save('remote', row)
    assert effective_config(config, 'remote', store.snapshot()).share_personal_context
    config.share_personal_context = False
    assert not effective_config(config, 'remote', store.snapshot()).share_personal_context
    assert not effective_config(config, 'anthropic', store.snapshot()).share_personal_context


@pytest.mark.parametrize('url,allowed', [('http://localhost:11434/v1', True),
    ('http://127.0.0.1:1234/v1', True), ('http://[::1]:1234/v1', True),
    ('http://localhost.example.com/v1', False), ('https://example.com/v1', False)])
def test_only_loopback_compatible_inherits_local_memory_consent(url, allowed):
    config = Config(share_personal_context=True, agent_profiles=[
        dict(id='custom', kind='compatible', endpoint=url)])
    assert effective_config(config, 'custom', {}).share_personal_context is allowed
