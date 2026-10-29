from ..i18n import tr
from threading import Event
from .provider import ToolCall


class DemoProvider:
    def __init__(self, language: str) -> None:
        self.language = language

    def reply(self, message: str, attachments: list[dict], tool_call: ToolCall, cancelled: Event) -> str:
        language = "kk" if any(c in message.lower() for c in "әғқңөұүһі") else "ru" if any("а" <= c.lower() <= "я" for c in message) else "en"
        return tr("demo_answer", language) + '\n\n' + tr('offline_help', language)

    def clear(self) -> None:
        pass
