import json
from unittest.mock import Mock
from doai.config import Config, load_config, save_config


def test_existing_dock_migrates_once_without_losing_custom_order(tmp_path, monkeypatch):
    monkeypatch.setenv('DOAI_DATA_DIR',str(tmp_path))
    path=tmp_path/'config.json'
    path.write_text(json.dumps({'dock_tabs':['chat','whatsapp','instagram','github']}))
    config=load_config()
    assert config.dock_tabs==['chat','whatsapp','instagram','binance','github']
    config.dock_tabs.remove('binance')
    save_config(config)
    assert 'binance' not in load_config().dock_tabs


def test_reflection_blur_and_opacity_are_independent(tmp_path, monkeypatch):
    monkeypatch.setenv('DOAI_DATA_DIR',str(tmp_path))
    save_config(Config(glass_sheen=.25,glass_blur=0,glass_opacity=.7))
    config=load_config()
    assert (config.glass_sheen,config.glass_blur,config.glass_opacity)==(.25,0,.7)
    config.glass_blur=2;save_config(config)
    assert load_config().glass_sheen==.25


def test_invalid_reflections_do_not_reach_gpu(tmp_path):
    path=tmp_path/'config.json'
    for value in ('oops',float('nan'),float('inf')):
        path.write_text(json.dumps({'glass_sheen':value}))
        assert load_config(path).glass_sheen==.65


def test_material_only_changes_at_animation_boundaries(monkeypatch):
    from doai.island import IslandController
    from doai.services import window_glass
    native=Mock();monkeypatch.setattr(window_glass,'apply_glass',native)
    class Surface:
        window=Mock()
        apply_glass=Mock()
    b=Surface();b.window.winId.return_value=77
    IslandController.surfaceAnimating(b,True)
    for _ in range(60):IslandController.surfaceAnimating(b,True)
    native.assert_called_once_with(77,0)
    IslandController.surfaceAnimating(b,False)
    b.apply_glass.assert_called_once()


def test_futures_disconnect_clears_financial_values(qt_app,monkeypatch):
    import keyring
    from PySide6.QtCore import QObject,Signal
    from doai.services.binance_readonly import BinanceHub
    monkeypatch.setattr(keyring,'delete_password',lambda *_:None)
    class Bridge(QObject):changed=Signal()
    b=Bridge();hub=BinanceHub(b)
    hub.data.update(connected=True,total='1500',pnl='20',available='1000',rows=[{'asset':'BTC'}])
    hub.action('binance_disconnect',{})
    assert all(not hub.snapshot()[key] for key in ('connected','total','pnl','available','rows'))
    hub.timer.stop()
