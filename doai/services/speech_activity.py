"""Speech endpoint detection that does not treat fan noise as a long sentence."""
class SpeechActivity:
    def __init__(self):
        import numpy as np
        self.audio=np.zeros(0,dtype=np.float32)
        self.active=False
        try:
            from faster_whisper.vad import get_vad_model
            self.model=get_vad_model()
        except (ImportError,RuntimeError,OSError):
            self.model=None

    def __call__(self,audio):
        import numpy as np
        audio=np.asarray(audio,dtype=np.float32).reshape(-1)
        audio=audio-float(audio.mean()) if len(audio) else audio
        self.audio=np.concatenate((self.audio,audio))[-8192:]
        if self.model is None:
            return bool(len(audio) and float(np.sqrt(np.mean(audio*audio)))>.005)
        count=len(self.audio)//512*512
        if not count:return False
        probabilities=self.model(self.audio[-count:])
        score=float(np.max(probabilities[-4:]))
        self.active=score>(.25 if self.active else .45)
        return self.active
