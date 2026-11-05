from threading import Event
import re
from .platform_win import recognize_speech


def wake_command(text: str, name: str) -> str | None:
    """Only the chosen name at the start wakes the bar; ambient mentions do not."""
    match = re.match(r'^\s*' + re.escape(name.strip()) + r'(?:\s*[,!:]\s*|\s+|$)(.*)$', text, re.I | re.S)
    return match.group(1).strip() if match else None

def wait_for_wake(name: str, language: str, cancelled: Event) -> str | None:
    while not cancelled.is_set():
        text = recognize_speech(language, cancelled)
        command = wake_command(text, name)
        if command is not None and not cancelled.is_set():
            return command
    return None
