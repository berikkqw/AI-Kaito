import json
from threading import Event

import anthropic

from ..config import Config
from ..i18n import tr
from ..tools.registry import TOOLS, PERSONAL_TOOLS
from .prompts import system_prompt
from .provider import ToolCall


class AnthropicProvider:
    def __init__(self, key: str, config: Config, client=None) -> None:
        self.client = client or anthropic.Anthropic(api_key=key, timeout=35, max_retries=0)
        self.config = config
        self.history: list[dict] = []

    def clear(self) -> None:
        self.history.clear()

    def reply(self, message: str, attachments: list[dict], tool_call: ToolCall, cancelled: Event) -> str:
        original = len(self.history)
        content: list[dict] = [{"type": "text", "text": message}]
        content.extend(attachments)
        self.history.append({"role": "user", "content": content})
        try:
            for _ in range(5):
                if cancelled.is_set():
                    raise InterruptedError()
                response = self.client.messages.create(
                    model=self.config.model, max_tokens=2048, system=system_prompt(self.config),
                    messages=self.history, tools=[t.anthropic_schema() for t in TOOLS.values() if self.config.share_personal_context or t.name not in PERSONAL_TOOLS],
                )
                if cancelled.is_set():
                    raise InterruptedError()
                self.history.append({"role": "assistant", "content": [block.model_dump() for block in response.content]})
                calls = [block for block in response.content if block.type == "tool_use"]
                if not calls:
                    return '\n'.join(block.text for block in response.content if block.type == 'text') or tr('no_response', self.config.language)
                results = []
                for block in calls:
                    result = 'user denied' if cancelled.is_set() or (block.name in PERSONAL_TOOLS and not self.config.share_personal_context) else tool_call(block.name, block.input)
                    results.append({'type': 'tool_result', 'tool_use_id': block.id,
                                    'content': json.dumps(result, ensure_ascii=False, default=str),
                                    'is_error': result == 'user denied' or isinstance(result, dict) and 'error' in result})
                self.history.append({'role': 'user', 'content': results})
            text = tr('limit_reached', self.config.language)
            self.history.append({'role': 'assistant', 'content': text})
            return text
        except InterruptedError:
            del self.history[original:]
            return tr('cancelled', self.config.language)
        except Exception as error:
            # Never display or log raw SDK errors: they may echo request content.
            key = 'auth_error' if isinstance(error, anthropic.AuthenticationError) else 'rate_error' if isinstance(error, anthropic.RateLimitError) else 'model_error' if isinstance(error, (anthropic.BadRequestError, anthropic.NotFoundError)) else 'service_error'
            text = tr(key, self.config.language)
            # Complete a pending tool-result turn to keep future history valid.
            if self.history[-1]['role'] == 'user':
                self.history.append({'role': 'assistant', 'content': text})
            else:
                del self.history[original:]
            return text
