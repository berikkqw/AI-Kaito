"""Stable input selection shared by wake, dictation and interruption capture."""
from functools import lru_cache
from contextlib import contextmanager
from threading import RLock

_lock=RLock()
_active=0
_pending=False

def refresh():
    global _pending
    with _lock:
        _pending=True
        _refresh_idle()

def _refresh_idle():
    global _pending
    if _pending and not _active:
        import sounddevice as sd
        sd._terminate()
        sd._initialize()
        _pending=False
        devices.cache_clear()

@contextmanager
def input_stream(**kwargs):
    global _active
    import sounddevice as sd
    with _lock:
        _refresh_idle()
        stream=sd.InputStream(device=selected_device(),**kwargs)
        stream.__enter__()
        _active+=1
    try:
        yield stream
    finally:
        with _lock:
            try:stream.__exit__(None,None,None)
            finally:
                _active-=1
                _refresh_idle()


@lru_cache(maxsize=1)
def devices():
    import sounddevice as sd
    result=[dict(id='',label='System default')]
    try:
        hosts=sd.query_hostapis()
        for d in sd.query_devices():
            if d['max_input_channels'] < 1: continue
            host=hosts[d['hostapi']]['name']
            key=host+'|'+d['name']
            if not any(r['id']==key for r in result):
                result.append(dict(id=key,label=d['name']+' ('+host+')'))
    except Exception: pass
    return result

def selected_device():
    import sounddevice as sd
    from ..config import load_config
    chosen=load_config().microphone_device
    if not chosen:return None
    hosts=sd.query_hostapis()
    for index,d in enumerate(sd.query_devices()):
        if d['max_input_channels']>0 and hosts[d['hostapi']]['name']+'|'+d['name']==chosen:
            return index
    # Never silently listen on another microphone after a headset is unplugged.
    raise RuntimeError('Selected microphone disconnected. Choose an input in Settings.')


def refresh_devices():
    """Re-enumerate off the UI thread after cancelled captures release PortAudio."""
    import time
    refresh()
    deadline=time.monotonic()+5
    while time.monotonic()<deadline:
        with _lock:
            if not _pending:return devices()
        time.sleep(.05)
    raise RuntimeError('Microphone capture did not close')
