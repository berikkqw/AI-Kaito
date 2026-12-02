"""Retired Ollama compatibility boundary. Never starts a process or makes requests.

Kept for historical imports and saved jobs; Ollama is not a runtime dependency.
"""
class LocalError(Exception):pass

def running():return False

def ensure_running(cancelled):
    if cancelled.is_set():raise InterruptedError()
    raise LocalError('ollama_removed')

def request(route,payload,cancelled,timeout=180):
    ensure_running(cancelled)
