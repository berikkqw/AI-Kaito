"""Kazakh-only offline ASR. A fixed local path prevents implicit downloads."""
import json
import sys
from pathlib import Path
from threading import Lock

_models = {}
_lock = Lock()
_decode_lock = Lock()
_recognizers = {}
MODEL_NAME = 'vosk-model-small-kz-0.42'


def model_directory():
    from ..config import data_dir
    root=Path(sys.executable).parent if getattr(sys,'frozen',False) else Path(__file__).resolve().parents[2]
    for directory in (data_dir()/'models'/MODEL_NAME,root/'models'/MODEL_NAME):
        if all((directory/file).is_file() for file in ('am/final.mdl','conf/model.conf','graph/Gr.fst','graph/HCLr.fst')):
            return directory
    return None


def available():
    return model_directory() is not None


def prepare():
    directory=model_directory()
    if directory is None:raise ValueError('voice_model_missing')
    with _lock:
        key=str(directory)
        if key not in _models:
            from vosk import Model,SetLogLevel,KaldiRecognizer
            SetLogLevel(-1)
            model=Model(key)
            recognizer=KaldiRecognizer(model,16000)
            recognizer.SetWords(True)
            recognizer.AcceptWaveform(b'\0'*16000)
            recognizer.FinalResult()
            recognizer.Reset()
            _models[key]=model
            _recognizers[key]=recognizer
        return _models[key]


def transcribe(audio,cancelled,strict=False):
    if cancelled.is_set():return ''
    import numpy as np
    prepare()
    if cancelled.is_set():return ''
    # Consistent context at both edges helps the online decoder when VAD trims
    # the leading silence. This is decoder padding, not a recording delay.
    pcm=b'\0'*6400+(np.clip(audio,-1,1)*32767).astype('<i2').tobytes()+b'\0'*6400
    while not _decode_lock.acquire(timeout=.05):
        if cancelled.is_set():return ''
    try:
        recognizer=_recognizers[str(model_directory())]
        recognizer.Reset()
        results=[]
        for start in range(0,len(pcm),8000):
            if cancelled.is_set():return ''
            if recognizer.AcceptWaveform(pcm[start:start+8000]):results.append(json.loads(recognizer.Result()))
        results.append(json.loads(recognizer.FinalResult()))
    finally:
        _decode_lock.release()
    if cancelled.is_set():return ''
    words=[word for result in results for word in result.get('result',[])]
    # Reject the whole utterance rather than deleting an uncertain negation.
    if not words or sum(word['conf'] for word in words)/len(words)<.6:return ''
    if strict and min(word['conf'] for word in words)<.45:return ''
    return ' '.join(result.get('text','').strip() for result in results).strip()


def smoke_test():
    """Exercise packaged native ASR without opening any input device."""
    import os,time
    import numpy as np
    from threading import Event
    from ..local_voice import transcribe as recognize
    from ..config import data_dir
    from .speech_activity import SpeechActivity
    prepare()
    assert recognize(np.zeros(16000,dtype=np.float32),'kk',Event())==''
    assert not SpeechActivity()(np.zeros(1600,dtype=np.float32))
    path=os.environ.get('DOAI_ASR_TEST_AUDIO')
    started=time.perf_counter()
    text=recognize(Path(path),'kk',Event()) if path else ''
    result=dict(model=MODEL_NAME,transcript=text,seconds=round(time.perf_counter()-started,3),sensors=False)
    (data_dir()/'kazakh-smoke.json').write_text(json.dumps(result,ensure_ascii=False),encoding='utf-8')
    return 0
