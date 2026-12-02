"""Opt-in offline voice workers. Dictation audio never leaves RAM."""
from doai.services.microphone import input_stream

import re
import time
import tempfile
import wave
from pathlib import Path
from threading import Event
from .. import platform_win,local_voice
from ..config import data_dir


_input_level = (0.,0.)

def input_level():
    level,stamp=_input_level
    return level if time.monotonic()-stamp<.35 else 0.


def publish_input_level(audio, voiced=True):
    """Publish just the current filtered amplitude; no samples leave the worker."""
    global _input_level
    import numpy as np
    samples=np.asarray(audio,dtype=np.float32)
    rms=float(np.sqrt(np.mean(samples*samples))) if voiced and samples.size else 0.
    # A small floor avoids neon flicker on microphone electrical noise. The
    # compressor makes normal soft speech visible without boosting recorded audio.
    level=max(0.,min(1.,(rms-.003)/.08))**.6 if np.isfinite(rms) else 0.
    _input_level=(level,time.monotonic())


def recognition_hint(name=''):
    # Vocabulary only, never sample imperative sentences that could be echoed
    # by a recognizer over background noise.
    aliases=['Kaito','Кайто'] if name.strip().casefold() in ('kaito','кайто','қайто') else []
    from .personal_dictionary import vocabulary_hint
    base=', '.join(dict.fromkeys(filter(None,[name.strip(),*aliases,'YouTube','Ютуб','Google','Spotify'])))
    return vocabulary_hint(base,wake_name=name or None)


def wake_phrase(text,name):
    if not name.strip():return None
    names=[name.strip()]
    if name.strip().casefold() in ('kaito','кайто','қайто'):names=['kaito','кайто','қайто','кайту']
    pattern=r'^\s*(?:(?:ok|okay|ок|окей|hey|эй)[, ]+)?(?:'+'|'.join(re.escape(n) for n in names)+r')(?=$|[\s,.!?:;])[\s,.!?:;]*(.*)$'
    match=re.match(pattern,text,re.I|re.S)
    return match.group(1).strip() if match else None


def confirmed_kazakh_command(text,name):
    """Remove a dictionary substitution only AFTER Whisper verifies the name.

    Kaito is absent from the Kazakh vocabulary. These ordinary Kazakh words
    must never be used as wake triggers themselves.
    """
    exact=wake_phrase(text,name)
    if exact is not None:return exact
    if name.strip().casefold() in ('kaito','кайто','қайто'):
        match=re.match(r'^(?:қайта|қайда|қайту|қайты|кайта|кайдо|қайдо)[ ,]+(.+)$',text,re.I)
        if match:return match[1].strip()
    return None


def wait_for_phrase(name,language,cancelled,on_detect=lambda:None):
    if local_voice.available():local_voice.prepare(language,cancelled)
    while not cancelled.is_set():
        if local_voice.available():
            value=local_voice.recognize(language,cancelled,hint=recognition_hint(name),wake_name=name,on_detect=on_detect)
        else:value=platform_win.recognize_speech(language,cancelled)
        command=wake_phrase(value,name)
        if command is not None:
            from .voice_text import VoiceText,language_of
            from .personal_dictionary import correct_transcript
            return correct_transcript(VoiceText(command,language_of(value)),wake_name=name)
    return None


def smoke_test():
    """Exercise the packaged wake decoder on a supplied WAV, never a microphone."""
    import os,json
    from .voice_commands import parse_command
    from .speech_acceleration import device
    path=os.environ.get('DOAI_ASR_TEST_AUDIO','')
    if not Path(path).is_file():return 2
    language=os.environ.get('DOAI_ASR_TEST_LANGUAGE','kk')
    if language not in ('kk','ru','en'):return 2
    cancelled=Event();local_voice.prepare(language,cancelled)
    audio=local_voice.decode_local_audio(Path(path),cancelled)
    heard=[];started=time.perf_counter()
    text=local_voice.decode_wake_audio(audio,language,cancelled,'Kaito',recognition_hint('Kaito'),lambda:heard.append(time.perf_counter()-started))
    command=wake_phrase(text,'Kaito');parsed=parse_command(command) if command is not None else None
    result=dict(device=device(),language=language,text=str(text),seconds=round(time.perf_counter()-started,3),wake_seconds=heard,command=parsed.__dict__ if parsed else None,sensors=False)
    (data_dir()/'wake-smoke.json').write_text(json.dumps(result,ensure_ascii=False),encoding='utf-8')
    return 0


def record_and_transcribe(language,stop:Event,cancelled:Event,meeting=False,system=False,auto_stop=False):
    global _input_level
    import numpy as np
    import sounddevice as sd
    from contextlib import nullcontext
    from collections import deque
    from .speech_activity import SpeechActivity,SpeechEndpoint
    activity=SpeechActivity() if auto_stop else None
    if getattr(activity,'available',True) is False:raise RuntimeError('voice_error')
    # Allow a natural pause before the next clause in a spoken task.
    endpoint=SpeechEndpoint(silence_ms=800) if auto_stop else None
    preroll=deque(maxlen=3)
    capturing=not auto_stop
    chunks=[];path=None;writer=None
    if meeting:
        directory=data_dir()/'recording-temp';directory.mkdir(exist_ok=True)
        handle=tempfile.NamedTemporaryFile(suffix='.wav',dir=directory,delete=False);path=Path(handle.name);handle.close()
        writer=wave.open(str(path),'wb');writer.setnchannels(1);writer.setsampwidth(2);writer.setframerate(16000)
    try:
        loop=platform_win.LoopbackCapture() if system else nullcontext(None)
        from .playback_filter import PlaybackFilter
        playback_context=PlaybackFilter() if auto_stop and not system else nullcontext(None)
        with loop as speaker,playback_context as playback,input_stream(samplerate=16000,channels=1,dtype='float32',blocksize=1600) as microphone:
            started=time.monotonic()
            input_samples=0
            while not stop.is_set() and not cancelled.is_set() and time.monotonic()-started<(1800 if meeting else 30 if auto_stop else 120):
                block,_=microphone.read(1600);audio=block[:,0].copy()
                input_samples+=len(audio)
                near=True
                if playback:near,audio=playback.process(audio)
                if not auto_stop:publish_input_level(audio,near)
                if auto_stop:
                    voiced=activity(audio) and near
                    if getattr(activity,'available',True) is False:raise RuntimeError('voice_error')
                    audio=getattr(activity,'filtered',audio)
                    publish_input_level(audio,voiced)
                    ended=endpoint.feed(voiced,len(audio))
                    if capturing and not endpoint.heard_voice and endpoint.silence_ms>=200 and not writer:
                        chunks.clear();capturing=False
                    if not capturing:
                        preroll.append(audio)
                        if voiced:
                            capturing=True
                            # Keep the word onset, but exclude the potentially
                            # long wait between the wake acknowledgment and speech.
                            for previous in list(preroll)[:-1]:
                                if writer:writer.writeframes((np.clip(previous,-1,1)*32767).astype('<i2').tobytes())
                                else:chunks.append(previous)
                    if ended or (not endpoint.heard_voice and input_samples>=6*16000 and endpoint.silence_ms>=300):break
                    if not capturing:continue
                if speaker:
                    system_audio=speaker.read()
                    if len(system_audio):
                        resampled=np.interp(np.linspace(0,len(system_audio)-1,len(audio)),np.arange(len(system_audio)),system_audio)
                        audio=(audio+resampled)*.5
                if writer:writer.writeframes((np.clip(audio,-1,1)*32767).astype('<i2').tobytes())
                else:chunks.append(audio)
        if writer:writer.close();writer=None
        if cancelled.is_set():return ''
        if auto_stop and not endpoint.heard_voice:
            from .voice_text import NoSpeech
            return NoSpeech()
        audio=str(path) if path else np.concatenate(chunks) if chunks else np.zeros(1,dtype=np.float32)
        # Manual speech stays in the selected language even when no words are
        # recognized. English command vocabulary can distort short Kazakh audio.
        return local_voice.transcribe(audio,language,cancelled,speech_segment=auto_stop,fast=auto_stop and language in ('kk','ru','en'))
    finally:
        _input_level=(0.,time.monotonic())
        if writer:writer.close()
        if path:path.unlink(missing_ok=True)


def download_model(progress):
    from huggingface_hub import snapshot_download
    from tqdm.auto import tqdm
    class Progress(tqdm):
        def update(self,amount=1):
            result=super().update(amount)
            if self.total:progress(min(100,int(self.n/self.total*100)))
            return result
    target=data_dir()/'models'/'whisper-base'
    snapshot_download('Systran/faster-whisper-base',token=False,local_dir=target,
        allow_patterns=['config.json','model.bin','tokenizer.json','vocabulary.*','preprocessor_config.json'],tqdm_class=Progress)
    return str(target)
