from datetime import datetime

import pytest

from doai.services.companion import (
    companion_intent, companion_prompt, conversation_reply, expression_for_reply,
    messenger_briefing, startup_briefing,
)


def connected(*chats, **extra):
    return dict(status="connected", chats=list(chats), **extra)


def test_briefing_uses_live_chat_names_without_bodies_or_fake_message_counts():
    states = {"telegram": connected(
        dict(id="1", name="Айдана", unread=99, preview="Private preview", messages=["Private body"]),
        dict(id="2", name="Work group", unread=3),
        dict(id="3", name="Read already", unread=0)),
        "instagram": dict(status="login", chats=[dict(name="Stale person", unread=7)])}
    reply = messenger_briefing(states, "kk", ["telegram", "instagram"])
    assert "Айдана" in reply and "Work group" in reply and "Instagram" in reply
    assert all(private not in reply for private in ("Private", "Stale person", "Read already", "99"))
    assert "қолжетімсіз" in reply


def test_error_state_never_reads_stale_messages_as_current():
    result = messenger_briefing({"whatsapp": connected(dict(name="Old", unread=1), error="network")}, "en")
    assert "Old" not in result and "can't see messages" in result


def test_empty_unknown_is_not_claimed_to_be_zero_unread():
    assert "disconnected" in messenger_briefing({}, "en")
    assert "don't see unread" in messenger_briefing({"telegram": connected()}, "en")
    assert "can't see messages" in messenger_briefing({"telegram": dict(status="connected", chats=None)}, "en")


def test_disabled_services_not_disclosed():
    states = {"telegram": connected(dict(name="Private", unread=1)), "whatsapp": connected()}
    assert "Private" not in messenger_briefing(states, "en", ["whatsapp"])


def test_briefing_bounds_names_and_deduplicates_chat_ids():
    chats = [dict(id=str(n), name=f"Person {n}", unread=1) for n in range(6)]
    chats += [dict(id="0", name="Duplicate", unread=5), dict(id="bad", name="Bad count", unread="broken")]
    result = messenger_briefing({"telegram": connected(*chats)}, "en")
    assert "Person 0, Person 1, Person 2 and 3 more chats" in result
    assert "Duplicate" not in result and "Bad count" not in result and "Person 5" not in result
    result = messenger_briefing({"telegram": connected(dict(id="1", name="A\u202e\nB", unread=1))}, "en")
    assert "A B" in result and "\u202e" not in result


@pytest.mark.parametrize("language,word", [("kk", "Сәлем"), ("ru", "Привет"), ("en", "Hi")])
def test_startup_local_time_and_language(language, word):
    result = startup_briefing({}, language, now=datetime(2026, 10, 30, 9, 5))
    assert word in result and "09:05" in result
    assert "messages" not in conversation_reply("kk")


@pytest.mark.parametrize("utterance,intent", [
    ("Кімнен хабарлама келді?", "messages"), ("Who messaged me?", "messages"),
    ("кто мне написал", "messages"), ("Әңгімелесейік", "talk"),
    ("Давай поговорим", "talk"), ("Let’s talk!", "talk"),
    ("Рақмет, болды", "stop"), ("stop listening", "stop"),
    ("краткий обзор", "briefing"),
])
def test_explicit_intents(utterance, intent):
    assert companion_intent(utterance) == intent


@pytest.mark.parametrize("utterance", [
    "stop music", "пока музыка играет", "не заканчивай разговор", "don't stop listening",
    'what does "stop listening" mean', "кто написал и открой браузер", "сөйлесуді тоқтатпа",
    "how do I check my messages", "let's talk about how to stop listening",
])
def test_other_requests_not_intercepted(utterance):
    assert companion_intent(utterance) is None


def test_expressions_only_match_explicit_reply_opening():
    assert expression_for_reply("Ха-ха, күлкілі екен!") == "laughing"
    assert expression_for_reply("Haha! Nice one.") == "laughing"
    assert expression_for_reply("Рақмет, көмектесуге қуаныштымын.") == "happy"
    assert expression_for_reply("You wrote haha, but that sounds upsetting.") == "idle"
    assert expression_for_reply("I'm sorry to hear that.") == "idle"


def test_style_prompt_has_no_local_data():
    prompt = companion_prompt()
    assert "without a current authorized result" in prompt
    assert "application handles the wake-name cue" in prompt
    assert "WhatsApp" not in prompt


def test_character_personalities_are_distinct_and_keep_tool_boundaries():
    from doai.services.companion import CHARACTER_PERSONALITIES
    from doai.services.skin_catalog import ANIME_SKINS
    assert set(CHARACTER_PERSONALITIES)==set(ANIME_SKINS)
    assert len(set(CHARACTER_PERSONALITIES.values()))==14
    for skin in ANIME_SKINS:
        prompt=companion_prompt(skin)
        assert CHARACTER_PERSONALITIES[skin] in prompt
        assert "all tool permissions unchanged" in prompt
        assert "successful tool result" in prompt
    assert "Character performance style" not in companion_prompt('unknown')
