"""Small, user-authored routines. This module validates and describes, never executes.

Each run is a new request. The controller must show the concrete plan and obtain
approval before executing the returned commands; saving a routine grants no
standing permission to run it.
"""
from copy import deepcopy
import json
from pathlib import Path
import re
from threading import RLock
from urllib.parse import urlparse
from uuid import uuid4

from ..config import data_dir

_LOCK = RLock()
MAX_ROUTINES = 40
MAX_STEPS = 8


def safe_url(value):
    if not isinstance(value, str):
        raise ValueError('invalid_routine_url')
    value = value.strip()
    if not value or len(value) > 2048 or re.search(r'[\s<>"\\\x00-\x1f\x7f]', value):
        raise ValueError('invalid_routine_url')
    if '://' not in value:
        value = 'https://' + value
    try:
        parsed = urlparse(value)
        host = parsed.hostname or ''
        if (parsed.scheme not in ('http', 'https') or parsed.username or parsed.password
                or not re.fullmatch(r'[a-zA-Z0-9-]+(?:\.[a-zA-Z0-9-]+)+', host)
                or (parsed.port is not None and not 1 <= parsed.port <= 65535)):
            raise ValueError('invalid_routine_url')
    except ValueError:
        raise ValueError('invalid_routine_url') from None
    return value


def _integer(value, minimum, maximum):
    if isinstance(value, bool) or not isinstance(value, (str, int)):
        raise ValueError('invalid_routine_step')
    try:
        number = int(value)
    except (ValueError, TypeError):
        raise ValueError('invalid_routine_step') from None
    if not minimum <= number <= maximum:
        raise ValueError('invalid_routine_step')
    return number


def normalize_step(step):
    if not isinstance(step, dict):
        raise ValueError('invalid_routine_step')
    kind = step.get('kind')
    if kind == 'application':
        allowed={'notepad','calculator','explorer','paint','chrome','edge','word','excel','vscode','terminal','minecraft'}
        value=str(step.get('value','')).strip().lower()
        if value not in allowed:raise ValueError('invalid_routine_step')
        return {'kind':kind,'value':value}
    if kind == 'document':
        value=Path(str(step.get('value',''))).expanduser()
        if not value.is_absolute() or value.suffix.lower() not in ('.pdf','.docx','.xlsx','.pptx','.txt','.md','.png','.jpg','.jpeg'):raise ValueError('invalid_routine_step')
        return {'kind':kind,'value':str(value.resolve())}
    if kind == 'open_url':
        return {'kind': kind, 'value': safe_url(step.get('value'))}
    if kind == 'volume':
        return {'kind': kind, 'value': _integer(step.get('value'), 0, 100)}
    if kind == 'timer':
        return {'kind': kind, 'value': _integer(step.get('value'), 1, 1440)}
    raise ValueError('invalid_routine_step')


def normalize_routine(value, identifier=None):
    if not isinstance(value, dict):
        raise ValueError('invalid_routine')
    name, trigger = value.get('name', ''), value.get('trigger', '')
    if not isinstance(name, str) or not name.strip() or len(name) > 80:
        raise ValueError('invalid_routine')
    if not isinstance(trigger, str) or len(trigger) > 100:
        raise ValueError('invalid_routine')
    if any(ord(char) < 32 for char in name + trigger):
        raise ValueError('invalid_routine')
    steps = value.get('steps')
    if not isinstance(steps, list) or not 1 <= len(steps) <= MAX_STEPS:
        raise ValueError('invalid_routine')
    identifier = identifier or value.get('id') or str(uuid4())
    if not isinstance(identifier, str) or not re.fullmatch(r'[a-f0-9-]{36}', identifier):
        raise ValueError('invalid_routine')
    return dict(id=identifier, name=name.strip(), trigger=trigger.strip(),
                steps=[normalize_step(step) for step in steps])


def _phrase(text):
    return re.sub(r'\s+', ' ', str(text)).strip().strip(' .!?').casefold()


def match_routine(text, routines):
    """Only an exact explicit saved phrase (or run <name>), never a substring."""
    phrase = _phrase(text)
    if not phrase:
        return None
    matches = []
    for routine in routines:
        name = _phrase(routine['name'])
        trigger = _phrase(routine.get('trigger', ''))
        candidates = {name, f'run {name}', f'запусти {name}', f'{name} қос', f'{name} іске қос'}
        if trigger:
            candidates.add(trigger)
        if phrase in candidates:
            matches.append(routine)
    # Ambiguity is not resolved by silently running the first match.
    return deepcopy(matches[0]) if len(matches) == 1 else None


def preview_steps(routine, language='kk'):
    labels = {
        'kk': ('Сайтты ашу: {}', 'Дыбыс: {}%', 'Таймер: {} минут'),
        'ru': ('Открыть сайт: {}', 'Громкость: {}%', 'Таймер: {} мин'),
        'en': ('Open website: {}', 'Volume: {}%', 'Timer: {} min'),
    }.get(language, ('Open website: {}', 'Volume: {}%', 'Timer: {} min'))
    extra={'kk':('Қолданба: ','Файл: '),'ru':('Приложение: ','Файл: '),'en':('App: ','File: ')}.get(language,('App: ','File: '))
    return [((extra[0] if step['kind']=='application' else extra[1])+step['value']) if step['kind'] in ('application','document') else labels[('open_url', 'volume', 'timer').index(step['kind'])].format(step['value'])
            for step in normalize_routine(routine)['steps']]


def commands_for(routine):
    """Return the validated plan. Calling this does not authorize execution."""
    from .voice_commands import Command
    result = []
    for step in normalize_routine(routine)['steps']:
        kind = step['kind']
        result.append(Command('website' if kind == 'open_url' else kind,
                              str(step['value'] * 60 if kind == 'timer' else step['value'])))
    return result


class ScenarioStore:
    def __init__(self, path=None):
        self.path = Path(path) if path is not None else data_dir() / 'routines.json'

    def snapshot(self):
        with _LOCK:
            if not self.path.exists():
                return []
            raw = json.loads(self.path.read_text(encoding='utf-8'))
            if not isinstance(raw, list) or len(raw) > MAX_ROUTINES:
                raise ValueError('invalid_routine_store')
            return [normalize_routine(row) for row in raw]

    def _write(self, rows):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temporary = self.path.with_suffix('.tmp')
        temporary.write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding='utf-8')
        temporary.replace(self.path)

    def save(self, value):
        normalized = normalize_routine(value)
        with _LOCK:
            rows = self.snapshot()
            for row in rows:
                if row['id'] != normalized['id'] and normalized['trigger'] and _phrase(row['trigger']) == _phrase(normalized['trigger']):
                    raise ValueError('routine_trigger_exists')
            index = next((i for i, row in enumerate(rows) if row['id'] == normalized['id']), None)
            if index is None:
                if len(rows) >= MAX_ROUTINES:
                    raise ValueError('routine_limit')
                rows.append(normalized)
            else:
                rows[index] = normalized
            self._write(rows)
        return deepcopy(normalized)

    def get(self, identifier):
        return next((row for row in self.snapshot() if row['id'] == identifier), None)

    def match_command(self, text, language=None):
        # Language is accepted for controller convenience; names and trigger
        # phrases are user-authored and matched without translating them.
        return match_routine(text, self.snapshot())

    def delete(self, identifier):
        with _LOCK:
            rows = self.snapshot()
            remaining = [row for row in rows if row['id'] != identifier]
            if len(rows) == len(remaining):
                return False
            self._write(remaining)
            return True
