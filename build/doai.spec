# Build with: pyinstaller build/doai.spec
from PyInstaller.utils.hooks import collect_data_files, collect_dynamic_libs
from pathlib import Path

root = Path(SPECPATH).parent

datas = collect_data_files('doai', includes=['i18n/*.json', 'ui/icons/*.svg'])
datas += collect_data_files('faster_whisper') + collect_data_files('_sounddevice_data')
a = Analysis([str(root / 'main.py')], pathex=[str(root)], binaries=collect_dynamic_libs('ctranslate2'), datas=datas, hiddenimports=['keyring.backends.Windows'], hookspath=[], hooksconfig={}, runtime_hooks=[], excludes=['PySide6.QtWebEngineCore', 'PySide6.QtWebEngineWidgets', 'PySide6.QtQml', 'pytest', '__main__', 'torch', 'transformers'])
# Windows 10/11 supply these system libraries. Other programs on PATH may
# carry incompatible copies (notably ICU with versioned exports).
a.binaries = [item for item in a.binaries if not (
    Path(item[0]).name.lower().startswith('api-ms-win-') or
    Path(item[0]).name.lower() in {'ucrtbase.dll', 'icuuc.dll', 'icuin.dll', 'icudt.dll'}
)]
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, a.binaries, a.datas, [], name='DoAI', debug=False, bootloader_ignore_signals=False, strip=False, upx=False, console=False, icon=str(root / 'doai/ui/icons/app.ico'), version=str(root / 'build/version_info.txt'))
