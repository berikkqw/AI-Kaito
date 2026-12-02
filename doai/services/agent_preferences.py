"""Local appearance and conversation preferences, separate from account secrets."""
from copy import deepcopy
import json
from pathlib import Path
from threading import RLock
from urllib.parse import urlparse

from ..config import data_dir

from .skin_catalog import SKINS,brand_skin
VOICE_MODES = ('inherit', 'system', 'natural', 'clone')
_LOCK = RLock()


def normalize_preferences(value):
    if not isinstance(value, dict):
        raise ValueError('invalid_agent_style')
    personality = value.get('personality', '')
    voice = value.get('voice', 'inherit')
    gender = value.get('gender', 'female')
    skin = value.get('skin', 'agent')
    share_memory = value.get('share_memory', False)
    if (not isinstance(personality, str) or len(personality) > 1200
            or voice not in VOICE_MODES or gender not in ('female', 'male') or skin not in SKINS
            or type(share_memory) is not bool):
        raise ValueError('invalid_agent_style')
    return dict(personality=personality.strip(), voice=voice, gender=gender, skin=skin,
                share_memory=share_memory)


class AgentPreferenceStore:
    def __init__(self, path=None):
        self.path = Path(path) if path is not None else data_dir() / 'agent-styles.json'

    def snapshot(self):
        with _LOCK:
            if not self.path.exists():
                return {}
            raw = json.loads(self.path.read_text(encoding='utf-8'))
            if not isinstance(raw, dict) or len(raw) > 100:
                raise ValueError('invalid_agent_style')
            return {identifier: normalize_preferences(style) for identifier, style in raw.items()
                    if isinstance(identifier, str) and 0 < len(identifier) <= 100}

    def get(self, identifier):
        return self.snapshot().get(identifier)

    def save(self, identifier, value):
        if not isinstance(identifier, str) or not identifier or len(identifier) > 100:
            raise ValueError('invalid_agent_style')
        normalized = normalize_preferences(value)
        with _LOCK:
            rows = self.snapshot()
            if identifier not in rows and len(rows) >= 100:
                raise ValueError('invalid_agent_style')
            rows[identifier] = normalized
            self.path.parent.mkdir(parents=True, exist_ok=True)
            temporary = self.path.with_suffix('.tmp')
            temporary.write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding='utf-8')
            temporary.replace(self.path)
        return deepcopy(normalized)

    def delete(self, identifier):
        with _LOCK:
            rows = self.snapshot()
            if identifier not in rows:
                return False
            del rows[identifier]
            temporary = self.path.with_suffix('.tmp')
            temporary.write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding='utf-8')
            temporary.replace(self.path)
            return True


def effective_config(config, agent_id, preferences=None):
    """Copy settings for one response; fallback agents retain their own style.

    Changing an agent's style must not replace global settings, account details,
    voice samples, or consent. The controller passes its cached snapshot to
    avoid disk reads during frame updates.
    """
    result = deepcopy(config)
    result.active_agent=agent_id
    if agent_id in ('ollama','anthropic'):result.provider=agent_id
    rows = preferences if preferences is not None else AgentPreferenceStore().snapshot()
    value = rows.get(agent_id)
    style = normalize_preferences(value) if value is not None else None
    # Existing consent covers Anthropic and local inference. Automatic quota
    # fallback must not silently disclose personal facts to a new cloud API.
    approved = agent_id in ('ollama', 'anthropic', 'claude_cli', 'demo')
    profile = next((row for row in config.agent_profiles if row.get('id') == agent_id), None)
    if profile and profile.get('kind') == 'compatible':
        try:
            url = urlparse(profile.get('endpoint', ''))
            local = url.scheme in ('http', 'https') and url.hostname in ('127.0.0.1', 'localhost', '::1')
        except (TypeError, ValueError):
            local = False
        approved = local
    result.share_personal_context = bool(config.share_personal_context and
                                         (approved or style and style['share_memory']))
    result.natural_voice_gender = 'female'
    if value is None:
        result.mascot_skin = config.agent_skins.get(agent_id, config.mascot_skin)
        if result.mascot_skin=='agent':result.mascot_skin=brand_skin((profile or {}).get('brand') or (profile or {}).get('name') or agent_id.removeprefix('catalog_'))
        return result
    if style['personality']:
        result.personality = style['personality']
    if style['voice'] != 'inherit':
        result.tts_voice = style['voice']
    if result.tts_voice == 'natural' and not result.natural_voice_consent:
        result.tts_voice = 'system'
    if result.tts_voice == 'clone' and not result.voice_reference:
        result.tts_voice = 'system'
    result.natural_voice_gender = style['gender']
    result.mascot_skin = config.agent_skins.get(agent_id,style['skin'])
    if result.mascot_skin=='agent':result.mascot_skin=brand_skin((profile or {}).get('brand') or (profile or {}).get('name') or agent_id.removeprefix('catalog_'))
    return result
