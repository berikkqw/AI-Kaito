"""Offline MMS synthesis plus OpenVoice V2 tone conversion in a separate process.

Only local model paths are used. See vendor/openvoice/LICENSE and model cards.
"""
import contextlib
import json
import math
import os
from pathlib import Path
import re
import sys
import time

if sys.platform=='win32':
    # A PyInstaller parent passes its DLL search directory to subprocesses.
    # This helper must resolve PyTorch/NumPy DLLs from its own runtime.
    import ctypes
    ctypes.windll.kernel32.SetDllDirectoryW(None)

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'vendor'))
os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',TOKENIZERS_PARALLELISM='false',OMP_NUM_THREADS='2',MKL_NUM_THREADS='2')

def sentences(text):
    text=re.sub(r'https?://\S+','',str(text))
    text=re.sub(r'[`*_#]','',text).strip()[:6000]
    parts=[]
    for sentence in re.split(r'(?<=[.!?。！？])\s+|\n+',text):
        while len(sentence)>220:
            split=sentence.rfind(' ',0,220)
            if split<40:split=220
            parts.append(sentence[:split]);sentence=sentence[split:].strip()
        if sentence.strip():parts.append(sentence.strip())
    grouped=[]
    for part in parts:
        if grouped and len(grouped[-1])+len(part)+1<=220:grouped[-1]+=' '+part
        else:grouped.append(part)
    return grouped

class Engine:
    def __init__(self,models):
        import torch
        torch.set_num_threads(2);torch.set_num_interop_threads(1)
        self.torch=torch;self.models=Path(models);self.language='';self.tts=None;self.tokenizer=None
        self.converter=None;self.reference_key=None;self.reference_embedding=None

    def tts_model(self,language):
        if language not in ('kk','ru','en'):raise ValueError('voice_clone_language')
        if language!=self.language:
            from transformers import AutoTokenizer,VitsModel
            path=self.models/language
            self.tokenizer=AutoTokenizer.from_pretrained(path,local_files_only=True)
            self.tts=VitsModel.from_pretrained(path,local_files_only=True,use_safetensors=True).eval()
            self.language=language

    def base(self,text,language):
        self.tts_model(language)
        inputs=self.tokenizer(text,return_tensors='pt')
        if inputs['input_ids'].shape[-1]<2:raise ValueError('voice_clone_text')
        with self.torch.inference_mode():
            audio=self.tts(**inputs).waveform[0].cpu().numpy()
        return audio,self.tts.config.sampling_rate

    def load_converter(self):
        if self.converter is not None:return
        from openvoice.models import SynthesizerTrn
        path=self.models/'openvoice/converter'
        config=json.loads((path/'config.json').read_text())
        self.settings=config['data']
        self.converter=SynthesizerTrn(0,config['data']['filter_length']//2+1,n_speakers=config['data']['n_speakers'],**config['model']).eval()
        checkpoint=self.torch.load(path/'checkpoint.pth',map_location='cpu',weights_only=True)
        self.converter.load_state_dict(checkpoint['model'],strict=True)

    def resample(self,audio,rate):
        import numpy as np
        from scipy.signal import resample_poly
        target=self.settings['sampling_rate'];factor=math.gcd(rate,target)
        if rate!=target:audio=resample_poly(audio,target//factor,rate//factor)
        return np.asarray(audio,dtype=np.float32)

    def spectrum(self,audio):
        # OpenVoice's centered reflection padding and magnitude convention.
        torch=self.torch;cfg=self.settings
        y=torch.as_tensor(audio,dtype=torch.float32).unsqueeze(0)
        pad=(cfg['filter_length']-cfg['hop_length'])//2
        y=torch.nn.functional.pad(y.unsqueeze(1),(pad,pad),mode='reflect').squeeze(1)
        spec=torch.stft(y,cfg['filter_length'],hop_length=cfg['hop_length'],win_length=cfg['win_length'],window=torch.hann_window(cfg['win_length']),center=False,return_complex=True)
        return torch.sqrt(spec.abs().pow(2)+1e-6)

    def embedding(self,audio):
        with self.torch.inference_mode():return self.converter.ref_enc(self.spectrum(audio).transpose(1,2)).unsqueeze(-1).detach()

    def convert(self,audio,rate,reference):
        import numpy as np
        import soundfile as sf
        self.load_converter();reference=Path(reference)
        key=(str(reference),reference.stat().st_mtime_ns)
        if key!=self.reference_key:
            with sf.SoundFile(reference) as sample:
                if not 3<=len(sample)/sample.samplerate<=31:raise ValueError('voice_clone_sample_length')
                ref=sample.read(dtype='float32',always_2d=True).mean(axis=1);ref_rate=sample.samplerate
            self.reference_embedding=self.embedding(self.resample(ref,ref_rate));self.reference_key=key
        source=self.resample(audio,rate);spec=self.spectrum(source)
        with self.torch.inference_mode():
            src_embedding=self.embedding(source)
            result=self.converter.voice_conversion(spec,self.torch.tensor([spec.shape[2]]),sid_src=src_embedding,sid_tgt=self.reference_embedding,tau=.3)[0][0,0].cpu().numpy()
        if not np.isfinite(result).all():raise ValueError('voice_clone_error')
        return np.clip(result,-.98,.98),self.settings['sampling_rate']

    def generate(self,request,emit):
        import soundfile as sf
        output=Path(request['output']);output.mkdir(parents=True,exist_ok=True)
        started=time.monotonic();parts=sentences(request['text'])
        if not parts:raise ValueError('voice_clone_text')
        reference=request.get('reference')
        for index,text in enumerate(parts):
            audio,rate=self.base(text,request['language'])
            if reference:audio,rate=self.convert(audio,rate,reference)
            file=output/f'{index:03}.wav';sf.write(file,audio,rate,subtype='PCM_16')
            emit(dict(type='chunk',path=str(file),index=index,seconds=len(audio)/rate))
        emit(dict(type='done',seconds=round(time.monotonic()-started,2),chunks=len(parts)))

def main():
    models=Path(sys.argv[1]) if len(sys.argv)>1 else ROOT.parent/'models'
    engine=None
    for line in sys.stdin:
        request={}
        try:
            if len(line)>65536:raise ValueError('voice_clone_text')
            request=json.loads(line)
            def emit(event):
                event['id']=request.get('id');print(json.dumps(event),flush=True)
            # Library diagnostics stay off the JSON protocol and contain no input text.
            with contextlib.redirect_stdout(sys.stderr):
                if engine is None:engine=Engine(models)
            def safe_emit(event):
                with contextlib.redirect_stdout(sys.__stdout__):emit(event)
            with contextlib.redirect_stdout(sys.stderr):engine.generate(request,safe_emit)
        except Exception as error:
            message=str(error)
            key=message if message.startswith('voice_clone_') else 'voice_clone_error'
            print(json.dumps(dict(type='error',id=request.get('id'),key=key,errorType=type(error).__name__)),flush=True)
            import traceback;traceback.print_exc(file=sys.stderr)

if __name__=='__main__':main()
