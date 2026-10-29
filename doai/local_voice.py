"""Local multilingual transcription. Audio stays in RAM and is never uploaded."""
from pathlib import Path
from threading import Lock
import sys
import time

_model = None
_models = {}
_lock = Lock()


def model_directory(fast=False):
    from .config import data_dir
    root = Path(sys.executable).parent if getattr(sys, 'frozen', False) else Path(__file__).resolve().parents[1]
    for small in (data_dir()/'models'/'whisper-small',root/'models'/'whisper-small'):
        if not fast and (small/'model.bin').is_file():return small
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


def transcribe(audio, language, cancelled, hint=None,fast=False,speech_segment=False):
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
        path=str(model_directory(fast))
        if path not in _models:
            _models[path] = WhisperModel(path, device='cpu', compute_type='int8', cpu_threads=4, local_files_only=True)
        _model=_models[path]
        import numpy as np
        audio=np.asarray(audio,dtype=np.float32)
        audio=audio-float(audio.mean()) if len(audio) else audio
        peak=float(np.max(np.abs(audio))) if len(audio) else 0
        if peak>.001:audio=audio*min(8.,.9/peak)
        segments, _ = _model.transcribe(audio, language=language, beam_size=1 if fast or speech_segment else 3, vad_filter=not (fast or speech_segment), condition_on_previous_text=False,initial_prompt=hint,temperature=0.0,max_new_tokens=40 if fast else 96 if speech_segment else None)
        text = []
        for segment in segments:
            if cancelled.is_set():
                return ''
            if getattr(segment,'avg_logprob',0)<-1.2 or getattr(segment,'compression_ratio',0)>2.4:continue
            text.append(segment.text.strip())
        return ' '.join(text)


def recognize(language, cancelled, hint=None,wake_name='',on_detect=lambda:None):
    import numpy as np
    import sounddevice as sd
    from collections import deque
    preroll=deque(maxlen=3)
    samples = []
    started = time.monotonic()
    last_voice = None
    with sd.InputStream(samplerate=16000, channels=1, dtype='float32', blocksize=1600) as stream:
        while not cancelled.is_set() and time.monotonic() - started < 12:
            block, overflowed = stream.read(1600)
            audio=block[:,0].copy()
            voiced=float(np.sqrt(np.mean(block * block))) > 0.005
            if last_voice is None:
                preroll.append(audio)
                if voiced:samples.extend(preroll)
            else:samples.append(audio)
            if voiced:
                last_voice = time.monotonic()
            if last_voice and time.monotonic() - last_voice > (.35 if wake_name else .8):
                break
    if cancelled.is_set() or not samples or last_voice is None:
        return ''
    audio=np.concatenate(samples)
    if wake_name:
        from .services.voice import wake_phrase
        decode='ru' if wake_name.strip().casefold() in ('kaito','кайто','қайто') else language
        text=transcribe(audio,decode,cancelled,hint=hint,fast=True)
        command=wake_phrase(text,wake_name)
        if command is not None and not cancelled.is_set():
            on_detect()
            if command:
                from .services.voice_commands import parse_command
                if parse_command(command) is not None:return text
                accurate=transcribe(audio,language,cancelled,hint=hint,speech_segment=True)
                refined=wake_phrase(accurate,wake_name)
                return wake_name+', '+refined if refined is not None else wake_name
        return text
    return transcribe(audio,language,cancelled,hint=hint)
