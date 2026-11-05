import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")


@pytest.fixture(autouse=True)
def isolate_data(monkeypatch, tmp_path):
    monkeypatch.setenv("DOAI_DATA_DIR", str(tmp_path / "DoAI"))
    # Unit tests must never open the computer's render-audio capture device.
    from doai.services.playback_filter import PlaybackFilter
    monkeypatch.setattr(PlaybackFilter, '__enter__', lambda self:self)


@pytest.fixture(scope="session")
def qt_app():
    from PySide6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])
    app.setQuitOnLastWindowClosed(False)
    yield app


@pytest.fixture
def window(qt_app):
    from doai.app import Window
    result = Window(qt_app, integration=False)
    result.show()
    qt_app.processEvents()
    yield result
    result.cancelled.set()
    if result.pending:
        result.pending.resolve(False)
    result.pool.waitForDone(3000)
    qt_app.removeEventFilter(result)
    result.closing = True
    result.close()
    result.deleteLater()
    qt_app.processEvents()
