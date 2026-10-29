import os
from pathlib import Path
import subprocess
import sys


def test_smoke_mode_exits_instead_of_docking(tmp_path):
    root = Path(__file__).resolve().parents[1]
    environment = dict(os.environ, DOAI_DATA_DIR=str(tmp_path / 'smoke'), QT_QPA_PLATFORM='offscreen')
    # Reuse the development dependency directory without relying on global Python.
    bootstrap = "import sys; sys.path.insert(0,'.deps'); from doai.app import main; raise SystemExit(main())"
    result = subprocess.run([sys.executable, '-c', bootstrap, '--smoke-test'], cwd=root, env=environment, capture_output=True, timeout=20)
    assert result.returncode == 0, result.stderr.decode(errors='replace')
    assert not (tmp_path / 'smoke' / 'config.json').exists()


def test_config_save_retries_temporary_windows_file_lock(tmp_path, monkeypatch):
    from doai.config import Config, save_config, load_config
    original = Path.replace
    attempts = []
    def locked_once(source, destination):
        attempts.append(source)
        if len(attempts) == 1:
            raise PermissionError('temporary sharing violation')
        return original(source, destination)
    monkeypatch.setattr(Path, 'replace', locked_once)
    path = tmp_path / 'config.json'
    save_config(Config(camera_docked=True), path)
    assert len(attempts) == 2
    assert load_config(path).camera_docked
