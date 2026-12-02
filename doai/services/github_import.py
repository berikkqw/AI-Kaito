"""Create a private GitHub repository from a reviewed ZIP using GitHub CLI."""
import os
import re
import shutil
import stat
import subprocess
import tempfile
import zipfile
from pathlib import Path, PurePosixPath, PureWindowsPath

def cli(name):
    path = shutil.which(name)
    if not path:
        raise ValueError(f'{name} is required')
    return path

def run(args, cwd=None):
    result = subprocess.run(args, cwd=cwd, capture_output=True, encoding='utf-8',
                            errors='replace', timeout=180, creationflags=subprocess.CREATE_NO_WINDOW)
    if result.returncode:
        raise ValueError(result.stderr.strip()[-450:] or 'Command failed')
    return result.stdout.strip()

def prepare(path, folder):
    seen = set()
    total = 0
    with zipfile.ZipFile(path) as archive:
        for item in archive.infolist():
            if item.is_dir(): continue
            name = item.filename
            parts = PurePosixPath(name).parts
            if (not parts or '\\' in name or ':' in name or name.startswith('/') or '..' in parts or
                    any(p.endswith(('.', ' ')) or PureWindowsPath(p).is_reserved() for p in parts) or
                    stat.S_ISLNK(item.external_attr >> 16)):
                raise ValueError('Unsafe ZIP entry')
            if any(p.startswith('.') or p.casefold() in ('node_modules','__pycache__') for p in parts):
                continue
            if Path(name).suffix.lower() in ('.key','.pem','.pfx','.sqlite','.db','.session'):
                continue
            total += item.file_size
            key = '/'.join(parts).casefold()
            if key in seen or len(seen)>=10000 or total>250*1024**2 or item.file_size>90*1024**2:
                raise ValueError('Duplicate path or archive too large')
            seen.add(key)
            dest = folder.joinpath(*parts)
            dest.parent.mkdir(parents=True, exist_ok=True)
            with archive.open(item) as src, dest.open('xb') as dst:
                shutil.copyfileobj(src,dst)
    if not seen: raise ValueError('No project files in ZIP')
    children=list(folder.iterdir())
    return children[0] if len(children)==1 and children[0].is_dir() else folder

def account():
    return run([cli('gh'),'api','--hostname','github.com','user','--jq','.login'])

def login():
    process=subprocess.Popen([cli('gh'),'auth','login','--hostname','github.com','--web','--git-protocol','https'], creationflags=subprocess.CREATE_NEW_CONSOLE)
    if process.wait(): raise ValueError('GitHub login cancelled')
    return account()

def publish(path,name,owner):
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,79}',name): raise ValueError('Invalid repository name')
    if not owner or account()!=owner: raise ValueError('Verify GitHub account first')
    with tempfile.TemporaryDirectory(prefix='doai-github-') as tmp:
        project=prepare(path,Path(tmp))
        git=[cli('git'),'-c','core.hooksPath=NUL','-c','user.name='+owner,'-c','user.email='+owner+'@users.noreply.github.com']
        run(git+['init','-b','main'],project)
        run(git+['add','--all'],project)
        run(git+['commit','-m','Import project'],project)
        gh=cli('gh')
        url=run([gh,'repo','create',owner+'/'+name,'--private'],project)
        try:
            run(git+['-c','credential.helper=','-c','credential.helper=!gh auth git-credential','push','https://github.com/'+owner+'/'+name+'.git','main'],project)
        except ValueError as error:
            raise ValueError('Repository created: '+url+'; upload failed: '+str(error)) from error
        return url
