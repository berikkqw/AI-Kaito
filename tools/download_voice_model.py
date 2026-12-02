"""Download the public multilingual base model; no microphone or user data used."""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / '.deps'))
os.environ['HF_HOME'] = str(ROOT / '.builddeps' / 'huggingface-cache')
os.environ['HF_HUB_DISABLE_IMPLICIT_TOKEN'] = '1'
from huggingface_hub import snapshot_download

destination = ROOT / 'models' / 'whisper-base'
snapshot_download('Systran/faster-whisper-base', token=False, local_dir=destination,
    allow_patterns=['config.json', 'model.bin', 'tokenizer.json', 'vocabulary.*', 'preprocessor_config.json', 'README.md'])
print(destination)
