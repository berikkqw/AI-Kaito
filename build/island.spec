from pathlib import Path
import shutil
import os,subprocess
from PyInstaller.utils.hooks import collect_data_files, collect_dynamic_libs, collect_submodules

root=Path(SPECPATH).parent
datas=collect_data_files('doai',includes=['i18n/*.json','ui/icons/*.svg','ui/icons/*.ico','qml/*.qml','qml/*.qsb','qml/*.frag','ui/characters/*.png','ui/characters/chibi/*.png'])
datas+=collect_data_files('instagrapi')+collect_data_files('curl_cffi')
datas+=collect_data_files('edge_tts')+collect_data_files('certifi')+collect_data_files('docx')+collect_data_files('pptx')
# Preserve the bundled Python runtime's SSL policy resource when present.
import sysconfig
runtime_ca=Path(sysconfig.get_path('stdlib'))/'codex-rejected-cas.pem'
if runtime_ca.is_file():datas.append((str(runtime_ca),'.'))
datas+=collect_data_files('faster_whisper')+collect_data_files('_sounddevice_data')
datas+=collect_data_files('winrt',includes=['**/*.pywinrt'])
hidden=['PySide6.QtWebEngineCore','PySide6.QtWebEngineWidgets','PySide6.QtPrintSupport','docx','pptx','openpyxl','keyring.backends.Windows','PySide6.QtQuickControls2','PySide6.QtTextToSpeech']
hidden+=collect_submodules('edge_tts')+collect_submodules('aiohttp')
hidden+=collect_submodules('telethon')+collect_submodules('instagrapi')+collect_submodules('Cryptodome')
hidden+=collect_submodules('pycaw')+collect_submodules('winrt')+collect_submodules('comtypes',filter=lambda name:'.test' not in name)
a=Analysis([str(root/'main.py')],pathex=[str(root)],binaries=collect_dynamic_libs('ctranslate2')+collect_dynamic_libs('vosk')+collect_dynamic_libs('curl_cffi'),datas=datas,hiddenimports=hidden,
    excludes=['PySide6.QtWebEngineQuick','pytest','torch','transformers','IPython','jupyter','matplotlib','pandas','scipy'],noarchive=False)
a.binaries=[item for item in a.binaries if not (Path(item[0]).name.lower().startswith('api-ms-win-') or Path(item[0]).name.lower() in {'ucrtbase.dll','icuuc.dll','icuin.dll','icudt.dll'})]
pyz=PYZ(a.pure)
exe=EXE(pyz,a.scripts,[],exclude_binaries=True,name='DoAI',console=False,upx=False,version=str(root/'build/version_info.txt'),icon=str(root/'doai/ui/icons/app.ico'))
app=COLLECT(exe,a.binaries,a.datas,name='DoAI',upx=False)
shutil.copytree(root/'messenger-runtime',Path(app.name)/'messenger-runtime',dirs_exist_ok=True)
# Apple-device code runs in a separate helper process with its own pinned SDK.
# Keep these versions separate from the UI/AI dependency environment.
iphone_runtime=root/'.iphone-deps'
if not (iphone_runtime/'pymobiledevice3'/'lockdown.py').is_file():
    raise RuntimeError('Install the pinned native iPhone SDK from third_party/iphone-runtime/requirements.txt into .iphone-deps before building')
shutil.copytree(iphone_runtime,Path(app.name)/'iphone-runtime',dirs_exist_ok=True,
                ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
# Dynamic SDK imports require the standard-library plist parser in the sidecar.
shutil.copy2(Path(sysconfig.get_path('stdlib'))/'plistlib.py',Path(app.name)/'iphone-runtime'/'plistlib.py')
# Separate console helper: stdout is the Claude hook protocol; it imports no Qt.
r=Analysis([str(root/'relay/relay.py')],pathex=[str(root)],hiddenimports=['doai.platform_win'],excludes=['PySide6','anthropic','numpy','keyring','faster_whisper'],noarchive=False)
rpyz=PYZ(r.pure)
relayexe=EXE(rpyz,r.scripts,[],exclude_binaries=True,name='DoAIRelay',console=True,upx=False)
relay=COLLECT(relayexe,r.binaries,r.datas,name='relay',upx=False)
shutil.copytree(relay.name,Path(app.name)/'relay',dirs_exist_ok=True)
compiler=Path(os.environ.get('WINDIR','C:/Windows'))/'Microsoft.NET/Framework64/v4.0.30319/csc.exe'
if compiler.exists():
    subprocess.run([str(compiler),'/nologo','/optimize+','/target:exe','/out:'+str(Path(app.name)/'relay/DoAIRelay.exe'),str(root/'relay/Relay.cs')],check=True,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
