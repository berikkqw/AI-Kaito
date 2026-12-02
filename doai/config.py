import json
import os
import re
import threading
import math
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path

from .i18n import system_language

_CONFIG_LOCK = threading.RLock()


def data_dir() -> Path:
    root = Path(os.getenv("DOAI_DATA_DIR") or Path(os.getenv("APPDATA", Path.home() / ".config")) / "DoAI")
    root.mkdir(parents=True, exist_ok=True)
    return root


@dataclass
class Config:
    name: str = ""
    personality: str = ""
    language: str = field(default_factory=system_language)
    speech_language: str = 'kk'
    microphone_device: str = ''
    screen_monitor_enabled: bool = False
    theme: str = "light"
    avatar: str = "smile"
    avatar_color: str = "#FFFFFF"
    model: str = "claude-sonnet-5-5"
    provider: str = "claude_cli"
    local_model: str = "qwen3:4b-local"
    local_vision_model: str = "qwen3.5:2b"
    hotkey: str = "Ctrl+Alt+Space"
    startup: bool = False
    save_history: bool = False
    notifications: bool = True
    speak_answers: bool = False
    tts_voice: str = 'system'
    natural_voice_consent: bool = False
    companion_enabled: bool = True
    companion_focus: bool = False
    focus_important_chats: list[str] = field(default_factory=list)
    companion_sleep: bool = True
    barge_in_enabled: bool = True
    startup_briefing: bool = True
    voice_reference: str = ''
    voice_name: str = ''
    character_voices: dict = field(default_factory=dict)
    wake_word_enabled: bool = False
    always_on_top: bool = True
    camera_docked: bool = False
    share_personal_context: bool = True
    position: dict = field(default_factory=dict)
    allowed_tools: list[str] = field(default_factory=list)
    island_theme: str = 'dark'
    glass_opacity: float = 0.82
    glass_blur: int = 2
    glass_sheen: float = .65
    dock_revision: int = 1
    panel_radius: int = 16
    claude_terminal: bool = True
    claude_model: str = 'sonnet'
    always_show_pill: bool = False
    reduce_motion: bool = False
    mascot_accessory: str = 'none'
    screen_name: str = ''
    api_endpoint: str = 'https://api.anthropic.com'
    clipboard_enabled: bool = False
    music_enabled: bool = True
    voice_enabled: bool = False
    dictation_enabled: bool = False
    dictation_key: str = 'Right Ctrl'
    recording_notice_seen: bool = False
    hook_timeout: int = 60
    hook_auto_peek: bool = True
    last_recap: str = ''
    release_manifest_url: str = ''
    release_public_key: str = ''
    mascot_skin: str = 'agent'
    skin_color: str = ''
    glow_strength: float = 0.75
    glow_spectrum: bool = False
    agent_skins: dict = field(default_factory=dict)
    dock_tabs: list = field(default_factory=lambda:['whatsapp','telegram','instagram','binance','agents','mail'])
    messenger_services: list = field(default_factory=list)
    agent_profiles: list = field(default_factory=list)
    active_agent: str = ''
    home_agents: list = field(default_factory=list)
    home_agents_custom: bool = False
    auto_fallback: bool = True
    music_source: str = 'local'
    binance_assets: list = field(default_factory=lambda:['BTC','ETH','BNB','SOL','XRP','DOGE'])
    catalog_agents: list = field(default_factory=lambda:['codex'])
    monitor_codex: bool = False
    open_on_hover: bool = False
    mail_enabled: bool = False
    mail_host: str = ''
    mail_address: str = ''


def load_config(path: Path | None = None) -> Config:
    target = path or data_dir() / "config.json"
    if not target.exists():
        return Config()
    try:
        with _CONFIG_LOCK:
            raw = json.loads(target.read_text(encoding="utf-8"))
        if not isinstance(raw, dict):
            return Config()
        defaults = Config()
        for key, value in raw.items():
            if key in Config.__dataclass_fields__ and type(value) is type(getattr(defaults, key)):
                setattr(defaults, key, value)
        defaults.name = defaults.name.strip()[:24]
        defaults.home_agents=list(dict.fromkeys(x for x in defaults.home_agents if isinstance(x,str) and 0<len(x)<=100))[:6]
        defaults.tts_voice=defaults.tts_voice if defaults.tts_voice in ('system','clone','natural') else 'system'
        if defaults.tts_voice=='natural' and not defaults.natural_voice_consent:defaults.tts_voice='system'
        if not re.fullmatch(r'[a-f0-9]{24}\.wav',defaults.voice_reference):defaults.voice_reference=''
        defaults.voice_name=defaults.voice_name[:48]
        from .services.character_voice import normalize
        defaults.character_voices=normalize(defaults.character_voices)
        if not defaults.voice_reference and defaults.tts_voice=='clone':defaults.tts_voice='system'
        defaults.provider = defaults.provider if defaults.provider in {'claude_cli', 'anthropic', 'demo'} else 'claude_cli'
        if defaults.active_agent == 'ollama':defaults.active_agent='claude_cli'
        defaults.home_agents=[a for a in defaults.home_agents if a != 'ollama']
        if not re.fullmatch(r'[A-Za-z0-9_./:-]{1,120}', defaults.local_model):
            defaults.local_model = 'qwen3:4b-local'
        if not re.fullmatch(r'[A-Za-z0-9_./:-]{1,120}', defaults.local_vision_model):
            defaults.local_vision_model = 'qwen3.5:2b'
        defaults.language = defaults.language if defaults.language in {"en", "ru", "kk"} else system_language()
        defaults.speech_language = defaults.speech_language if defaults.speech_language in {'kk','ru','en'} else 'kk'
        defaults.theme = defaults.theme if defaults.theme in {"light", "dark", "system"} else "light"
        defaults.avatar = defaults.avatar if defaults.avatar in {"smile", "circle", "spark"} else "smile"
        defaults.island_theme=defaults.island_theme if defaults.island_theme in {'dark','light','system','glass'} else 'dark'
        defaults.glass_blur=raw.get('glass_blur',2) if type(raw.get('glass_blur',2)) is int and raw.get('glass_blur',2) in (0,1,2) else 2
        opacity=raw.get('glass_opacity',.82)
        defaults.glass_opacity=max(.08,min(1.,opacity)) if type(opacity) in (int,float) and math.isfinite(opacity) else .82
        sheen=raw.get('glass_sheen',.65)
        defaults.glass_sheen=max(0.,min(1.,sheen)) if type(sheen) in (int,float) and math.isfinite(sheen) else .65
        defaults.mascot_accessory=defaults.mascot_accessory if defaults.mascot_accessory in {'none','tymaq','glasses','headphones'} else 'none'
        defaults.hook_timeout=max(10,min(60,defaults.hook_timeout))
        defaults.agent_profiles=[p for p in defaults.agent_profiles if isinstance(p,dict) and isinstance(p.get('id'),str) and p.get('kind') in ('compatible','launcher')][:20]
        defaults.messenger_services=list(dict.fromkeys(x for x in defaults.messenger_services if x in ('whatsapp','telegram','instagram'))) if isinstance(defaults.messenger_services,list) else []
        defaults.dock_tabs=list(dict.fromkeys(t for t in defaults.dock_tabs if t in ('home','chat','agents','camera','music','timer','mail','inbox','clipboard','notes','claude','messengers','whatsapp','telegram','instagram','personal','routines','screen_help','dictionary','action_history','study','work','phone','github','binance')))[:12]
        if raw.get('dock_revision',0)<1 and 'binance' not in defaults.dock_tabs:
            after=max((defaults.dock_tabs.index(t)+1 for t in ('whatsapp','telegram','instagram') if t in defaults.dock_tabs),default=0)
            defaults.dock_tabs.insert(after,'binance')
        defaults.dock_revision=1
        from .services.agent_catalog import CATALOG
        valid_catalog={r[0] for r in CATALOG}
        defaults.catalog_agents=list(dict.fromkeys(v for v in defaults.catalog_agents if isinstance(v,str) and v in valid_catalog))
        from .services.skin_catalog import VALID_SKINS
        defaults.mascot_skin=defaults.mascot_skin if defaults.mascot_skin in VALID_SKINS else 'agent'
        defaults.skin_color=defaults.skin_color.upper() if re.fullmatch(r'#[0-9a-fA-F]{6}',defaults.skin_color) else ''
        strength=raw.get('glow_strength',0.75)
        defaults.glow_strength=max(0.,min(1.,float(strength))) if type(strength) in (int,float) and math.isfinite(strength) else 0.75
        defaults.agent_skins={k:v for k,v in defaults.agent_skins.items() if isinstance(k,str) and v in VALID_SKINS} if isinstance(defaults.agent_skins,dict) else {}
        if not re.fullmatch(r"#[0-9a-fA-F]{6}", defaults.avatar_color):
            defaults.avatar_color = "#FFFFFF"
        defaults.allowed_tools = [v for v in defaults.allowed_tools if isinstance(v, str)]
        if not all(isinstance(defaults.position.get(key), (int, float)) and math.isfinite(defaults.position[key]) and 0 <= defaults.position[key] <= 1 for key in ("x", "y")):
            defaults.position = {}
        return defaults
    except (OSError, ValueError, TypeError):
        return Config()


def save_config(config: Config, path: Path | None = None) -> None:
    target = path or data_dir() / "config.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    with _CONFIG_LOCK:
        temporary = target.with_suffix(".tmp")
        temporary.write_text(json.dumps(asdict(config), ensure_ascii=False, indent=2), encoding="utf-8")
        for attempt in range(6):
            try:
                temporary.replace(target)
                break
            except PermissionError:
                if attempt == 5:
                    raise
                # Windows readers and indexing tools can briefly hold the old file.
                time.sleep(0.02 * (attempt + 1))
