"""Local multilingual transcription. Audio stays in RAM and is never uploaded."""
from pathlib import Path
from threading import Lock
import sys
import time

_model = None
_models = {}
_prepared = set()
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


def _whisper_model(fast=False):
    from faster_whisper import WhisperModel
    path=str(model_directory(fast))
    if path not in _models:
        _models[path]=WhisperModel(path,device='cpu',compute_type='int8',cpu_threads=4,local_files_only=True)
    return _models[path]


def prepare(language,cancelled):
    """Load recognition weights before listening, never on the UI thread."""
    with _lock:
        if cancelled.is_set():return
        model=_whisper_model(True)
        key=str(model_directory(True))
        if key not in _prepared:
            import numpy as np
            segments,_=model.transcribe(np.zeros(8000,dtype=np.float32),language='ru',beam_size=1,vad_filter=False,temperature=0,max_new_tokens=1)
            for _ in segments:
                if cancelled.is_set():return
            _prepared.add(key)
    if not cancelled.is_set():
        from .services.speech_activity import SpeechActivity
        SpeechActivity()
    if language in ('kk','auto') and not cancelled.is_set():
        from .services import kazakh_asr
        if kazakh_asr.available():kazakh_asr.prepare()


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
    if language=='auto' and not fast:
        return multilingual(audio,cancelled,hint,speech_segment)
    if language=='kk' and not fast:
        from .services import kazakh_asr
        if kazakh_asr.available():return kazakh_asr.transcribe(audio,cancelled,strict=speech_segment)
    with _lock:
        if cancelled.is_set():
            return ''
        _model=_whisper_model(fast)
        import numpy as np
        audio=np.asarray(audio,dtype=np.float32)
        audio=audio-float(audio.mean()) if len(audio) else audio
        peak=float(np.max(np.abs(audio))) if len(audio) else 0
        if peak>.001:audio=audio*min(8.,.9/peak)
        segments, info = _model.transcribe(audio, language=None if language=='auto' else language, beam_size=1 if fast or speech_segment else 3, vad_filter=not (fast or speech_segment), condition_on_previous_text=False,initial_prompt=hint,temperature=0.0,max_new_tokens=96 if fast or speech_segment else None)
        text = []
        for segment in segments:
            if cancelled.is_set():
                return ''
            if getattr(segment,'avg_logprob',0)<-1.2 or getattr(segment,'compression_ratio',0)>2.4:continue
            text.append(segment.text.strip())
        from .services.voice_text import VoiceText,language_of
        value=' '.join(text)
        detected=getattr(info,'language',language)
        return VoiceText(value,language_of(value,detected))


def multilingual(audio,cancelled,hint=None,speech_segment=True,wake_name=''):
    from .services.voice_text import VoiceText,language_of,has_negation
    from .services.voice import wake_phrase,confirmed_kazakh_command
    from .services.voice_commands import parse_command
    from .services import kazakh_asr
    def content(value):
        if not wake_name:return value
        result=wake_phrase(value,wake_name)
        if result is None:result=confirmed_kazakh_command(value,wake_name)
        return result if result is not None else ''
    automatic=transcribe(audio,'auto',cancelled,hint=hint,fast=True)
    command=content(automatic)
    parsed=parse_command(command)
    if has_negation(command) or (parsed is not None and (parsed.kind=='website' or getattr(automatic,'language','') in ('en','ru'))):
        return VoiceText(command,language_of(command,getattr(automatic,'language','kk')))
    if command and getattr(automatic,'language','') in ('en','ru'):
        return VoiceText(command,automatic.language)
    kazakh=transcribe(audio,'kk',cancelled,speech_segment=speech_segment) if kazakh_asr.available() else ''
    localized=content(kazakh)
    if cancelled.is_set():return VoiceText('')
    if has_negation(localized) or parse_command(localized) is not None:
        return VoiceText(localized,'kk')
    if parse_command(command) is not None:
        return VoiceText(command,language_of(automatic))
    # Foreign brand names are never inferred from a similar-looking Kazakh word.
    # Separate language passes may recover a mixed-language exact command.
    for alternate_language in ('en','ru'):
        if cancelled.is_set():return VoiceText('')
        alternate=transcribe(audio,alternate_language,cancelled,hint=hint,fast=True)
        recovered=content(alternate)
        if parse_command(recovered) is not None or has_negation(recovered):
            return VoiceText(recovered,language_of(recovered,alternate_language))
    if localized and (language_of(localized)=='kk' or getattr(automatic,'language','')=='kk'):
        return VoiceText(localized,'kk')
    return VoiceText(command,language_of(automatic))


def recognize(language, cancelled, hint=None,wake_name='',on_detect=lambda:None):
    import numpy as np
    import sounddevice as sd
    from collections import deque
    from .services.speech_activity import SpeechActivity
    activity=SpeechActivity()
    preroll=deque(maxlen=3)
    samples = []
    started = time.monotonic()
    last_voice = None
    with sd.InputStream(samplerate=16000, channels=1, dtype='float32', blocksize=1600) as stream:
        while not cancelled.is_set() and time.monotonic() - started < 12:
            block, overflowed = stream.read(1600)
            audio=block[:,0].copy()
            voiced=activity(audio)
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
        if command is None and language=='auto':
            text=transcribe(audio,'auto',cancelled,hint=hint,fast=True)
            command=wake_phrase(text,wake_name)
        if command is not None and not cancelled.is_set():
            on_detect()
            if command:
                from .services.voice_commands import parse_command
                # Preserve a valid mixed-language command before any Kazakh pass.
                if parse_command(command) is not None:return text
                if language=='auto':
                    from .services.voice_text import VoiceText
                    refined=multilingual(audio,cancelled,hint,True,wake_name)
                    return VoiceText(wake_name+', '+refined,refined.language)
                from .services import kazakh_asr
                if language=='kk' and kazakh_asr.available():
                    from .services.voice import confirmed_kazakh_command
                    accurate=transcribe(audio,language,cancelled,speech_segment=True)
                    refined=confirmed_kazakh_command(accurate,wake_name)
                    if refined is not None:return wake_name+', '+refined
                if parse_command(command) is not None:return text
                if language=='kk' and kazakh_asr.available():return wake_name
                accurate=transcribe(audio,language,cancelled,hint=hint,speech_segment=True)
                refined=wake_phrase(accurate,wake_name)
                return wake_name+', '+refined if refined is not None else wake_name
        return text
    return transcribe(audio,language,cancelled,hint=hint)
