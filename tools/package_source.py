"""Create a reviewable source archive; never include local account data or runtimes."""
from pathlib import Path
import hashlib
import json
import re
import subprocess
import zipfile

ROOT = Path(__file__).resolve().parents[1]
EXTRA = {'tools/package_source.py', 'tools/check_release_ui.py',
         'doai/services/character_voice.py', 'tests/test_character_voice.py',
         'docs/CHANGELOG.md', 'docs/RELEASE-0.37.md', 'docs/RELEASE-0.38.md',
         'doai/services/binance_readonly.py', 'doai/qml/NowPlaying.qml',
         'doai/qml/HomeAgents.qml', 'doai/qml/QuickPanel.qml',
         'doai/qml/FileBasket.qml', 'doai/qml/Binance.qml',
         'tests/test_binance_readonly.py', 'tests/test_dashboard038.py'}
ALLOWED = {'doai', 'tests', 'tools', 'third_party', 'voice_engine', 'relay', 'docs'}
TOP = {'main.py', 'launch_messengers.pyw', 'pyproject.toml', 'requirements.txt',
       'README.md', 'README_ISLAND.md', 'MESSENGERS.md', 'THIRD_PARTY_NOTICES.md',
       '.gitignore', '.gitattributes'}
BUILD = {'build/island.ps1', 'build/island.spec', 'build/relay.ps1',
         'build/DoAI.iss', 'build/version_info.txt'}


def main():
    tracked = subprocess.check_output(['git', 'ls-files', '-z', '--cached', '--others', '--exclude-standard'], cwd=ROOT).decode('utf-8').split('\0')
    paths = []
    for name in sorted(set(tracked) | EXTRA):
        p = ROOT / name
        if not name or not p.is_file():
            continue
        rel = Path(name)
        if name not in TOP | BUILD and rel.parts[0] not in ALLOWED:
            continue
        if p.is_symlink() or not p.resolve().is_relative_to(ROOT):
            raise ValueError('Unsafe source path: ' + name)
        if p.stat().st_size > 50 * 1024 * 1024:
            raise ValueError('Unexpected large source file: ' + name)
        if p.suffix.lower() in {'.pem', '.key', '.session', '.sqlite', '.db', '.exe', '.dll'} or p.name.startswith('.env'):
            raise ValueError('Private/runtime file in source: ' + name)
        if p.suffix.lower() in {'.py', '.json', '.md', '.toml', '.qml', '.ps1'}:
            text = p.read_text(encoding='utf-8-sig')
            if re.search(r'-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----|\bgh[pousr]_[A-Za-z0-9]{30,}|\bsk-(?:ant-)?[A-Za-z0-9_-]{35,}', text):
                raise ValueError('Potential credential; review file: ' + name)
        paths.append((name, p))
    output = ROOT/'publish'
    output.mkdir(exist_ok=True)
    archive = output/'DoAI-source-0.48.1.zip'
    with zipfile.ZipFile(archive, 'w', zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for name, p in paths:
            z.write(p, 'DoAI/'+name)
    manifest = dict(files=len(paths), archive=archive.name,
                    sha256=hashlib.sha256(archive.read_bytes()).hexdigest(),
                    paths=[name for name, _ in paths])
    (output/'source-manifest.json').write_text(json.dumps(manifest, indent=2), encoding='utf-8')
    print(f'Prepared {len(paths)} reviewed source paths: {archive}')


if __name__ == '__main__':
    main()
