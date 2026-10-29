"""Local multilingual transcription. Audio stays in RAM and is never uploaded."""
from pathlib import Path
from threading import Lock
import sys
import time

_model = None
_lock = Lock()


def model_directory():
    from .config import data_dir
    downloaded=data_dir()/'models'/'whisper-base'
    if (downloaded/'model.bin').exists():return downloaded
    root = Path(sys.executable).parent if getattr(sys, 'frozen', False) else Path(__file__).resolve().parents[1]
    return root / 'models' / 'whisper-base'


def available():
    return (model_directory() / 'model.bin').is_file()


def decode_local_audio(path,cancelled):
    """Use the installed PyAV API, without obsolete metadata_errors kwargs."""
    import av
    import numpy as np
    path=Path(path)
    if not path.is_file():raise ValueError('voice_error')
    chunks=[]
    with av.open(str(path)) as container:
        resampler=av.AudioResampler(format='fltp',layout='mono',rate=16000)
        for frame in container.decode(audio=0):
            if cancelled.is_set():return np.zeros(0,dtype=np.float32)
            for converted in resampler.resample(frame):chunks.append(converted.to_ndarray().reshape(-1).copy())
        for converted in resampler.resample(None):chunks.append(converted.to_ndarray().reshape(-1).copy())
    return np.concatenate(chunks) if chunks else np.zeros(0,dtype=np.float32)


def transcribe(audio, language, cancelled, hint=None):
    global _model
    if cancelled.is_set():
        return ''
    if isinstance(audio,(str,Path)):
        audio=decode_local_audio(audio,cancelled)
        if cancelled.is_set() or not len(audio):return ''
    from faster_whisper import WhisperModel
    with _lock:
        if cancelled.is_set():
            return ''
        if _model is None:
            _model = WhisperModel(str(model_directory()), device='cpu', compute_type='int8', cpu_threads=4, local_files_only=True)
        segments, _ = _model.transcribe(audio, language=language, beam_size=3, vad_filter=True, condition_on_previous_text=False,initial_prompt=hint)
        text = []
        for segment in segments:
            if cancelled.is_set():
                return ''
            text.append(segment.text.strip())
        return ' '.join(text)


def recognize(language, cancelled, hint=None):
    import numpy as np
    import sounddevice as sd
    samples = []
    started = time.monotonic()
    last_voice = None
    with sd.InputStream(samplerate=16000, channels=1, dtype='float32', blocksize=1600) as stream:
        while not cancelled.is_set() and time.monotonic() - started < 12:
            block, overflowed = stream.read(1600)
            samples.append(block[:, 0].copy())
            if float(np.sqrt(np.mean(block * block))) > 0.008:
                last_voice = time.monotonic()
            if last_voice and time.monotonic() - last_voice > .8:
                break
    if cancelled.is_set() or not samples or last_voice is None:
        return ''
    return transcribe(np.concatenate(samples), language, cancelled,hint=hint)
