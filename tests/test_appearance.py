import json
import pytest
from doai.config import Config,load_config,save_config
from test_voice_commands import bridge


def test_full_color_and_light_settings_roundtrip(tmp_path):
    path=tmp_path/'config.json'
    save_config(Config(skin_color='#2cf0bd',glow_strength=.83,glow_spectrum=True),path)
    config=load_config(path)
    assert (config.skin_color,config.glow_strength,config.glow_spectrum)==('#2CF0BD',.83,True)


@pytest.mark.parametrize('value,expected',[(0,0.),(1,1.),(-3,0.),(12,1.),(float('nan'),.75),(True,.75),('1',.75)])
def test_corrupt_light_settings_are_bounded(tmp_path,value,expected):
    path=tmp_path/'config.json';path.write_text(json.dumps(dict(glow_strength=value,skin_color='url(https://invalid)')))
    config=load_config(path)
    assert config.glow_strength==expected and config.skin_color==''


def test_live_preview_does_not_rebuild_provider_or_write_every_slider_step(bridge):
    from unittest.mock import Mock
    b=bridge;b.rebuild_provider=Mock();b.run_job=Mock()
    try:
        for value in (.1,.2,.6,.9):b.action('appearance_update',json.dumps(dict(glowStrength=value)))
        b.action('appearance_update',json.dumps(dict(skinColor='#00ff80',glowSpectrum=True)))
        assert b.state['skinColor']=='#00FF80' and b.state['glowStrength']==.9 and b.state['glowSpectrum']
        assert b.appearance_save_timer.isActive()
        b.rebuild_provider.assert_not_called();b.run_job.assert_not_called()
    finally:b.appearance_save_timer.stop()


def test_invalid_update_cannot_partially_change_color(bridge):
    b=bridge;original=b.config.skin_color
    b.action('appearance_update',json.dumps(dict(skinColor='#ff0000',glowSpectrum='yes')))
    assert b.config.skin_color==original and not b.appearance_save_timer.isActive()


def test_auto_color_reset_and_appearance_navigation(bridge):
    b=bridge
    try:
        b.action('appearance_update',json.dumps(dict(skinColor='')))
        b.action('appearance','{}')
        assert b.page=='appearance' and b.level==3 and not b.voice_only
        assert b.state['skinColor']==''
    finally:b.appearance_save_timer.stop()


def test_emotion_preview_is_bounded_to_known_visual_states(bridge):
    for emotion in ('happy','offended','thinking','sleepy','special','listening'):
        bridge.action('character_emotion',json.dumps(dict(emotion=emotion)))
        assert bridge.expression==emotion and bridge.reaction_timer.isActive()
    before=bridge.reaction_serial
    bridge.action('character_emotion',json.dumps(dict(emotion='run_command')))
    assert bridge.reaction_serial==before
    bridge.clear_expression()
