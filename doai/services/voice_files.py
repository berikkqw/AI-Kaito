"""Resolve explicit local file requests without guessing or recursive scans."""
import re
from pathlib import Path
from .. import platform_win

ALIASES = {'загрузки':0,'жүктеулер':0,'downloads':0,'документы':1,'құжаттар':1,'documents':1,'рабочий стол':2,'жұмыс үстелі':2,'desktop':2}
SUFFIXES = {'.pdf','.docx','.xlsx','.pptx','.txt','.md','.png','.jpg','.jpeg'}

def parse(text):
    match = re.fullmatch(r'(?:открой|open) (.+)|(.+?) (?:аш|ашып бер)', text.strip(), re.I)
    if not match:
        return None
    value = (match[1] or match[2]).strip(' «»"')
    key = value.casefold()
    if key in ALIASES:
        return 'local_folder', str(platform_win.default_folders()[ALIASES[key]])
    explicit = re.sub(r'^(?:файл|папку|folder|file)\s+', '', value, flags=re.I)
    explicit = re.sub(r'\s+(?:файлын|папкасын)$', '', explicit, flags=re.I).strip(' «»"')
    target = Path(explicit)
    if target.is_absolute():
        if explicit.startswith(('\\\\','//')) or '..' in target.parts:
            return None
        if target.is_dir():
            return 'local_folder', str(target.resolve())
        if target.is_file() and target.suffix.lower() in SUFFIXES:
            return 'document', str(target.resolve())
        return None
    if target.name != explicit or target.suffix.lower() not in SUFFIXES:
        return None
    matches = [root / explicit for root in platform_win.default_folders() if (root / explicit).is_file()]
    if len(matches) == 1:
        return 'document', str(matches[0].resolve())
    return None

def open_folder(value):
    import os
    import subprocess
    import sys
    target = Path(value)
    if not target.is_absolute() or not target.is_dir():
        raise ValueError('invalid_folder')
    if sys.platform == 'win32':
        os.startfile(str(target.resolve()))
    else:
        subprocess.Popen(['xdg-open',str(target.resolve())])
