"""Build an isolated, portable CPU speech runtime from pinned public sources."""
import concurrent.futures
import hashlib
import importlib.metadata
import json
from pathlib import Path
import shutil
import subprocess
import sys
import urllib.request

ROOT=Path(__file__).resolve().parents[1]
RUNTIME=ROOT/'voice-runtime'
OPENVOICE='74a1d147b17a8c3092dd5430504bd83ef6c7eb23'
MODELS={
    'openvoice':('myshell-ai/OpenVoiceV2','f36e7edfe1684461a8343844af60babc2efbb727',['converter/checkpoint.pth','converter/config.json','README.md']),
    'kk':('facebook/mms-tts-kaz','5c8a1d86e6a952f78f9c5b0f5d3090c19d00ad63',[]),
    'ru':('facebook/mms-tts-rus','a6f0f76c028c49175f42074ee79bd3e17ee1dd47',[]),
    'en':('facebook/mms-tts-eng','c71de0fe7204c83f1c10820a7d696d0b450048ba',[]),
}
TTS_FILES=['README.md','config.json','model.safetensors','special_tokens_map.json','tokenizer_config.json','vocab.json']

def download(url,target):
    target.parent.mkdir(parents=True,exist_ok=True)
    if not target.exists():
        temp=target.with_suffix(target.suffix+'.part')
        request=urllib.request.Request(url,headers={'User-Agent':'DoAI-voice-build/0.13'})
        with urllib.request.urlopen(request,timeout=120) as source,temp.open('wb') as out:
            shutil.copyfileobj(source,out,1024*1024)
        temp.replace(target)
    digest=hashlib.sha256(target.read_bytes()).hexdigest()
    return dict(file=str(target.relative_to(ROOT)),url=url,sha256=digest,bytes=target.stat().st_size)

def main():
    RUNTIME.mkdir(exist_ok=True)
    source=Path(sys.base_prefix)
    for item in source.iterdir():
        if item.is_file() and item.suffix.lower() in ('.exe','.dll','.txt'):
            shutil.copy2(item,RUNTIME/item.name)
    shutil.copytree(source/'DLLs',RUNTIME/'DLLs',dirs_exist_ok=True)
    shutil.copytree(source/'Lib',RUNTIME/'Lib',dirs_exist_ok=True,ignore=shutil.ignore_patterns('site-packages','__pycache__','test','tests','ensurepip','idlelib','tkinter'))
    (RUNTIME/'python312._pth').write_text('.\nLib\nDLLs\npackages\nengine\nimport site\n',encoding='utf-8')
    downloads=[]
    vendor=ROOT/'voice_engine/vendor/openvoice'
    vendor.mkdir(parents=True,exist_ok=True)
    (vendor/'__init__.py').write_text('',encoding='utf-8')
    for name in ('models.py','modules.py','commons.py','attentions.py','transforms.py'):
        downloads.append((f'https://raw.githubusercontent.com/myshell-ai/OpenVoice/{OPENVOICE}/openvoice/{name}',vendor/name))
    downloads.append((f'https://raw.githubusercontent.com/myshell-ai/OpenVoice/{OPENVOICE}/LICENSE',vendor/'LICENSE'))
    for lang,(repo,revision,files) in MODELS.items():
        for name in files or TTS_FILES:
            downloads.append((f'https://huggingface.co/{repo}/resolve/{revision}/{name}',RUNTIME/'models'/lang/name))
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        results=list(pool.map(lambda args:download(*args),downloads))
    (ROOT/'voice_engine/sources.json').write_text(json.dumps(results,indent=2),encoding='utf-8')
    print('Pinned source and model downloads complete',flush=True)
    pip=[sys.executable,'-m','pip','install','--only-binary=:all:','--disable-pip-version-check','--target',str(RUNTIME/'packages')]
    lock=ROOT/'voice_engine/requirements.lock.txt'
    if lock.exists():pip+=['--constraint',str(lock)]
    subprocess.run(pip+['torch==2.8.0','--index-url','https://download.pytorch.org/whl/cpu'],check=True)
    subprocess.run(pip+['transformers==4.57.3','soundfile==0.13.1','scipy==1.16.3','uroman>=1.3,<2'],check=True)
    inventory=[dict(name=d.metadata.get('Name'),version=d.version,license=d.metadata.get('License-Expression') or d.metadata.get('License') or 'See package license') for d in importlib.metadata.distributions(path=[str(RUNTIME/'packages')])]
    (RUNTIME/'dependency-inventory.json').write_text(json.dumps(inventory,indent=2),encoding='utf-8')
    shutil.copytree(ROOT/'voice_engine',RUNTIME/'engine',dirs_exist_ok=True)
    print('Voice runtime ready',flush=True)

if __name__=='__main__':main()
