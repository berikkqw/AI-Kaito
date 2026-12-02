"""Transcripts retain their spoken language without changing the UI locale."""
import re

class NoSpeech(str):
    """Empty capture with no confirmed speech, distinct from a failed decode."""


class VoiceText(str):
    def __new__(cls,text='',language=''):
        value=super().__new__(cls,text)
        value.language=language
        return value

def language_of(text,fallback='kk'):
    known=getattr(text,'language','')
    if known in ('kk','ru','en'):return known
    value=str(text).casefold()
    if re.search(r'[әғқңөұүһі]|\b(?:аш|ашшы|ашып|ашпа|кой|кос|берші|сәлем|ash|ashpa)\b|(?:ютуб|youtube|гугл)аш\b',value):return 'kk'
    if re.search(r'[а-яё]',value):return 'ru'
    if re.search(r'\b(?:open|play|stop|what|how|hello|please|the|is)\b',value):return 'en'
    return fallback if fallback in ('kk','ru','en') else 'kk'

def has_negation(text):
    value=str(text).casefold()
    return bool(re.search(r"\b(?:не|not|don.t|dont)\b|(?:ашпа|ашба|ашпашы|қоспа|коспа|қоспашы|қойма|ashpa)\b",value))
