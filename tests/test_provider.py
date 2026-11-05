from threading import Event
from types import SimpleNamespace
from unittest.mock import Mock

from doai.ai.anthropic_provider import AnthropicProvider
from doai.config import Config


class Block:
    def __init__(self, **values):
        self.__dict__.update(values)

    def model_dump(self):
        return self.__dict__


def test_denial_is_returned_to_model_and_context_kept():
    tool = Block(type="tool_use", id="tool1", name="open_application", input={"app_name": "notepad"})
    answer = Block(type="text", text="Understood.")
    create = Mock(side_effect=[SimpleNamespace(content=[tool]), SimpleNamespace(content=[answer])])
    provider = AnthropicProvider("test", Config(name="Test assistant"), SimpleNamespace(messages=SimpleNamespace(create=create)))
    execute = Mock(return_value="user denied")
    assert provider.reply("Open Notepad", [], execute, Event()) == "Understood."
    assert provider.history[2]["content"][0]["content"] == '"user denied"'
    assert provider.history[2]["content"][0]["is_error"] is True
    provider.clear()
    assert provider.history == []


def test_tool_loop_is_bounded():
    tool = Block(type="tool_use", id="tool1", name="list_notes", input={})
    create = Mock(return_value=SimpleNamespace(content=[tool]))
    provider = AnthropicProvider("test", Config(), SimpleNamespace(messages=SimpleNamespace(create=create)))
    execute = Mock(return_value=[])
    provider.reply("List notes", [], execute, Event())
    assert create.call_count == execute.call_count == 5


def test_service_error_does_not_expose_raw_exception():
    create = Mock(side_effect=RuntimeError("secret-value"))
    provider = AnthropicProvider("test", Config(), SimpleNamespace(messages=SimpleNamespace(create=create)))
    assert "secret-value" not in provider.reply("Hello", [], Mock(), Event())
    assert provider.history[-1]["role"] == "assistant"
