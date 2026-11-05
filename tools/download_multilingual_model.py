"""Fetch the pinned multilingual model without credentials or user audio."""
import hashlib
import json
from pathlib import Path
import urllib.request

ROOT=Path(__file__).resolve().parents[1]
manifest=json.loads((ROOT/'third_party/whisper-small/source.json').read_text(encoding='utf-8'))
target=ROOT/'models/whisper-small';target.mkdir(parents=True,exist_ok=True)
for name,expected in manifest['files'].items():
    destination=target/name
    if destination.is_file():
        with destination.open('rb') as stream:
            if hashlib.file_digest(stream,'sha256').hexdigest()==expected:continue
    url=f"https://huggingface.co/{manifest['repo']}/resolve/{manifest['revision']}/{name}?download=true"
    partial=destination.with_suffix(destination.suffix+'.part');digest=hashlib.sha256()
    with urllib.request.urlopen(url,timeout=30) as response,partial.open('wb') as stream:
        while block:=response.read(1024*1024):stream.write(block);digest.update(block)
    if digest.hexdigest()!=expected:raise ValueError('Model hash mismatch: '+name)
    partial.replace(destination)
    print('Verified',name,flush=True)
