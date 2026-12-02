from pathlib import Path
from typing import Callable

from ..permissions import PermissionManager
from .registry import TOOLS
from ..i18n import tr


class ToolDispatcher:
    def __init__(self, manager: PermissionManager, progress: Callable[[str], None], tools=None) -> None:
        self.manager = manager
        self.progress = progress
        self.confirmed_paths: set[str] = set()
        self.calls: list[str] = []
        self.tools = TOOLS if tools is None else tools

    def __call__(self, name: str, args: dict) -> object:
        tool = self.tools.get(name)
        if not tool or not tool.validate(args):
            return {"error": "invalid_tool_arguments"}
        force = name == 'read_clipboard' or (name == "open_file" and str(Path(args["path"]).resolve()) not in self.confirmed_paths)
        description = tool.describe(args, self.manager.config.language)
        if getattr(self.manager.config,'active_agent','') not in ('','anthropic','ollama'):
            identifier=self.manager.config.active_agent
            profiles=self.manager.config.agent_profiles
            label=next((p['name'] for p in profiles if p['id']==identifier),{'claude_cli':'Claude Code','catalog_codex':'ChatGPT · Codex'}.get(identifier,identifier))
            description=description.replace('Anthropic',label)
        elif self.manager.config.provider == 'ollama':
            description = description.replace('Anthropic', tr('local_destination', self.manager.config.language))
        self.progress(name)
        execution_args = dict(args)
        if name in ("search_files","play_music"):
            execution_args["cancelled"] = self.manager.cancelled
        from ..services.action_history import record_action
        result = self.manager.request(name, args, tool.tier, description,
                                      lambda: record_action(name,args,lambda:tool.executor(**execution_args)), force_confirm=force)
        self.calls.append(name)
        if name == "search_files" and isinstance(result, list):
            self.confirmed_paths.update(str(Path(p).resolve()) for p in result)
        if name == "open_file" and result != "user denied" and not isinstance(result, dict):
            self.confirmed_paths.add(str(Path(args["path"]).resolve()))
        return result
