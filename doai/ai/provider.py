from threading import Event
from typing import Protocol, Callable

ToolCall = Callable[[str, dict], object]


class LLMProvider(Protocol):
    def reply(self, message: str, attachments: list[dict], tool_call: ToolCall, cancelled: Event) -> str: ...
    def clear(self) -> None: ...
