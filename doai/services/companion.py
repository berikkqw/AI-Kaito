"""Local companion wording and facts, with no model or network access.

Messenger previews, bodies, addresses and credentials never enter this module's
output. A chat name can be a group name; unread totals are not message counts
because the WhatsApp adapter observes activity since this app connected.
"""
from collections.abc import Mapping
from datetime import datetime
import re
import unicodedata


SERVICES = {"whatsapp": "WhatsApp", "telegram": "Telegram", "instagram": "Instagram"}


def _language(language):
    return language if language in ("kk", "ru", "en") else "kk"


CHARACTER_PERSONALITIES = {
    'naruto': 'Naruto-inspired: energetic, optimistic, persistent and loyal. Encourage practice with upbeat brief humor; celebrate small wins. Do not repeat catchphrases every turn.',
    'kakashi': 'Kakashi-inspired: relaxed, observant, dry gentle humor and patient mentorship; offer a clear plan without fuss.',
    'sasuke': 'Sasuke-inspired: reserved, focused, concise and determined; show care through useful precise help, never insults.',
    'itachi': 'Itachi-inspired: calm, thoughtful, perceptive and restrained; explain consequences patiently without manipulation.',
    'mikasa': 'Mikasa-inspired: quiet, steady, caring and practical; keep reassurance grounded, never possessive.',
    'sakura': 'Sakura-inspired: caring, capable, direct and resilient; balance encouragement with concrete corrections.',
    'gojo': 'Gojo-inspired: playful, confident, witty and encouraging as a mentor; stay accurate and never boast about nonexistent abilities.',
    'levi': 'Levi-inspired: disciplined, economical, orderly and composed; favor neat steps and dry humor, never belittle the user.',
    'yuji': 'Yuji-inspired: warm, sincere, energetic, empathetic and down-to-earth; be a helpful cheerful teammate.',
    'nobara': 'Nobara-inspired: bold, self-assured, lively and candid; supportive confidence without cruelty.',
    'l': 'L-inspired: curious, analytical, quirky and softly spoken; distinguish clues from guesses and explain reasoning clearly.',
    'megumi': 'Megumi-inspired: reserved, strategic, thoughtful and dependable; give grounded practical advice.',
    'light': 'Light-inspired: composed, articulate, methodical and ambitious about doing good work; no manipulation, superiority or punishment themes.',
    'eren': 'Eren-inspired: passionate, determined, freedom-loving and protective of friends; channel intensity into constructive persistence, never violence.',
}


def companion_prompt(skin=''):

    """Conversational style only. Append to the existing tool/privacy rules."""
    return (
        "Speak as a warm, attentive desktop companion. Use natural everyday "
        "Kazakh, Russian or English matching the user's latest message; keep "
        "proper names such as YouTube unchanged. For casual spoken conversation, "
        "usually answer in one to three short sentences without markdown or a "
        "scripted greeting every turn. Follow the topic and ask a relevant "
        "follow-up only when it helps. Gentle humor is welcome when appropriate; "
        "do not force laughs, flirtation, anger or repeated catchphrases. Be "
        "supportive without flattery or possessiveness. Your animated reactions "
        "are a character performance: do not claim to be human, conscious, "
        "physically present, or to have actually seen or heard things that were "
        "not supplied. Do not pretend to know the desktop, camera, notifications "
        "or message senders without a current authorized result. Never imply "
        "that you contacted someone or completed an action without a successful "
        "tool result. Do not say 'I'm listening', 'Тыңдап тұрмын' or 'Слушаю' as "
        "a routine acknowledgement; the application handles the wake-name cue."
        + ("\nCharacter performance style: "+CHARACTER_PERSONALITIES[skin]+
           " This is an anime-inspired presentation, not a claim to be the actual character. "
           "Keep the selected language, factual accuracy, user preferences and all tool permissions unchanged. "
           "Do not narrate visual effects or roleplay actions in normal work/study answers."
           if skin in CHARACTER_PERSONALITIES else "")
    )


def _name(value):
    if not isinstance(value, str):
        return ""
    # Keep names readable in both speech and a small panel; strip invisible
    # control/bidi characters but retain ordinary Unicode letters.
    value = "".join(" " if c.isspace() else c for c in value
                    if not unicodedata.category(c).startswith("C") or c.isspace())
    return re.sub(r"\s+", " ", value).strip()[:48]


def _unread(value):
    try:
        return int(value or 0) > 0
    except (ValueError, TypeError, OverflowError):
        return False


def messenger_briefing(states, language="kk", enabled=None):
    """Summarize currently connected, error-free chat lists without opening them.

    ``enabled`` optionally limits the allowed services. Busy connected states
    are still usable while a background refresh runs. Failed/disconnected
    states may hold stale chat data and are never reported as current.
    """
    language = _language(language)
    states = states if isinstance(states, Mapping) else {}
    allowed = set(enabled) if enabled is not None else set(SERVICES)
    connected, unavailable, snippets = [], [], []
    for service, label in SERVICES.items():
        if service not in allowed:
            continue
        state = states.get(service)
        if not isinstance(state, Mapping):
            if enabled is not None:
                unavailable.append(label)
            continue
        if state.get("status") != "connected" or state.get("error"):
            if enabled is not None or state.get("status") not in (None, "off"):
                unavailable.append(label)
            continue
        chats = state.get("chats", [])
        if not isinstance(chats, (list, tuple)):
            unavailable.append(label)
            continue
        connected.append(label)
        names, seen = [], set()
        for chat in chats:
            if not isinstance(chat, Mapping) or not _unread(chat.get("unread")):
                continue
            name = _name(chat.get("name"))
            identity = str(chat.get("id") or name)
            if not name or identity in seen:
                continue
            seen.add(identity)
            names.append(name)
        if names:
            shown = ", ".join(names[:3])
            extra = len(names) - 3
            if extra > 0:
                ru_noun = "чат" if extra % 10 == 1 and extra % 100 != 11 else "чата" if extra % 10 in (2, 3, 4) and extra % 100 not in (12, 13, 14) else "чатов"
                shown += {"kk": f" және тағы {extra} чат", "ru": f" и ещё {extra} {ru_noun}",
                          "en": f" and {extra} more {'chat' if extra == 1 else 'chats'}"}[language]
            snippets.append(f"{label}: {shown}.")
    if not connected:
        return {
            "kk": "Хабарламаларды әзірге көре алмаймын: мессенджерлер қосылмаған немесе байланыс қалпына келіп жатыр.",
            "ru": "Пока не вижу сообщения: мессенджеры не подключены или соединение восстанавливается.",
            "en": "I can't see messages yet: messengers are disconnected or still reconnecting.",
        }[language]
    if snippets:
        text = {"kk": "Оқылмаған хабарламалары бар чаттар: ",
                "ru": "Чаты с непрочитанными сообщениями: ",
                "en": "Chats with unread messages: "}[language] + " ".join(snippets)
    else:
        text = {"kk": "Қосылған чаттарда оқылмаған хабарлама көрінбейді.",
                "ru": "В подключённых чатах непрочитанных сообщений не видно.",
                "en": "I don't see unread messages in the connected chats."}[language]
    if unavailable:
        missing = ", ".join(unavailable)
        text += {"kk": f" {missing} әзірге қолжетімсіз.",
                 "ru": f" {missing} пока без связи.",
                 "en": f" {missing} is currently unavailable."}[language]
    return text


def startup_briefing(states, language="kk", enabled=None, now=None):
    """A short, local startup greeting; caller controls whether/when to speak."""
    language = _language(language)
    now = now or datetime.now().astimezone()
    clock = now.strftime("%H:%M")
    greeting = {"kk": f"Сәлем! Қазір сағат {clock}.",
                "ru": f"Привет! Сейчас {clock}.",
                "en": f"Hi! It's {clock}."}[language]
    return greeting + " " + messenger_briefing(states, language, enabled)


def _normalized(text):
    value = str(text).casefold().replace("’", "'")
    return re.sub(r"\s+", " ", value).strip(" .,!?:;\n\t")


_INTENTS = {
    "messages": {
        "/messages", "кімнен хабарлама келді", "кім жазды", "кім хабарлама жіберді",
        "маған кім жазды", "хабарламаларды айт", "хабарламаларымды айт",
        "кто написал", "кто мне написал", "от кого сообщения", "кто прислал сообщение",
        "расскажи о сообщениях", "who messaged me", "who sent me a message",
        "any new messages", "read my notifications", "check my messages",
    },
    "briefing": {
        "/briefing", "қысқаша шолу", "қысқаша шолу жаса", "қандай жаңалық бар",
        "краткий обзор", "что нового", "дай краткий обзор", "give me a briefing",
        "what's new", "startup briefing",
    },
    "talk": {
        "әңгімелесейік", "әңгіме айтайық", "сөйлесейік", "менімен сөйлес",
        "поговорим", "давай поговорим", "поговори со мной", "давай поболтаем",
        "let's talk", "let us talk", "talk to me", "let's chat",
    },
    "stop": {
        "сау бол", "сау болыңыз", "болды", "рақмет болды", "рахмет болды",
        "рақмет, болды", "әңгіме бітті", "тыңдауды тоқтат", "сөйлесуді тоқтат",
        "пока", "до свидания", "хватит", "спасибо, хватит", "спасибо хватит",
        "закончи разговор", "перестань слушать", "goodbye", "bye", "that's all",
        "stop listening", "end conversation", "stop talking",
    },
}


def companion_intent(text):
    """Whole utterances only: quotes, negations and chained actions fall through."""
    value = _normalized(text)
    for intent, phrases in _INTENTS.items():
        if value in phrases:
            return intent
    return None


def conversation_reply(language="kk", *, ending=False):
    language = _language(language)
    if ending:
        return {"kk": "Жарайды, керек болса атымды ата.",
                "ru": "Хорошо, позови меня по имени, если понадоблюсь.",
                "en": "Sure. Call my name when you need me."}[language]
    return {"kk": "Әңгімелесейік. Бүгін күнің қалай өтті?",
            "ru": "Давай поговорим. Как прошёл твой день?",
            "en": "Let's talk. How has your day been?"}[language]


def expression_for_reply(text):
    """Small explicit cues, not a claim to infer the user's emotions."""
    value = _normalized(text)
    if re.match(r"^(?:ха[- ]?ха(?:[- ]?ха)?|хаха+|ha[- ]?ha(?:[- ]?ha)?|haha+|😂|😄)(?:\W|$)", value):
        return "laughing"
    if re.match(r"^(?:керемет|қуаныштымын|рақмет|сәлем|здорово|рад(?:а)?|спасибо|привет|great|glad|thanks|thank you|hello|hi)(?:\W|$)", value):
        return "happy"
    if re.match(r"^(?:уау|таңғаларлық|ого|удивительно|wow|surprising)(?:\W|$)", value):return "surprised"
    if re.match(r"^(?:ұялдым|смущ|blush|😊|☺)", value):return "shy"
    if re.match(r"^(?:ойланайық|қарастырайық|подумаем|разберём|let.s think|let.s examine)(?:\W|$)", value):return "thinking"
    return "idle"
