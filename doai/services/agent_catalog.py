"""Known local agents. Discovery reads installation paths, never credentials."""
import json
import os
import shutil
import subprocess
from pathlib import Path

CATALOG = (
    ('codex','Codex','codex','@openai/codex'),
    ('gemini','Gemini CLI','gemini','@google/gemini-cli'),
    ('copilot','Copilot CLI','copilot','@github/copilot'),
    ('opencode','OpenCode','opencode','opencode-ai'),
    ('cursor','Cursor','cursor',''),
    ('hermes','Hermes','hermes',''),
    ('amp','Amp','amp','@sourcegraph/amp'),
    ('lmstudio','LM Studio','LM Studio',''),
)

def command_for(identifier):
    row=next((r for r in CATALOG if r[0]==identifier),None)
    if row is None:raise ValueError('agent_not_installed')
    _,_,command,package=row
    home=Path.home();appdata=Path(os.environ.get('APPDATA',home/'AppData/Roaming'))
    local=Path(os.environ.get('LOCALAPPDATA',home/'AppData/Local'))
    candidates=[Path(p) for p in (shutil.which(command+'.exe'),shutil.which(command)) if p]
    candidates += [home/'.local/bin'/f'{command}.exe',home/'.cargo/bin'/f'{command}.exe']
    if identifier=='codex':
        bases=[appdata/'npm/node_modules/@openai/codex/node_modules/@openai',appdata/'npm/node_modules/@openai']
        for base in bases:
            candidates += list(base.glob('codex-win32-*/vendor/*/bin/codex.exe')) if base.exists() else []
        candidates += [home/'.codex/bin/codex.exe']
    if identifier=='cursor':candidates += [local/'Programs/cursor/Cursor.exe']
    if identifier=='lmstudio':candidates += [local/'Programs/LM Studio/LM Studio.exe']
    for path in candidates:
        if path.suffix.lower() in ('.exe','.com') and path.is_file():return [str(path.resolve())]
    # Resolve only the declared bin of a known package; never execute a .cmd shell shim.
    if package and identifier!='codex':
        base=appdata/'npm/node_modules'/package
        try:
            if (base/'package.json').stat().st_size>128*1024:raise ValueError()
            metadata=json.loads((base/'package.json').read_text(encoding='utf-8'))
            if not isinstance(metadata,dict):raise ValueError()
            binary=metadata.get('bin',{})
            script=(base/(binary.get(command,'') if isinstance(binary,dict) else binary)).resolve()
            node=shutil.which('node.exe') or shutil.which('node')
            if node and script.is_relative_to(base.resolve()) and script.is_file() and script.suffix in ('.js','.mjs','.cjs'):
                return [str(Path(node).resolve()),str(script)]
        except (OSError,ValueError,TypeError):pass
    raise ValueError('agent_not_installed')

def discover():
    rows=[]
    for identifier,name,_,_ in CATALOG:
        try:argv=command_for(identifier)
        except ValueError:argv=[]
        rows.append(dict(id=identifier,name=name,installed=bool(argv)))
    return rows

def launch(identifier):
    return subprocess.Popen(command_for(identifier),creationflags=getattr(subprocess,'CREATE_NEW_CONSOLE',0)).pid
