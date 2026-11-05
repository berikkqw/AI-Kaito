"""RAM-only render reference for microphone speech; never transcribe playback."""
import logging
from .barge_in import EchoGate, ReferenceResampler

class PlaybackFilter:
    def __init__(self):
        self.reference=None
        self.gate=EchoGate()
        self.missing_samples=0

    def __enter__(self):
        from ..platform_win import LoopbackCapture
        try:
            self.reference=LoopbackCapture().__enter__()
            self.resampler=ReferenceResampler(self.reference.format.contents.nSamplesPerSec)
        except Exception:
            if self.reference:self.reference.__exit__(None,None,None)
            self.reference=None
            logging.getLogger(__name__).warning('Playback reference unavailable; using speech/noise filter only')
        return self

    def process(self,audio):
        if self.reference is None:return True,audio
        try:
            render=self.resampler.feed(self.reference.read())
            # WASAPI can stop delivering packets entirely when playback is
            # paused. Age out the old music on the microphone clock, allowing
            # two short packets of scheduling jitter before treating it as idle.
            if len(render):
                self.missing_samples=0
            else:
                self.missing_samples+=len(audio)
                if self.missing_samples>=3200:
                    import numpy as np
                    render=np.zeros(len(audio),dtype=np.float32)
        except Exception:
            self.__exit__(None,None,None)
            logging.getLogger(__name__).warning('Playback device changed; speech/noise filter remains active')
            return True,audio
        near,clean=self.gate.process(audio,render)
        # Silent speakers need no echo calibration: preserve a short name
        # spoken immediately after the microphone opens, including quiet speech.
        from .barge_in import rms
        if rms(self.gate.reference[-1920:])<.001:return True,clean
        return near,clean

    def __exit__(self,*args):
        if self.reference:self.reference.__exit__(*args)
        self.reference=None
