"""Spoken forms for service names that local Cyrillic voices cannot tokenize."""
import re
import unicodedata

_BRANDS = {
    'kaito': ('Кайто', 'Кайто'), 'google': ('Гугл', 'Гугл'),
    'youtube': ('Ютуб', 'Ютуб'), 'spotify': ('Спотифай', 'Спотифай'),
    'whatsapp': ('Уатсап', 'Ватсап'), 'telegram': ('Телеграм', 'Телеграм'),
    'instagram': ('Инстаграм', 'Инстаграм'), 'kinopoisk': ('Кинопоиск', 'Кинопоиск'),
    'git': ('Гит','Гит'), 'push': ('Пуш','Пуш'),
    'github': ('Гитхаб','Гитхаб'), 'vscode': ('Ви Эс Код','Ви Эс Код'),
    'chrome': ('Хром','Хром'), 'discord': ('Дискорд','Дискорд'),
    'github desktop': ('Гитхаб Десктоп','Гитхаб Десктоп'), 'vs code': ('Ви Эс Код','Ви Эс Код'),
    'excel': ('Эксель','Эксель'), 'word': ('Ворд','Ворд'), 'edge': ('Эдж','Эдж'),
    'chatgpt': ('Чат Джи Пи Ти', 'Чат Джи Пи Ти'),
}
_BRAND = re.compile(r'(?<!\w)(' + '|'.join(sorted(_BRANDS,key=len,reverse=True)) + r')(?!\w)', re.I)
_KK_UNITS = ('нөл', 'бір', 'екі', 'үш', 'төрт', 'бес', 'алты', 'жеті', 'сегіз', 'тоғыз')
_KK_TENS = ('', 'он', 'жиырма', 'отыз', 'қырық', 'елу', 'алпыс', 'жетпіс', 'сексен', 'тоқсан')

def _kk_integer(match):
    digits = match.group()
    number = int(digits)
    if len(digits) > 1 and digits.startswith('0'):
        return ' '.join(_KK_UNITS[int(digit)] for digit in digits)
    hundreds, rest = divmod(number, 100)
    tens, ones = divmod(rest, 10)
    parts = []
    if hundreds:
        if hundreds > 1:
            parts.append(_KK_UNITS[hundreds])
        parts.append('жүз')
    if tens:
        parts.append(_KK_TENS[tens])
    if ones or not parts:
        parts.append(_KK_UNITS[ones])
    return ' '.join(parts)

def spoken_text(text, language, clone=False):
    text = unicodedata.normalize('NFC', str(text)[:6000])
    if language not in ('kk', 'ru'):
        return text
    text = _BRAND.sub(lambda m: _BRANDS[m[0].lower()][language == 'ru'], text)
    if clone:
        # MMS vocabularies omit ё. Its actual sound matters in words like «всё».
        text = text.replace('ё', 'йо').replace('Ё', 'Йо')
        if language == 'kk':
            # The Kazakh model lacks ч, including in borrowed product names.
            text = text.replace('ч', 'тш').replace('Ч', 'Тш')
            text = re.sub(r'(?<!\w)[0-9]{1,3}(?!\w)', _kk_integer, text)
    return text
