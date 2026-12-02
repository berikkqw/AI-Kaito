"""Named desktop destinations for voice file commands."""
import re
from pathlib import Path
from .. import platform_win
from .project_hub import organize_plan, execute_plan
from .action_history import record_action

def parse_folder(text):
    patterns = (
        ('create_named_folder', r'(?:создай папку(?: с именем)?|create folder|папка құр) (.+)'),
        ('create_named_folder', r'(.+?) (?:деген |атты )?папка(?:ны)? (?:құр|жаса|аш)'),
        ('collect_named_folder', r'(?:собери файлы(?: с рабочего стола)? в папку|collect desktop files in) (.+)'),
        ('collect_named_folder', r'(.+?) папка(?:сына|ға) файлдарды жина'),
    )
    for kind, pattern in patterns:
        match = re.fullmatch(pattern,text,re.I)
        if match:
            name = match[1].strip(' «»"')
            if re.fullmatch(r'[\w -]{1,80}',name) and not Path(name).is_reserved():
                return kind,name
    return None

def execute_folder(command, bridge, cancelled, language):
    root = Path(platform_win.default_folders()[2])
    destination = platform_win.editable_path(str(root / command.value))
    def approve(name,args):
        return not cancelled.is_set() and bridge.ask(name+'\n'+'\n'.join(args.values()),args,False,cancelled)[0]
    if command.kind=='create_named_folder':
        args={'path':str(destination)}
        if not approve('create_folder',args) or cancelled.is_set():
            raise InterruptedError()
        record_action('create_folder',args,lambda:platform_win.create_folder(**args))
        return str(destination)
    rows=organize_plan(root)
    for row in rows:
        row['destination']=str(destination / Path(row['source']).name)
    rows=[row for row in rows if not Path(row['destination']).exists()]
    completed=execute_plan(rows,approve,cancelled)
    if len(completed)!=len(rows):
        raise InterruptedError()
    return {'kk':'Жылжытылған файлдар','ru':'Перемещено файлов','en':'Files moved'}[language]+f': {len(completed)}'
