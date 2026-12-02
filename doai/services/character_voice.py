"""Validated character-specific voices; samples stay in the local voice store."""
import re
from .skin_catalog import ANIME_SKINS


def normalize(value):
    if not isinstance(value, dict):
        return {}
    result = {}
    for skin, row in value.items():
        if skin not in ANIME_SKINS or not isinstance(row, dict):
            continue
        mode = row.get('mode', 'inherit')
        gender = row.get('gender', 'male')
        reference = row.get('reference', '')
        if mode not in ('inherit', 'system', 'natural', 'clone') or gender not in ('male', 'female'):
            continue
        if not isinstance(reference, str) or (reference and not re.fullmatch(r'[a-f0-9]{24}\.wav', reference)):
            continue
        result[skin] = dict(mode=mode, gender=gender, reference=reference,
                            name=str(row.get('name', ''))[:48])
    return result


def apply(config, rows):
    row = normalize(rows).get(config.mascot_skin)
    if row is None or row['mode'] == 'inherit':
        return config
    config.tts_voice = row['mode']
    config.natural_voice_gender = row['gender']
    config.voice_reference = row['reference']
    config.voice_name = row['name']
    if config.tts_voice == 'natural' and not config.natural_voice_consent:
        config.tts_voice = 'system'
    if config.tts_voice == 'clone' and not config.voice_reference:
        config.tts_voice = 'system'
    return config
