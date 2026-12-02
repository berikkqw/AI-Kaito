"""Exercise Win32 input only against a temporary editor owned by this check."""
import os
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / '.deps'), str(ROOT)]
OUTPUT = ROOT / 'artifacts' / 'native-input-result.txt'
TITLE = 'Do AI isolated input check'

if '--child' in sys.argv:
    from PySide6.QtWidgets import QApplication, QPlainTextEdit
    from PySide6.QtCore import QTimer
    app = QApplication([])
    editor = QPlainTextEdit()
    editor.setWindowTitle(TITLE)
    editor.resize(500, 300)
    editor.show()
    editor.activateWindow()
    editor.setFocus()
    import ctypes
    QTimer.singleShot(250, lambda: ctypes.windll.user32.AllowSetForegroundWindow(os.getppid()))
    app.aboutToQuit.connect(lambda: OUTPUT.write_text(editor.toPlainText(), encoding='utf-8'))
    QTimer.singleShot(15000, app.quit)
    sys.exit(app.exec())

from doai import platform_win
process = subprocess.Popen([sys.executable, str(Path(__file__).resolve()), '--child'], creationflags=subprocess.CREATE_NO_WINDOW)
try:
    deadline = time.monotonic() + 8
    while time.monotonic() < deadline:
        windows = [item for item in platform_win.list_windows() if item['title'] == TITLE and item['window_id'].endswith(':' + str(process.pid))]
        if windows:
            break
        time.sleep(0.1)
    else:
        raise RuntimeError('Test editor did not appear')
    target = dict(window_id=windows[0]['window_id'], title=TITLE)
    time.sleep(0.5)
    platform_win.control_window(**target, action='focus')
    platform_win.type_text(**target, text='Do AI қазақша 🙂')
    time.sleep(0.3)
    platform_win.press_shortcut(**target, shortcut='Ctrl+A')
    platform_win.type_text(**target, text='Verified қазақша 🙂')
    time.sleep(0.3)
    platform_win.mouse_action(**target, x='200', y='200', action='move')
    platform_win.control_window(**target, action='minimize')
    platform_win.control_window(**target, action='close')
    process.wait(timeout=8)
    assert OUTPUT.read_text(encoding='utf-8') == 'Verified қазақша 🙂'
    print('Native window focus, Unicode typing, shortcut, cursor and close checks passed.')
finally:
    if process.poll() is None:
        process.terminate()
        process.wait(timeout=5)
