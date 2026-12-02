from unittest.mock import Mock
import pytest
from doai.config import Config,save_config,load_config


@pytest.mark.parametrize('theme',['dark','light','system','glass'])
def test_theme_roundtrip(tmp_path,monkeypatch,theme):
    monkeypatch.setenv('DOAI_DATA_DIR',str(tmp_path))
    save_config(Config(island_theme=theme,glass_opacity=.6,panel_radius=12))
    cfg=load_config()
    assert (cfg.island_theme,cfg.glass_opacity,cfg.panel_radius)==(theme,.6,12)


def test_native_claude_keeps_permissions_and_no_shell(tmp_path,monkeypatch):
    from doai.services import claude_terminal as terminal
    monkeypatch.setattr(terminal,'executable',lambda _: 'claude.exe')
    launch=Mock(return_value=Mock(pid=12))
    monkeypatch.setattr(terminal.subprocess,'Popen',launch)
    assert terminal.launch('make a project','opus',tmp_path)==12
    args=launch.call_args.args[0]
    assert args==['claude.exe','--model','opus','--permission-mode','default','--','make a project']
    assert 'shell' not in launch.call_args.kwargs
    assert '--safe-mode' not in args and '--dangerously-skip-permissions' not in args


def test_input_meter_expires_without_audio_storage(monkeypatch):
    from doai.services import voice
    monkeypatch.setattr(voice,'_input_level',(.7,100))
    monkeypatch.setattr(voice.time,'monotonic',lambda:100.1)
    assert voice.input_level()==.7
    monkeypatch.setattr(voice.time,'monotonic',lambda:101)
    assert voice.input_level()==0


@pytest.mark.parametrize('mode',[0,1,2])
def test_native_glass_material_roundtrip(tmp_path,monkeypatch,mode):
    monkeypatch.setenv('DOAI_DATA_DIR',str(tmp_path))
    save_config(Config(island_theme='glass',glass_blur=mode))
    assert load_config().glass_blur==mode


def test_invalid_glass_settings_fall_back_without_poisoning_qml(tmp_path):
    import json
    path=tmp_path/'config.json'
    path.write_text(json.dumps({'glass_blur':'invalid','glass_opacity':float('nan')}))
    config=load_config(path)
    assert config.glass_blur==2 and config.glass_opacity==.82


@pytest.mark.parametrize('opacity',[.08,.2,1.])
def test_clear_glass_opacity_survives_restart(tmp_path,monkeypatch,opacity):
    monkeypatch.setenv('DOAI_DATA_DIR',str(tmp_path))
    save_config(Config(island_theme='glass',glass_opacity=opacity))
    assert load_config().glass_opacity==opacity
