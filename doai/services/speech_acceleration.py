"""Optional NVIDIA acceleration using an existing local CUDA installation.

No driver installation, downloads, PATH changes or microphone access occur here.
The caller falls back to CPU if loading or inference fails.
"""
import os
import sys
from pathlib import Path

_device=None
_handles=[]


def disable():
    global _device
    _device='cpu'


def device():
    global _device
    if _device is not None:return _device
    _device='cpu'
    if os.environ.get('DOAI_ASR_CPU')=='1':return _device
    try:
        import ctranslate2
        if ctranslate2.get_cuda_device_count()<1:return _device
        if sys.platform=='win32':
            import ctypes
            root=Path(sys.executable).parent if getattr(sys,'frozen',False) else Path(__file__).resolve().parents[2]
            folders=[root/'gpu']
            if os.environ.get('LOCALAPPDATA'):
                folders.append(Path(os.environ['LOCALAPPDATA'])/'Programs/Ollama/lib/ollama/cuda_v12')
            if os.environ.get('CUDA_PATH'):folders.append(Path(os.environ['CUDA_PATH'])/'bin')
            for folder in folders:
                names=('cudart64_12.dll','cublasLt64_12.dll','cublas64_12.dll')
                if not all((folder/name).is_file() for name in names):continue
                _handles.append(os.add_dll_directory(str(folder)))
                for name in names:_handles.append(ctypes.WinDLL(str(folder/name)))
                break
        if 'int8_float16' in ctranslate2.get_supported_compute_types('cuda'):_device='cuda'
    except (ImportError,RuntimeError,OSError,ValueError):pass
    return _device
