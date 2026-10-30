from dataclasses import dataclass, field
from threading import Event
from typing import Callable, Any

from PySide6.QtCore import QObject, QRunnable, Signal


@dataclass
class Decision:
    description: str
    remember_allowed: bool
    event: Event = field(default_factory=Event)
    allowed: bool = False
    remember: bool = False

    def resolve(self, allowed: bool, remember: bool = False) -> None:
        self.allowed, self.remember = allowed, remember
        self.event.set()


class JobSignals(QObject):
    done = Signal(object)
    failed = Signal(str)
    permission = Signal(object)
    progress = Signal(str)


class Job(QRunnable):
    def __init__(self, function: Callable[[], Any], error_key: str = "service_error") -> None:
        super().__init__()
        self.function = function
        self.error_key = error_key
        self.signals = JobSignals()

    def run(self) -> None:
        try:
            self.signals.done.emit(self.function())
        except ValueError as error:
            key = str(error)
            self.signals.failed.emit(key if key in {"attachment_large", "attachment_error", "voice_clone_sample_length", "voice_clone_sample_silent", "voice_clone_sample_error", "study_no_text", "study_large", "study_encrypted", "study_invalid"} else self.error_key)
        except Exception:
            self.signals.failed.emit(self.error_key)
