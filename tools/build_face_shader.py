"""Bake the facial rig for Qt's OpenGL, Direct3D and Metal backends."""
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
if (ROOT / '.deps/PySide6').is_dir():
    sys.path.insert(0, str(ROOT / '.deps'))
import PySide6

compiler = Path(PySide6.__file__).parent / ('qsb.exe' if sys.platform == 'win32' else 'qsb')
source = ROOT / 'doai/qml/face.frag'
subprocess.run([
    str(compiler), '--glsl', '100 es,120,150', '--hlsl', '50', '--msl', '12',
    '-o', str(source.with_suffix('.frag.qsb')), str(source),
], check=True)
