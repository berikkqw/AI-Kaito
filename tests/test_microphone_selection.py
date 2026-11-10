from doai.config import Config,save_config
from doai.services.microphone import selected_device
import pytest

def test_default_input():
    assert selected_device() is None

def test_device_survives_reorder(monkeypatch):
    import sounddevice as sd
    save_config(Config(microphone_device='WASAPI|Headset'))
    monkeypatch.setattr(sd,'query_hostapis',lambda:[{'name':'WASAPI'}])
    monkeypatch.setattr(sd,'query_devices',lambda:[{'name':'Speakers','hostapi':0,'max_input_channels':0},{'name':'Headset','hostapi':0,'max_input_channels':1}])
    assert selected_device()==1

def test_unplugged_does_not_switch_to_other_mic(monkeypatch):
    import sounddevice as sd
    save_config(Config(microphone_device='WASAPI|Headset'))
    monkeypatch.setattr(sd,'query_hostapis',lambda:[])
    monkeypatch.setattr(sd,'query_devices',lambda:[])
    with pytest.raises(RuntimeError,match='disconnected'):selected_device()

def test_refresh_waits_for_capture_to_close(monkeypatch):
    import sounddevice as sd
    from doai.services import microphone as m
    from unittest.mock import MagicMock
    calls=[]
    stream=MagicMock()
    stream.__exit__.side_effect=lambda *args:calls.append('close')
    monkeypatch.setattr(sd,'InputStream',lambda **kwargs:stream)
    monkeypatch.setattr(sd,'_terminate',lambda:calls.append('terminate'))
    monkeypatch.setattr(sd,'_initialize',lambda:calls.append('initialize'))
    monkeypatch.setattr(m,'_active',0)
    monkeypatch.setattr(m,'_pending',False)
    with m.input_stream(samplerate=16000):
        m.refresh()
        assert calls==[]
    assert calls==['close','terminate','initialize']
    assert not m._pending and m._active==0

def test_refresh_invalidates_cached_device_list(monkeypatch):
    import sounddevice as sd
    from doai.services import microphone as m
    rows=[]
    monkeypatch.setattr(sd,'query_hostapis',lambda:[{'name':'MME'}])
    monkeypatch.setattr(sd,'query_devices',lambda:list(rows))
    monkeypatch.setattr(sd,'_terminate',lambda:None)
    monkeypatch.setattr(sd,'_initialize',lambda:rows.append({'name':'USB headset','hostapi':0,'max_input_channels':1}))
    m.devices.cache_clear()
    assert len(m.devices())==1
    m.refresh()
    assert m.devices()[1]['id']=='MME|USB headset'
    m.devices.cache_clear()


def test_device_removal_and_reconnection(monkeypatch):
    import sounddevice as sd
    from doai.services import microphone as m
    rows=[{'name':'USB','hostapi':0,'max_input_channels':1}]
    monkeypatch.setattr(sd,'query_hostapis',lambda:[{'name':'MME'}])
    monkeypatch.setattr(sd,'query_devices',lambda:list(rows))
    monkeypatch.setattr(sd,'_terminate',lambda:None)
    monkeypatch.setattr(sd,'_initialize',lambda:None)
    monkeypatch.setattr(m,'_active',0)
    monkeypatch.setattr(m,'_pending',False)
    save_config(Config(microphone_device='MME|USB'))
    assert m.refresh_devices()[1]['id']=='MME|USB'
    rows.clear()
    assert m.refresh_devices()==[{'id':'','label':'System default'}]
    with pytest.raises(RuntimeError):m.selected_device()
    rows.append({'name':'USB','hostapi':0,'max_input_channels':1})
    assert m.refresh_devices()[1]['id']=='MME|USB'
    assert m.selected_device()==0
    m.devices.cache_clear()


def test_native_device_event_requests_refresh(monkeypatch):
    import ctypes
    from ctypes import wintypes
    from doai.island import NativeHotkey
    from doai import platform_win
    monkeypatch.setattr(platform_win,'is_hotkey_message',lambda *args:False)
    calls=[]
    event=NativeHotkey(lambda:None,lambda:calls.append('refresh'))
    msg=wintypes.MSG();msg.message=0x0219;msg.wParam=0x8004
    assert event.nativeEventFilter(b'windows_generic_MSG',ctypes.addressof(msg))==(False,0)
    assert calls==['refresh']
