"""Vector character choices; provider branding is separate from agent accounts."""

_GENERIC = (
    ('orbit', ('Орбита', 'Орбита', 'Orbit'), '#B7ADFF', '#7668D7'),
    ('seed', ('Өркен', 'Росток', 'Sprout'), '#B6F4CA', '#46BFA0'),
    ('ribbon', ('Лента', 'Лента', 'Ribbon'), '#FFC8EA', '#B188EF'),
    ('cat', ('Мысық', 'Кот', 'Cat'), '#FFC98C', '#E8A1C1'),
    ('ghost', ('Елес', 'Призрак', 'Ghost'), '#D8E7FF', '#A8B8F2'),
    ('moth', ('Көбелек', 'Мотылёк', 'Moth'), '#E6C7FF', '#B69DEB'),
    ('nova', ('Жұлдыз', 'Звезда', 'Nova'), '#FFE7A3', '#F4B66C'),
    ('fox', ('Түлкі', 'Лиса', 'Fox'), '#FFBD80', '#F28165'),
    ('panda', ('Панда', 'Панда', 'Panda'), '#F1F5F8', '#BEDACD'),
    ('owl', ('Үкі', 'Сова', 'Owl'), '#C5B4F3', '#8E91D8'),
    ('otter', ('Кәмшат', 'Выдра', 'Otter'), '#E6C5A8', '#BF917E'),
    ('moon', ('Ай', 'Луна', 'Moon'), '#FFF0BB', '#E8C47B'),
    ('jelly', ('Медуза', 'Медуза', 'Jelly'), '#F3B8E8', '#BFA0F6'),
    ('comet', ('Комета', 'Комета', 'Comet'), '#AFF1F5', '#78BDE5'),
    ('lotus', ('Лотос', 'Лотос', 'Lotus'), '#FAC2DC', '#D88DCA'),
    ('prism', ('Призма', 'Призма', 'Prism'), '#B6EBEF', '#A79DFA'),
    ('aurora', ('Шұғыла', 'Сияние', 'Aurora'), '#9BEBD9', '#A2A6F5'),
)
_BRANDED = (
    ('claude', 'Claude', '#F2B494', '#D97757'),
    ('grok', 'Grok', '#EEF4FF', '#AAB9CF'),
    ('openai', 'OpenAI', '#B8EAD9', '#61BEA3'),
    ('gemini', 'Gemini', '#95C4FF', '#BE9AEA'),
    ('github', 'GitHub', '#C9D5EE', '#8F9EBE'),
    ('mistral', 'Mistral', '#FFD56D', '#F29656'),
    ('deepseek', 'DeepSeek', '#A0CCFF', '#6F99E9'),
    ('ollama', 'Ollama', '#F5E9DC', '#CEBEAF'),
)
GENERIC_SKINS = tuple(row[0] for row in _GENERIC)
BRANDED_SKINS = tuple(row[0] for row in _BRANDED)
SKINS = ('agent',) + GENERIC_SKINS + BRANDED_SKINS
VALID_SKINS = frozenset(SKINS)


def brand_skin(brand):
    """Resolve explicit provider/catalog identifiers, without touching accounts."""
    value = str(brand or '').strip().casefold()
    aliases = {
        'anthropic': 'claude', 'claude_cli': 'claude',
        'grok_web': 'grok', 'xai': 'grok',
        'codex': 'openai', 'codex_cli': 'openai', 'chatgpt': 'openai',
        'copilot': 'github', 'githubcopilot': 'github',
        'gemini_cli': 'gemini', 'google': 'gemini',
    }
    value = aliases.get(value, value)
    return value if value in BRANDED_SKINS else 'orbit'


def skin_rows(language='kk'):
    index = {'kk': 0, 'ru': 1, 'en': 2}.get(language, 0)
    rows = [dict(id='agent', label=('Агент стилі', 'Стиль агента', 'Agent identity')[index],
                 primary='#CBD5E1', secondary='#8794A8', brand=False, brand_id='')]
    rows += [dict(id=identifier, label=names[index], primary=primary, secondary=secondary,
                  brand=False, brand_id='')
             for identifier, names, primary, secondary in _GENERIC]
    rows += [dict(id=identifier, label=name, primary=primary, secondary=secondary,
                  brand=True, brand_id=identifier)
             for identifier, name, primary, secondary in _BRANDED]
    return rows
