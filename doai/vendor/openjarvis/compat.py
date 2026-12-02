"""Kaito-owned compatibility layer, not the full OpenJarvis framework.

The vendored orchestrator owns the turn loop. The host owns inference,
permissions, cancellation and tool dispatch; no upstream shell tools run.
"""
from dataclasses import dataclass, field
from enum import Enum
import re
from typing import Any


class Role(str, Enum):
    SYSTEM = 'system'
    USER = 'user'
    ASSISTANT = 'assistant'
    TOOL = 'tool'


@dataclass
class ToolCall:
    id: str
    name: str
    arguments: str = '{}'


@dataclass
class ToolResult:
    tool_name: str
    content: str
    success: bool = True


@dataclass
class Message:
    role: Role
    content: str = ''
    tool_calls: list = field(default_factory=list)
    tool_call_id: str = ''
    name: str = ''


@dataclass
class AgentContext:
    messages: list = field(default_factory=list)


@dataclass
class AgentResult:
    content: str
    tool_results: list = field(default_factory=list)
    turns: int = 0
    metadata: dict = field(default_factory=dict)


class ToolUsingAgent:
    def __init__(self, engine, model, *, tools=None, max_turns=None, **kwargs):
        self._engine = engine
        self._tools = tools or []
        self._max_turns = max_turns or 10
        self._executor = engine.executor
        self._loop_guard = None

    def _build_messages(self, text, context=None, system_prompt=None):
        rows = [Message(Role.SYSTEM, system_prompt)] if system_prompt else []
        if context:
            rows.extend(context.messages)
        return rows + [Message(Role.USER, text)]

    def _generate(self, messages, **kwargs):
        return self._engine.generate(messages, **kwargs)

    def _emit_turn_start(self, *args, **kwargs):
        self._engine.check_cancelled()

    def _emit_turn_end(self, **kwargs):
        self._engine.check_cancelled()

    def _check_continuation(self, result, messages):
        return result.get('content', '')

    @staticmethod
    def _strip_think_tags(content):
        return re.sub(r'<think>.*?</think>', '', content, flags=re.S).strip()

    def _max_turns_result(self, results, turns):
        return AgentResult('', results, turns, {'max_turns_exceeded': True})


InferenceEngine = BaseTool = EventBus = Any


class SpeechBackend:
    pass


@dataclass
class Segment:
    text: str
    start: float
    end: float
    confidence: float | None = None


@dataclass
class TranscriptionResult:
    text: str
    language: str | None = None
    confidence: float | None = None
    duration_seconds: float = 0.0
    segments: list = field(default_factory=list)
