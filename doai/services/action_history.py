"""Local action journal with guarded, explicitly approved inverses.

The journal never provides standing authorization. Call preview_undo, show the
exact operation to the user, then call undo only after that fresh approval.
File inverses reject changed files, replacement directories, occupied targets,
links and reparse points. Unsupported actions are history entries, not fake undo.
"""
from contextlib import contextmanager
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import stat
import threading
from urllib.parse import urlparse
from uuid import uuid4

from ..config import data_dir
from .. import platform_win

_LOCAL = threading.local()
_UNDO_LOCK = threading.RLock()
MAX_HASH_BYTES = 256 * 1024 * 1024
READ_ONLY = {'list_notes', 'list_tasks', 'list_memory', 'list_reminders', 'search_files',
             'read_text_file', 'list_windows', 'read_clipboard'}
FILE_ACTIONS = {'move_file', 'copy_file', 'create_folder'}
LABELS = {
    'move_file': ('Файлды жылжыту', 'Перемещение файла', 'Move file'),
    'copy_file': ('Файлды көшіру', 'Копирование файла', 'Copy file'),
    'create_folder': ('Папка құру', 'Создание папки', 'Create folder'),
    'recycle_file': ('Файлды себетке жіберу', 'Удаление в корзину', 'Recycle file'),
    'set_volume': ('Дыбыс деңгейі', 'Громкость', 'Volume'),
    'mute': ('Дыбысты қосу/өшіру', 'Включение/выключение звука', 'Mute / unmute'),
    'open_website': ('Сайт ашу', 'Открытие сайта', 'Open website'),
    'open_application': ('Қолданба ашу', 'Открытие приложения', 'Open application'),
    'open_file': ('Файл ашу', 'Открытие файла', 'Open file'),
    'set_timer': ('Таймер', 'Таймер', 'Timer'),
    'timer_stop': ('Таймерді тоқтату', 'Остановка таймера', 'Stop timer'),
    'play_music': ('Музыка', 'Музыка', 'Music'),
    'media_control': ('Музыканы басқару', 'Управление музыкой', 'Media control'),
    'create_note': ('Жазба қосу', 'Добавление заметки', 'Add note'),
    'delete_note': ('Жазбаны өшіру', 'Удаление заметки', 'Delete note'),
    'create_task': ('Тапсырма қосу', 'Добавление задачи', 'Add task'),
    'update_task': ('Тапсырманы өзгерту', 'Изменение задачи', 'Edit task'),
    'delete_task': ('Тапсырманы өшіру', 'Удаление задачи', 'Delete task'),
    'remember_fact': ('Жадқа сақтау', 'Сохранение в память', 'Save memory'),
    'forget_fact': ('Жадтан өшіру', 'Удаление из памяти', 'Forget memory'),
    'create_reminder': ('Еске салғыш қосу', 'Добавление напоминания', 'Add reminder'),
    'delete_reminder': ('Еске салғышты өшіру', 'Удаление напоминания', 'Delete reminder'),
    'type_text': ('Мәтін енгізу', 'Ввод текста', 'Type text'),
    'press_shortcut': ('Перне басу', 'Нажатие клавиш', 'Press keys'),
    'mouse_action': ('Тінтуір әрекеті', 'Действие мыши', 'Mouse action'),
    'control_window': ('Терезені басқару', 'Управление окном', 'Window action'),
    'web_search': ('Веб-іздеу', 'Веб-поиск', 'Web search'),
}


def wording(language, kk, ru, en):
    return (kk, ru, en)[{'kk': 0, 'ru': 1, 'en': 2}.get(language, 2)]


def history_intent(text):
    value = ' '.join(str(text).casefold().strip(' .!?').split())
    if value in ('кері қайтар', 'соңғы әрекетті кері қайтар', 'отмени последнее действие', 'undo last action'):
        return 'undo'
    if value in ('әрекеттер тарихы', 'әрекеттер тарихын көрсет', 'история действий', 'покажи историю действий', 'show action history'):
        return 'show'
    return None


def safe_path(value):
    path = Path(str(value))
    if not path.is_absolute():raise ValueError('history_changed')
    # Resolve only after checking every lexical component: resolving a link
    # first would hide that the approved path had been substituted.
    for part in (path, *path.parents):
        try:attributes = part.lstat()
        except FileNotFoundError:continue
        if stat.S_ISLNK(attributes.st_mode) or getattr(attributes, 'st_file_attributes', 0) & 0x400:
            raise ValueError('history_changed')
    return platform_win.editable_path(str(path))


def identity(path):
    info = path.stat()
    return [info.st_dev, info.st_ino]


def fingerprint(path, directory=False):
    path = safe_path(path)
    before = path.stat()
    if directory:
        if not path.is_dir():raise ValueError('history_changed')
        return {'identity': identity(path), 'directory': True}
    if not stat.S_ISREG(before.st_mode) or before.st_size > MAX_HASH_BYTES:
        raise ValueError('history_unsupported')
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda:stream.read(1024 * 1024), b''):digest.update(chunk)
    after = path.stat()
    if (before.st_dev, before.st_ino, before.st_size, before.st_mtime_ns) != (after.st_dev, after.st_ino, after.st_size, after.st_mtime_ns):
        raise ValueError('history_changed')
    return dict(identity=[after.st_dev, after.st_ino], size=after.st_size,
                modified=after.st_mtime_ns, attributes=getattr(after,'st_file_attributes',0),
                sha256=digest.hexdigest())


def before_action(name, args):
    if name in ('move_file', 'copy_file'):
        source, destination = safe_path(args['source']), safe_path(args['destination'])
        if destination.exists():raise ValueError('history_changed')
        return dict(source=str(source), destination=str(destination), source_image=fingerprint(source),
                    source_parent=identity(source.parent), destination_parent=identity(destination.parent))
    if name == 'create_folder':
        target = safe_path(args['path'])
        if target.exists():raise ValueError('history_changed')
        return dict(destination=str(target), destination_parent=identity(target.parent))
    if name in ('set_volume', 'mute'):
        volume = platform_win.volume_control()
        return dict(previous=dict(value=int(volume['value']), muted=bool(volume['muted'])))
    return {}


def after_action(name, before):
    if name in FILE_ACTIONS:
        target = safe_path(before['destination'])
        if identity(target.parent) != before['destination_parent']:raise ValueError('history_changed')
        image = fingerprint(target, name == 'create_folder')
        if name in ('copy_file', 'move_file'):
            source = before['source_image']
            if image['sha256'] != source['sha256'] or image['size'] != source['size']:raise ValueError('history_changed')
            if name == 'move_file' and (Path(before['source']).exists() or image['identity'] != source['identity']):
                raise ValueError('history_changed')
        return dict(before, image=image)
    if name in ('set_volume', 'mute'):
        volume=platform_win.volume_control()
        return dict(before, current=dict(value=int(volume['value']), muted=bool(volume['muted'])))
    return {}


def safe_detail(name, args):
    if name in ('move_file', 'copy_file'):
        return str(args.get('source', ''))[:2048]+' → '+str(args.get('destination', ''))[:2048]
    if name in ('create_folder', 'recycle_file', 'open_file'):
        return str(args.get('path', ''))[:2048]
    if name == 'open_website':
        try:return urlparse(str(args.get('url', ''))).hostname or ''
        except ValueError:return ''
    if name == 'open_application':return str(args.get('app_name',''))[:100]
    if name == 'set_volume':return str(args.get('value',''))[:8]+'%'
    if name == 'set_timer':return str(args.get('seconds',args.get('value','')))[:8]+' s'
    # Never journal typed text, contents, search queries, prompts or tokens.
    return ''


def succeeded(result):
    return not (result is False or isinstance(result, dict) and (result.get('error') or result.get('verified') is False))


class ActionHistory:
    def __init__(self, path=None):
        self.path = Path(path) if path is not None else data_dir()/'actions.sqlite3'

    @contextmanager
    def connect(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        database = sqlite3.connect(self.path, timeout=10)
        database.row_factory = sqlite3.Row
        try:
            database.execute('''CREATE TABLE IF NOT EXISTS actions (
                id TEXT PRIMARY KEY, kind TEXT NOT NULL, detail TEXT NOT NULL,
                created TEXT NOT NULL, status TEXT NOT NULL, inverse TEXT NOT NULL,
                reason TEXT NOT NULL DEFAULT '')''')
            yield database
            database.commit()
        except Exception:
            database.rollback();raise
        finally:database.close()

    def append(self, name, args, status, inverse=None, reason=''):
        identifier=uuid4().hex
        with self.connect() as db:
            db.execute('INSERT INTO actions VALUES (?,?,?,?,?,?,?)',
                       (identifier,name,safe_detail(name,args),datetime.now(timezone.utc).isoformat(),status,json.dumps(inverse or {}),reason))
            db.execute('DELETE FROM actions WHERE id NOT IN (SELECT id FROM actions ORDER BY rowid DESC LIMIT 300) AND status != ?',('undoing',))
        return identifier

    def execute(self, name, args, executor, success=succeeded):
        if name in READ_ONLY or getattr(_LOCAL,'recording',False):return executor()
        _LOCAL.recording=True
        before=None
        try:
            try:before=before_action(name,args)
            except (OSError,ValueError,KeyError,TypeError):pass
            try:result=executor()
            except Exception:
                try:self.append(name,args,'failed',reason='history_failed')
                except (OSError,sqlite3.Error):pass
                raise
            ok=success(result);inverse={}
            if ok and before is not None:
                try:inverse=after_action(name,before)
                except (OSError,ValueError,KeyError,TypeError):pass
            # Failure to store history must not cause callers to replay a
            # successfully executed computer action.
            try:self.append(name,args,'completed' if ok else 'failed',inverse,
                            '' if inverse else 'history_unsupported' if ok else 'history_failed')
            except (OSError,sqlite3.Error):pass
            return result
        finally:_LOCAL.recording=False

    def snapshot(self, language='kk'):
        with self.connect() as db:rows=[dict(row) for row in db.execute('SELECT * FROM actions ORDER BY rowid DESC LIMIT 150')]
        for row in rows:
            inverse=json.loads(row.pop('inverse'))
            row['undoable']=row['status']=='completed' and bool(inverse)
            row['title']=wording(language,*LABELS.get(row['kind'],('Әрекет','Действие','Action')))
            row['time']=datetime.fromisoformat(row['created']).astimezone().strftime('%d.%m %H:%M')
            reason=row['reason']
            row['reason']=wording(language,'Кері қайтару қолжетімсіз','Отмена недоступна','Undo unavailable') if reason=='history_unsupported' else wording(language,'Әрекет орындалмады','Действие не выполнено','Action failed') if reason=='history_failed' else wording(language,'Дерек өзгерді; кері қайтарылмады','Данные изменились; отмена не выполнена','Changed since action; undo blocked') if reason else ''
        return rows

    def latest_undoable(self):
        with self.connect() as db:
            row=db.execute("SELECT id,inverse,status FROM actions WHERE status IN ('completed','blocked','undoing') ORDER BY rowid DESC LIMIT 1").fetchone()
            # Never silently skip a non-reversible latest action and undo an
            # older file operation when the user said 'undo last action'.
            return row['id'] if row and row['status']=='completed' and row['inverse']!='{}' else None

    def _read(self, identifier):
        with self.connect() as db:
            row=db.execute('SELECT * FROM actions WHERE id=?',(identifier,)).fetchone()
        if row is None:raise ValueError('history_missing')
        value=dict(row);value['inverse']=json.loads(value['inverse'])
        if value['status']!='completed' or not value['inverse']:raise ValueError('history_unavailable')
        return value

    def _validate(self, row):
        value=row['inverse'];kind=row['kind']
        if kind in FILE_ACTIONS:
            destination=safe_path(value['destination'])
            if identity(destination.parent)!=value['destination_parent'] or fingerprint(destination,kind=='create_folder')!=value['image']:
                raise ValueError('history_changed')
            if kind=='create_folder' and any(destination.iterdir()):raise ValueError('history_changed')
            if kind=='move_file':
                source=safe_path(value['source'])
                if source.exists() or identity(source.parent)!=value['source_parent']:raise ValueError('history_changed')
        elif kind in ('set_volume','mute'):
            current=platform_win.volume_control()
            if current!=value['current']:raise ValueError('history_changed')
        else:raise ValueError('history_unavailable')

    def preview_undo(self, identifier, language='kk'):
        row=self._read(identifier);self._validate(row);value=row['inverse']
        if row['kind']=='move_file':
            return wording(language,'Файлды қайтару:','Вернуть файл:','Move file back:')+'\n'+value['destination']+'\n→ '+value['source']
        if row['kind']=='copy_file':
            return wording(language,'Өзгермеген көшірмені себетке жіберу:','Переместить неизменённую копию в корзину:','Move the unchanged copy to Recycle Bin:')+'\n'+value['destination']
        if row['kind']=='create_folder':
            return wording(language,'Құрылған бос папканы өшіру:','Удалить созданную пустую папку:','Remove the created empty folder:')+'\n'+value['destination']
        return wording(language,'Дыбысты қалпына келтіру:','Восстановить громкость:','Restore volume:')+' '+str(value['previous']['value'])+'% · '+wording(language,'дыбыс өшіру','без звука','muted')+': '+str(value['previous']['muted'])

    def undo(self, identifier):
        """Fresh UI approval is required by the caller, never by a saved flag."""
        with _UNDO_LOCK:
            row=self._read(identifier)
            self._validate(row)
            with self.connect() as db:
                db.execute('BEGIN IMMEDIATE')
                changed=db.execute("UPDATE actions SET status='undoing' WHERE id=? AND status='completed'",(identifier,)).rowcount
                if changed!=1:raise ValueError('history_unavailable')
            try:
                self._validate(row)
                value=row['inverse'];kind=row['kind']
                if kind=='move_file':platform_win.move_file(value['destination'],value['source'])
                elif kind=='copy_file':platform_win.recycle_file(value['destination'])
                elif kind=='create_folder':safe_path(value['destination']).rmdir()
                else:platform_win.volume_control(value['previous']['value'],mute=value['previous']['muted'])
                if kind=='move_file':
                    if Path(value['destination']).exists() or fingerprint(value['source'])!=value['image']:raise ValueError('history_changed')
                elif kind in ('copy_file','create_folder'):
                    if Path(value['destination']).exists():raise ValueError('history_changed')
                elif platform_win.volume_control()!=value['previous']:raise ValueError('history_changed')
            except Exception:
                with self.connect() as db:db.execute("UPDATE actions SET status='blocked',reason='history_changed' WHERE id=?",(identifier,))
                raise ValueError('history_changed') from None
            with self.connect() as db:db.execute("UPDATE actions SET status='undone',reason='' WHERE id=?",(identifier,))
            return {'undone':True,'id':identifier}


def record_action(name,args,executor,success=succeeded):
    return ActionHistory().execute(name,args,executor,success)
