"""A local vocabulary, not speaker training or an automatic command generator.

Entries add bounded noun/name hints to ASR and correct exact user-authored
aliases. Wake verification always uses the raw transcript; substitutions cannot
alter negation, action words, numbers, or the configured assistant name.
"""
from copy import deepcopy
import json
from pathlib import Path
import re
from threading import RLock
from uuid import uuid4

from ..config import data_dir, load_config
from .voice_text import VoiceText, has_negation

_LOCK = RLock()
MAX_ENTRIES = 100
MAX_ALIASES = 6
MAX_HINT = 600
_CACHE = {}
_RESERVED = set(('''kaito кайто қайто кайту кайта қайта қайда қайту қайты кайдо қайдо
not no never don’t don't dont не нет нельзя ашпа ашба ашпашы қоспа коспа қоспашы
қойма аш ашшы ашып ашу ашыңыз қос қосшы қосып қосу қой қойшы қойып іске
тоқта тоқтат тоқтату өшір өшіру жой жою өшірме жойма сақта сақтау
open close play stop pause start run set execute delete remove copy move rename
undo redo cancel send write type press click volume timer mute unmute
открой открыть закрой закрыть включи выключи запусти удали удалить скопируй
перемести переименуй отправь напиши нажми останови отмени верни
запомни забудь remember forget есіңде есте жадтан
бір екі үш төрт бес алты жеті сегіз тоғыз он жиырма отыз қырық елу жүз
one two three four five six seven eight nine ten hundred
один два три четыре пять шесть семь восемь девять десять сто''').split())
_WAKE = {'kaito', 'кайто', 'қайто', 'кайту', 'қайта', 'қайда', 'қайту', 'қайты', 'кайта', 'кайдо', 'қайдо'}


def _key(value):
    return ' '.join(value.casefold().split())


def _term(value, wake_name=''):
    if not isinstance(value, str):
        raise ValueError('dictionary_invalid')
    value = ' '.join(value.strip().split())
    # Deliberately vocabulary only: no URLs, path separators, executable text,
    # numeric parameters, punctuation sentences, or multi-clause expressions.
    if not 1 <= len(value) <= 60 or not 1 <= len(value.split()) <= 4:
        raise ValueError('dictionary_invalid')
    if any(not (char.isalpha() or char in " '-’") for char in value):
        raise ValueError('dictionary_invalid')
    words = re.findall(r"[^\W\d_]+(?:[’'][^\W\d_]+)?", value.casefold())
    protected = _RESERVED | set(re.findall(r'[^\W\d_]+', wake_name.casefold()))
    if not words or any(word in protected for word in words) or has_negation(value):
        raise ValueError('dictionary_reserved')
    return value


def normalize_entry(value, wake_name=''):
    if not isinstance(value, dict):
        raise ValueError('dictionary_invalid')
    identifier = value.get('id') or str(uuid4())
    if not isinstance(identifier, str) or not re.fullmatch(r'[a-f0-9-]{36}', identifier):
        raise ValueError('dictionary_invalid')
    word = _term(value.get('word'), wake_name)
    raw = value.get('aliases', [])
    if isinstance(raw, str):
        raw = re.split(r'[,;\n]', raw)
    if not isinstance(raw, list) or len(raw) > MAX_ALIASES:
        raise ValueError('dictionary_invalid')
    aliases = []
    for item in raw:
        if isinstance(item, str) and not item.strip():
            continue
        alias = _term(item, wake_name)
        if _key(alias) != _key(word) and _key(alias) not in {_key(a) for a in aliases}:
            aliases.append(alias)
    return dict(id=identifier, word=word, aliases=aliases)


class DictionaryStore:
    def __init__(self, path=None):
        self.path = Path(path) if path is not None else data_dir() / 'personal-dictionary.json'

    def snapshot(self):
        with _LOCK:
            if not self.path.exists():
                return []
            stat = self.path.stat()
            if stat.st_size > 128_000:
                raise ValueError('dictionary_invalid')
            key = str(self.path.resolve())
            version = (stat.st_mtime_ns, stat.st_size)
            cached = _CACHE.get(key)
            if cached and cached[0] == version:
                return deepcopy(cached[1])
            rows = json.loads(self.path.read_text(encoding='utf-8'))
            if not isinstance(rows, list) or len(rows) > MAX_ENTRIES:
                raise ValueError('dictionary_invalid')
            rows = [normalize_entry(row) for row in rows]
            _CACHE[key] = (version, rows)
            return deepcopy(rows)

    def _write(self, rows):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temporary = self.path.with_suffix('.tmp')
        temporary.write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding='utf-8')
        temporary.replace(self.path)
        _CACHE.pop(str(self.path.resolve()), None)

    def save(self, value):
        normalized = normalize_entry(value, load_config().name)
        with _LOCK:
            rows = self.snapshot()
            incoming = {_key(normalized['word']), *(_key(a) for a in normalized['aliases'])}
            for row in rows:
                terms = {_key(row['word']), *(_key(a) for a in row['aliases'])}
                if row['id'] != normalized['id'] and incoming & terms:
                    raise ValueError('dictionary_duplicate')
            index = next((i for i, row in enumerate(rows) if row['id'] == normalized['id']), None)
            if index is None:
                if len(rows) >= MAX_ENTRIES:
                    raise ValueError('dictionary_limit')
                rows.append(normalized)
            else:
                rows[index] = normalized
            self._write(rows)
            return deepcopy(normalized)

    def delete(self, identifier):
        with _LOCK:
            rows = self.snapshot()
            remaining = [row for row in rows if row['id'] != identifier]
            if len(rows) != len(remaining):
                self._write(remaining)
                return True
            return False


def current_entries(wake_name=None):
    """Malformed local files must not break voice recognition."""
    if wake_name is None:
        wake_name = load_config().name
    try:
        rows = DictionaryStore().snapshot()
    except (OSError, ValueError, TypeError):
        return []
    valid = []
    for row in rows:
        try:
            valid.append(normalize_entry(row, wake_name))
        except ValueError:
            pass  # Name changed since the entry was authored.
    return valid


def vocabulary_hint(base='', wake_name=None):
    values = list(dict.fromkeys(part.strip() for part in str(base or '').split(',') if part.strip()))
    used = len(', '.join(values))
    for row in current_entries(wake_name):
        word = row['word']
        if used + len(word) + 2 > MAX_HINT:
            break
        if word.casefold() in {value.casefold() for value in values}:
            continue
        values.append(word)
        used += len(word) + 2
    return ', '.join(values)[:MAX_HINT] or None


def error_message(key, language='kk'):
    messages = {
        'dictionary_invalid': ('Сөз бен нұсқаларын тексеріңіз: әріптер, 1–4 сөз, ең көбі 6 нұсқа.',
                               'Проверьте слово и варианты: буквы, 1–4 слова, до 6 вариантов.',
                               'Check the word and aliases: letters, 1–4 words, up to 6 aliases.'),
        'dictionary_reserved': ('Бұйрықты, терістеуді немесе Кайтоның атын сөздікпен өзгертуге болмайды.',
                                'Нельзя заменять команды, отрицания или имя помощника.',
                                'Commands, negation and the assistant’s name cannot be replaced.'),
        'dictionary_duplicate': ('Бұл сөз не нұсқа сөздікте бар.', 'Это слово или вариант уже есть.',
                                 'This word or alias already exists.'),
        'dictionary_limit': ('Сөздікке ең көбі 100 жазба қосуға болады.', 'В словаре может быть до 100 записей.',
                             'The dictionary can contain up to 100 entries.'),
    }
    return messages.get(key, messages['dictionary_invalid'])[{'kk':0,'ru':1,'en':2}.get(language,0)]


def correct_transcript(text, wake_name=None):
    """Replace names in a single pass, retaining language and all other text."""
    value = str(text)
    language = getattr(text, 'language', '')
    # On a negative request, retain the entire original transcript verbatim.
    # This also protects attached Kazakh negation such as 'ютубашпа'.
    if not value or has_negation(value):
        return VoiceText(value, language)
    rows = current_entries(wake_name)
    replacements = {}
    for row in rows:
        for alias in row['aliases']:
            replacements[_key(alias)] = row['word']
    if not replacements:
        return VoiceText(value, language)
    alternatives = [re.escape(alias).replace(r'\ ', r'\s+') for alias in sorted(replacements, key=len, reverse=True)]
    pattern = r'(?<![\w’\'\-])(?:' + '|'.join(alternatives) + r')(?![\w’\'\-])'
    corrected = re.sub(pattern, lambda match: replacements[_key(match.group())], value, flags=re.I)
    return VoiceText(corrected, language)
