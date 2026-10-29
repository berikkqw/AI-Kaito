from unittest.mock import Mock,patch
from PySide6.QtCore import QObject,Signal
from doai.services.timer import TimerService
from doai.services.items import ItemStore
from doai.services.clipboard import ClipboardService


def test_timer_pause_resume_and_exact_expiry():
    now=[0.]
    timer=TimerService(lambda:now[0]);timer.start('countdown',10)
    now[0]=4;timer.pause();now[0]=40
    assert timer.snapshot()['seconds']==6
    timer.resume();now[0]=45.8
    assert not timer.tick()
    now[0]=46
    assert timer.tick() and not timer.running
    assert not timer.tick()


def test_pomodoro_moves_to_break_then_focus():
    now=[0]
    timer=TimerService(lambda:now[0]);timer.start('pomodoro')
    now[0]=1500;assert timer.tick() and timer.phase=='break_time'
    now[0]=1800;assert timer.tick() and timer.phase=='work'


def test_clipboard_limit_preserves_pins(tmp_path):
    store=ItemStore(tmp_path/'items.sqlite')
    pinned=store.put('clipboard',dict(text='keep',pinned=True),50)
    for i in range(60):store.put('clipboard',dict(text=str(i),pinned=False),50)
    rows=store.rows('clipboard')
    assert len(rows)==50
    assert any(r['id']==pinned['id'] for r in rows)
    store.clear('clipboard');assert store.rows('clipboard')==[]


def test_clipboard_disabled_and_excluded_items_are_never_read(qt_app,tmp_path):
    class Clipboard(QObject):
        dataChanged=Signal()
        mimeData=Mock()
    clipboard=Clipboard()
    enabled=[False]
    service=ClipboardService(clipboard,tmp_path,lambda:enabled[0])
    service.capture();clipboard.mimeData.assert_not_called()
    enabled[0]=True
    with patch('doai.services.clipboard.platform_win.clipboard_excluded',return_value=True):
        service.capture()
    clipboard.mimeData.assert_not_called()
