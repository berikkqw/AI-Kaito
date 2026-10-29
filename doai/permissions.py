from dataclasses import dataclass
from enum import Enum
from threading import Event
from typing import Callable

from .config import Config, save_config
from .storage import audit


class Tier(str, Enum):
    SAFE = "safe"
    CONFIRM = "confirm"
    CRITICAL = "critical"


@dataclass
class PermissionManager:
    config: Config
    ask: Callable[[str, dict, bool], tuple[bool, bool]]
    cancelled: Event | None = None

    def request(self, name: str, args: dict, tier: Tier, description: str, executor: Callable[[], object], *, force_confirm: bool = False) -> object:
        if self.is_cancelled():
            return "user denied"
        force_confirm = force_confirm or tier == Tier.CRITICAL
        if force_confirm or (tier == Tier.CONFIRM and name not in self.config.allowed_tools):
            allowed, remember = self.ask(description, args, not force_confirm)
            if not allowed or self.is_cancelled():
                return "user denied"
            if remember and not force_confirm:
                if name not in self.config.allowed_tools:
                    self.config.allowed_tools.append(name)
                save_config(self.config)
        if self.is_cancelled():
            return "user denied"
        audit(name, args, {"status": "started"})
        try:
            result = executor()
            audit(name, args, result)
            return result
        except Exception:
            result = {"error": "tool_failed"}
            audit(name, args, result)
            return result

    def is_cancelled(self) -> bool:
        return self.cancelled is not None and self.cancelled.is_set()
