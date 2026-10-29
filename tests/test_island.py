import json
from doai.island import IslandController


def test_onboarding_validates_and_persists(qt_app):
    from doai.config import load_config
    bridge = IslandController(qt_app, integration=False)
    bridge.action('save_settings', json.dumps({'name':'  '}))
    assert bridge.page == 'onboarding'
    bridge.action('save_settings', json.dumps({'name':'Test Name','reduce_motion':True}))
    bridge.pool.waitForDone(3000)
    qt_app.processEvents()
    assert load_config().name == 'Test Name'
    assert bridge.state['reduceMotion']
    bridge.clock.stop()


def test_always_permission_needs_second_confirmation(qt_app):
    bridge=IslandController(qt_app,integration=False)
    called=[]
    bridge.confirm('A specific action',lambda:called.append(True),remember=True)
    key=bridge.approval['id']
    bridge.resolve_request(key,True,True)
    assert not called
    assert bridge.approval['confirmAlways']
    bridge.resolve_request(key,True,True,True)
    assert called==[True]
    bridge.clock.stop();bridge.pool.waitForDone(3000);qt_app.processEvents()


def test_mask_tracks_only_visible_shape(qt_app):
    from PySide6.QtGui import QWindow
    from PySide6.QtCore import QPoint
    bridge = IslandController(qt_app, integration=False)
    window = QWindow()
    bridge.bind(window)
    bridge.mask(100,10,320,56,28)
    assert window.mask().contains(QPoint(220,30))
    assert not window.mask().contains(QPoint(20,30))
    bridge.clock.stop()
