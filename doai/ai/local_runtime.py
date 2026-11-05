"""Loopback-only Ollama runtime. No API keys, cloud endpoints or automatic downloads."""
import http.client
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
from threading import Event, Thread
from time import monotonic


class LocalError(Exception):
    pass


def request(route, payload, cancelled, timeout=180):
    connection = http.client.HTTPConnection('127.0.0.1', 11434, timeout=timeout)
    finished = Event()
    def watch():
        while not finished.wait(0.1):
            if cancelled.is_set():
                sock = connection.sock
                if sock:
                    try:
                        sock.shutdown(socket.SHUT_RDWR)
                    except OSError:
                        pass
                return
    monitor = Thread(target=watch, daemon=True)
    monitor.start()
    try:
        if cancelled.is_set():
            raise InterruptedError()
        connection.request('POST', '/api/' + route, json.dumps(payload).encode('utf-8'), {'Content-Type': 'application/json'})
        response = connection.getresponse()
        if response.status == 404:
            raise LocalError('local_model_missing')
        if response.status != 200:
            raise LocalError('local_error')
        if route != 'chat':
            return json.loads(response.read(8 * 1024 * 1024))
        message = {'role': 'assistant', 'content': '', 'tool_calls': []}
        total = 0
        while True:
            line = response.readline(2 * 1024 * 1024)
            if cancelled.is_set():
                raise InterruptedError()
            if not line:
                raise LocalError('local_error')
            total += len(line)
            if total > 8 * 1024 * 1024:
                raise LocalError('local_error')
            item = json.loads(line)
            if item.get('error'):
                raise LocalError('local_error')
            chunk = item.get('message', {})
            message['content'] += chunk.get('content', '')
            message['tool_calls'].extend(chunk.get('tool_calls') or [])
            if item.get('done'):
                return message
    except (OSError, ValueError, http.client.HTTPException):
        if cancelled.is_set():
            raise InterruptedError()
        raise LocalError('local_error') from None
    finally:
        finished.set()
        connection.close()
        monitor.join(0.3)


def running():
    connection = http.client.HTTPConnection('127.0.0.1', 11434, timeout=1)
    try:
        connection.request('GET', '/api/version')
        return connection.getresponse().status == 200
    except (OSError, http.client.HTTPException):
        return False
    finally:
        connection.close()


def ensure_running(cancelled):
    if running():
        return
    binary = shutil.which('ollama')
    installed = Path(os.getenv('LOCALAPPDATA', '')) / 'Programs/Ollama/ollama.exe'
    if not binary and installed.is_file():
        binary = str(installed)
    if not binary:
        raise LocalError('local_not_installed')
    environment = os.environ.copy()
    environment.update(OLLAMA_HOST='127.0.0.1:11434', OLLAMA_NO_CLOUD='1', OLLAMA_MAX_LOADED_MODELS='1', OLLAMA_NUM_PARALLEL='1')
    subprocess.Popen([binary, 'serve'], env=environment, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                     creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    # On a cold Windows login the local server can take longer than 12 seconds.
    # This polling runs in the inference worker, never on the GUI thread.
    deadline = monotonic() + 45
    while monotonic() < deadline:
        if cancelled.wait(0.2):
            raise InterruptedError()
        if running():
            return
    raise LocalError('local_unavailable')
