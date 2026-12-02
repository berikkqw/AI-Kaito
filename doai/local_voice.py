"""Local multilingual transcription. Audio stays in RAM and is never uploaded."""
from doai.services.microphone import input_stream

from pathlib import Path
from threading import Lock, Timer
import sys
import time

_model = None
_models = {}
_prepared = set()
_lock = Lock()
_last_used = {}
_cache_timer = None
_SECONDARY_IDLE_SECONDS = 45


def _drop_model(key):
    """Called under _lock, after all segment iterators have finished."""
    global _model
    model = _models.pop(key, None)
    _last_used.pop(key, None)
    if model is None:return
    _prepared.discard(id(model))
    if _model is model:_model = None
    model.release()


def _expire_models():
    global _cache_timer
    with _lock:
        _cache_timer = None
        now = time.monotonic()
        for key in list(_models):
            # Keep the fast wake model warm; verification/dictation weights
            # are useful for a short conversation, not for the entire day.
            if key != _wake_key() and now - _last_used.get(key, 0) >= _SECONDARY_IDLE_SECONDS:
                _drop_model(key)
        _schedule_expiry()


def _wake_key():
    from .services import speech_acceleration
    device = speech_acceleration.device()
    return (str(model_directory(device != 'cuda')), device)


def _schedule_expiry():
    global _cache_timer
    deadlines = [_last_used.get(key, 0) + _SECONDARY_IDLE_SECONDS for key in _models if key != _wake_key()]
    if _cache_timer is None and deadlines:
        _cache_timer = Timer(max(.1, min(deadlines) - time.monotonic()), _expire_models)
        _cache_timer.daemon = True
        _cache_timer.start()


def release_models():
    """Release idle ASR weights when voice is disabled; never race a decode."""
    global _cache_timer
    with _lock:
        if _cache_timer is not None:_cache_timer.cancel()
        _cache_timer = None
        for key in list(_models):_drop_model(key)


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
    from .services.jarvis_speech import load_model
    from .services import speech_acceleration
    device=speech_acceleration.device()
    path=str(model_directory(False if device=='cuda' else fast))
    key=(path,device)
    if key not in _models:
        try:_models[key]=load_model(path,device)
        except (RuntimeError,OSError):
            if device!='cuda':raise
            speech_acceleration.disable()
            return _whisper_model(fast)
    _last_used[key] = time.monotonic()
    _schedule_expiry()
    return _models[key]


def prepare(language,cancelled):
    """Load recognition weights before listening, never on the UI thread."""
    with _lock:
        if cancelled.is_set():return
        for attempt in range(2):
            try:
                model=_whisper_model(True)
                key=id(model)
                if key not in _prepared:
                    import numpy as np
                    segments,_=model.transcribe(np.zeros(8000,dtype=np.float32),language='ru',beam_size=1,vad_filter=False,temperature=0,max_new_tokens=1)
                    for _ in segments:
                        if cancelled.is_set():return
                    _prepared.add(key)
                break
            except (RuntimeError,OSError):
                from .services import speech_acceleration
                if attempt or speech_acceleration.device()!='cuda':raise
                speech_acceleration.disable()
                _prepared.clear()
                for key in list(_models):
                    if key[1]=='cuda':_drop_model(key)
    if not cancelled.is_set():
        from .services.speech_activity import SpeechActivity
        SpeechActivity()
    # Fixed-language live speech uses Whisper. Vosk is loaded lazily for long
    # Kazakh dictation; warming it here used to delay the wake listener.
    if language=='auto' and not cancelled.is_set():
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


def transcribe(audio, language, cancelled, hint=None,fast=False,speech_segment=False,personal=True):
    """Apply user vocabulary to final dictation; raw wake verification opts out."""
    from .services.personal_dictionary import correct_transcript, vocabulary_hint
    if cancelled.is_set():return ''
    result=_transcribe(audio,language,cancelled,hint=vocabulary_hint(hint) if personal else hint,fast=fast,speech_segment=speech_segment)
    if cancelled.is_set():return ''
    if language in ('kk','ru','en'):
        from .services.voice_text import VoiceText
        result=VoiceText(result,language)
    return correct_transcript(result) if personal else result


def _transcribe(audio, language, cancelled, hint=None,fast=False,speech_segment=False):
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
        for attempt in range(2):
            try:
                # Short live requests use the same CPU model warmed by prepare.
                # CUDA still selects the accurate small model. Long dictation
                # keeps its separate accuracy-first path.
                _model=_whisper_model(fast or (speech_segment and language in ('en','ru')))
                import numpy as np
                audio=np.asarray(audio,dtype=np.float32)
                audio=audio-float(audio.mean()) if len(audio) else audio
                peak=float(np.max(np.abs(audio))) if len(audio) else 0
                if peak>.001:audio=audio*min(8.,.9/peak)
                segments, info = _model.transcribe(audio, language=None if language=='auto' else language, beam_size=1 if fast or speech_segment else 3, vad_filter=not (fast or speech_segment), condition_on_previous_text=False,initial_prompt=hint,temperature=0.0,max_new_tokens=96 if fast or speech_segment else None)
                text = []
                confidence = []
                for segment in segments:
                    if cancelled.is_set():
                        return ''
                    if getattr(segment,'avg_logprob',0)<-1.2 or getattr(segment,'compression_ratio',0)>2.4:
                        if fast and language in ('kk','ru'):return ''
                        continue
                    # Do not turn confidently non-speech audio into a name or command.
                    if getattr(segment,'no_speech_prob',0)>.6 and getattr(segment,'avg_logprob',0)<-.5:continue
                    text.append(segment.text.strip())
                    confidence.append(getattr(segment,'avg_logprob',0))
                from .services.voice_text import VoiceText,language_of
                value=' '.join(text)
                # Whisper occasionally copies its comma-separated vocabulary hint on noise.
                if hint and value:
                    import re
                    listed=[v.strip().casefold() for v in re.split(r'[,;]',value.strip(' .!?'))]
                    vocabulary={v.strip().casefold() for v in hint.split(',')}
                    if len(listed)>=3 and max(confidence,default=0)<-.6 and all(v in vocabulary for v in listed):
                        return ''
                # On ambiguous live KK/RU speech, listen again to the same samples.
                # Never turn a disagreement about the action or its target into a command.
                if fast and language in ('kk','ru') and value and confidence and min(confidence)<-.55:
                    from .services.voice_text import has_negation
                    if has_negation(value):
                        return VoiceText(value,language)
                    better=_whisper_model(False)
                    checked,_=better.transcribe(audio,language=language,beam_size=3,
                        vad_filter=False,condition_on_previous_text=False,temperature=0.0,
                        max_new_tokens=96)
                    parts=[]
                    for part in checked:
                        if cancelled.is_set():return ''
                        if (getattr(part,'avg_logprob',0)<-.9 or getattr(part,'no_speech_prob',0)>.6
                                or getattr(part,'compression_ratio',0)>2.4):
                            return ''
                        parts.append(part.text.strip())
                    verified=' '.join(parts).strip()
                    if not verified:return ''
                    from .services.voice_commands import parse_sequence
                    def action_words(words):
                        import re
                        return re.sub(r'^(?:kaito|кайто|қайто)[,!.: ]+','',words,flags=re.I)
                    first=parse_sequence(action_words(value))
                    second=parse_sequence(action_words(verified))
                    if first!=second:return ''
                    if first is None:
                        import re
                        if re.findall(r'\w+',value.casefold())!=re.findall(r'\w+',verified.casefold()):
                            return ''
                    # Require the originally heard wake name on unprompted verification.
                    import re
                    wake=r'^\s*(?:kaito|кайто|қайто)\b'
                    if bool(re.match(wake,value,re.I))!=bool(re.match(wake,verified,re.I)):return ''
                    value=verified
                detected=getattr(info,'language',language)
                return VoiceText(value,language_of(value,detected))
            except (RuntimeError,OSError):
                from .services import speech_acceleration
                if attempt or speech_acceleration.device()!='cuda':raise
                speech_acceleration.disable()
                _prepared.clear()
                for key in list(_models):
                    if key[1]=='cuda':_drop_model(key)



def multilingual(audio,cancelled,hint=None,speech_segment=True,wake_name='',decoded=None):
    from .services.voice_text import VoiceText,language_of,has_negation
    from .services.voice import wake_phrase,confirmed_kazakh_command
    from .services.voice_commands import parse_command
    from .services import kazakh_asr
    def content(value):
        if not wake_name:return value
        result=wake_phrase(value,wake_name)
        if result is None:result=confirmed_kazakh_command(value,wake_name)
        return result if result is not None else ''
    # A wake verifier may already have decoded this exact audio in auto/ru.
    # Reuse only raw results, before personal dictionary substitutions.
    decoded={} if decoded is None else decoded
    automatic=decoded.get('auto')
    if automatic is None:automatic=transcribe(audio,'auto',cancelled,hint=hint,fast=True,personal=False)
    command=content(automatic)
    parsed=parse_command(command)
    if has_negation(command) or (parsed is not None and (parsed.kind=='website' or getattr(automatic,'language','') in ('en','ru'))):
        return VoiceText(command,language_of(command,getattr(automatic,'language','kk')))
    if command and getattr(automatic,'language','') in ('en','ru'):
        return VoiceText(command,automatic.language)
    kazakh=transcribe(audio,'kk',cancelled,speech_segment=speech_segment,personal=False) if kazakh_asr.available() else ''
    localized=content(kazakh)
    if cancelled.is_set():return VoiceText('')
    if has_negation(localized) or parse_command(localized) is not None:
        return VoiceText(localized,'kk')
    if parse_command(command) is not None:
        return VoiceText(command,language_of(automatic))
    # Only ambiguous short commands merit another forced-language pass.
    # Ordinary Kazakh conversation previously paid for two extra Whisper
    # decodes even after the Kazakh recognizer had already returned a sentence.
    # Brands must still be recovered from audio, never guessed from text.
    if _needs_command_recovery(command) or _needs_command_recovery(localized):
        import re
        languages=('en','ru') if re.search(r'[a-z]',command,re.I) else ('ru','en')
        for alternate_language in languages:
            if cancelled.is_set():return VoiceText('')
            alternate=decoded.get(alternate_language)
            if alternate is None:alternate=transcribe(audio,alternate_language,cancelled,hint=hint,fast=True,personal=False)
            recovered=content(alternate)
            if parse_command(recovered) is not None or has_negation(recovered):
                return VoiceText(recovered,language_of(recovered,alternate_language))
    if localized and (language_of(localized)=='kk' or getattr(automatic,'language','')=='kk'):
        return VoiceText(localized,'kk')
    return VoiceText(command,language_of(automatic))


def _needs_command_recovery(text):
    """Retry a short imperative/brand fragment, not a question or silence."""
    import re
    value=str(text).strip()
    if not value or len(value.split())>6:return False
    if re.search(r'(?i)\b(?:what|why|how|which|что|как|почему|зачем|какой|қалай|неге|қандай|кім|қашан|деген)\b',value):return False
    return bool(re.search(r'(?i)\b(?:you\s*tube|ютуб|ютюб|ютьюб|google|гугл|spotify|спотифай|open|play|открой|включи|аш|ашшы|қос|қой|таймер|timer)\b',value))


def recognize(language, cancelled, hint=None,wake_name='',on_detect=lambda:None):
    import numpy as np
    import sounddevice as sd
    from collections import deque
    from contextlib import nullcontext
    from .services.playback_filter import PlaybackFilter
    from .services.speech_activity import SpeechActivity,SpeechEndpoint
    activity=SpeechActivity(wake_mode=True) if wake_name else SpeechActivity()
    if getattr(activity,'available',True) is False:raise RuntimeError('voice_error')
    endpoint=SpeechEndpoint(silence_ms=260 if wake_name else 360)
    preroll=deque(maxlen=3)
    samples = []
    started = time.monotonic()
    listen_until = started + 12
    last_voice = None
    with (PlaybackFilter() if wake_name else nullcontext(None)) as playback, input_stream(samplerate=16000, channels=1, dtype='float32', blocksize=1600) as stream:
        # The idle listener renews every 12 s. A phrase that starts near that
        # boundary still gets its own budget for all subsequent commands.
        while not cancelled.is_set() and time.monotonic() < listen_until:
            block, overflowed = stream.read(1600)
            audio=block[:,0].copy()
            near=True
            if playback:near,audio=playback.process(audio)
            voiced=activity(audio)
            voiced=voiced and near
            if getattr(activity,'available',True) is False:raise RuntimeError('voice_error')
            audio=getattr(activity,'filtered',audio)
            ended=endpoint.feed(voiced,len(audio))
            if last_voice is None:
                preroll.append(audio)
                if voiced:
                    samples.extend(preroll)
                    listen_until=time.monotonic()+20
            else:samples.append(audio)
            if voiced:
                last_voice = time.monotonic()
            if not endpoint.heard_voice and endpoint.silence_ms>=200:
                # An isolated click must not turn the remaining wake wait
                # into a long ASR input if real speech arrives later.
                samples.clear();last_voice=None
                listen_until=started+12
            if ended:
                break
    if cancelled.is_set() or not samples or not endpoint.heard_voice:
        return ''
    audio=np.concatenate(samples)
    if wake_name:return decode_wake_audio(audio,language,cancelled,wake_name,hint,on_detect)
    return transcribe(audio,language,cancelled,hint=hint,speech_segment=True)


def decode_wake_audio(audio,language,cancelled,wake_name,hint=None,on_detect=lambda:None):
    """Decode captured audio once per needed language; never reopen the microphone."""
    if language in ('kk','ru','en'):
        return _decode_manual_wake(audio,language,cancelled,wake_name,on_detect)
    from .services.voice import wake_phrase
    decode='ru' if wake_name.strip().casefold() in ('kaito','кайто','қайто') else language
    text=transcribe(audio,decode,cancelled,hint=hint,fast=True,personal=False)
    decoded={decode:text}
    command=wake_phrase(text,wake_name)
    if command is None and language=='auto' and decode!='auto':
        text=transcribe(audio,'auto',cancelled,hint=hint,fast=True,personal=False)
        decoded['auto']=text
        command=wake_phrase(text,wake_name)
    if command is not None and not cancelled.is_set():
        on_detect()
        # Kaito's proper-name verifier is independent of command language.
        # In manual mode every command decode is pinned to the selected language;
        # no automatic or alternative-language command passes are started.
        if command and language in ('kk','en') and decode!=language:
            from .services.voice_text import VoiceText,has_negation
            from .services.voice import confirmed_kazakh_command
            from .services.voice_commands import parse_command
            if has_negation(command):return VoiceText(text,language)
            accurate=transcribe(audio,language,cancelled,hint=hint,fast=True,personal=False)
            if cancelled.is_set():return ''
            refined=confirmed_kazakh_command(accurate,wake_name) if language=='kk' else wake_phrase(accurate,wake_name)
            if refined is None and parse_command(accurate) is not None:refined=str(accurate)
            if refined is None:return VoiceText(wake_name,language)
            return VoiceText(wake_name+', '+refined,language)
        if command:
            from .services.voice_commands import parse_command
            from .services.voice_text import VoiceText,has_negation
            if has_negation(command):return text
            # Preserve a valid mixed-language command before any Kazakh pass.
            if parse_command(command) is not None:return text
            # A Russian decode often attaches the final consonant of a brand
            # to the Kazakh verb. Re-decode the AUDIO in Kazakh, without prompt
            # words which could be echoed; never rewrite "ваш" into "аш".
            import re
            short_brand=len(command.split())<=4 and re.search(r'(?i)\b(?:you\s*tube|ютуб|ютюб|ютьюб|google|гугл|spotify|спотифай)',command)
            question=re.search(r'(?i)\b(?:what|why|how|which|что|как|почему|зачем|какой|қалай|неге|қандай|кім|қашан|деген)\b',command)
            if language in ('kk','auto') and short_brand and not question:
                from .services.voice import confirmed_kazakh_command
                accurate=transcribe(audio,'kk',cancelled,fast=True,personal=False)
                if cancelled.is_set():return ''
                refined=confirmed_kazakh_command(accurate,wake_name)
                if refined is not None and (parse_command(refined) is not None or has_negation(refined)):
                    return VoiceText(wake_name+', '+refined,'kk')
                # Do not run four more decodes of this same short command or
                # send a corrupted imperative to an agent for guessing.
                return VoiceText(wake_name,'kk')
            if language=='auto':
                from .services.voice_text import VoiceText
                refined=multilingual(audio,cancelled,hint,True,wake_name,decoded=decoded)
                return VoiceText(wake_name+', '+refined,refined.language)
            from .services import kazakh_asr
            if language=='kk' and kazakh_asr.available():
                from .services.voice import confirmed_kazakh_command
                accurate=transcribe(audio,language,cancelled,speech_segment=True,personal=False)
                refined=confirmed_kazakh_command(accurate,wake_name)
                if refined is not None:return wake_name+', '+refined
            if parse_command(command) is not None:return text
            if language=='kk' and kazakh_asr.available():return wake_name
            accurate=transcribe(audio,language,cancelled,hint=hint,speech_segment=True,personal=False)
            refined=wake_phrase(accurate,wake_name)
            return wake_name+', '+refined if refined is not None else wake_name
    return text


def _decode_manual_wake(audio,language,cancelled,wake_name,on_detect):
    """Verify a name, then decode commands only in the chosen speech language.

    Kaito is a proper name missing from older Kazakh vocabularies. Russian may
    verify that name, but its command text is never used as a positive command
    in Kazakh mode. No automatic language detection or translation occurs.
    """
    import re
    from .services.voice import wake_phrase,confirmed_kazakh_command
    from .services.voice_text import VoiceText,has_negation
    from .services.voice_commands import parse_command
    kaito=wake_name.strip().casefold() in ('kaito','кайто','қайто')
    verifier='ru' if kaito and language=='kk' else language
    # A vocabulary prompt changed clear «ютуб аш» into English "YouTube Bash"
    # and ordinary «қайта қос» into Kaito in fixture tests. Start unprompted.
    text=transcribe(audio,verifier,cancelled,fast=True,personal=False)
    command=wake_phrase(text,wake_name)
    unprompted_negative=str(text) if has_negation(text) else ''
    if command is None and kaito and verifier=='ru' and re.match(r'^\s*(?:кайдо|кайду|кейдо|кейду)(?=$|[\s,.!?:;])',str(text),re.I):
        # Retry only an independently heard, separated near-spelling of the
        # name. Never prompt ordinary «қайта/қайда» into becoming a wake word.
        text=transcribe(audio,verifier,cancelled,hint='Kaito, Кайто, YouTube, Ютуб, Google, Spotify',fast=True,personal=False)
        command=wake_phrase(text,wake_name)
    if cancelled.is_set():return ''
    if command is None:return VoiceText(text,language)
    on_detect()
    if not command:return VoiceText(wake_name,language)
    if unprompted_negative:return VoiceText(wake_name+', '+unprompted_negative,language)
    if has_negation(command):return VoiceText(wake_name+', '+command,language)
    if verifier!=language:
        selected=transcribe(audio,language,cancelled,fast=True,personal=False)
        if cancelled.is_set():return ''
        refined=confirmed_kazakh_command(selected,wake_name)
        # The name was independently verified. Whisper can omit that name
        # from a complete question; keep the question rather than discard it.
        command=str(selected).strip() if refined is None else refined
    if not command:return VoiceText(wake_name,language)
    if has_negation(command):return VoiceText(wake_name+', '+command,language)
    brand=re.search(r'\b(?:you\s*tube|ютуб|ютюб|ютьюб|google|гугл|spotify|спотифай)',command,re.I)
    question=re.search(r'\b(?:what|why|how|which|что|как|почему|зачем|какой|қалай|неге|қандай|кім|қашан|деген)\b',command,re.I)
    if brand and len(command.split())<=4 and not question:
        if language=='kk' and re.fullmatch(r'ютуб-таш[.!]?',command,re.I):
            return VoiceText(wake_name+', Ютуб аш',language)
        ambiguous=re.search(r'(?:\b(?:tash|thash|tas|таш)\b|(?:ютуб|youtube)[-]?таш\b)',command,re.I)
        if ambiguous or parse_command(command) is None:return VoiceText(wake_name,language)
    return VoiceText(wake_name+', '+command,language)
