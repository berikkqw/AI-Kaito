import pytest
from doai.services.barge_in import is_stop_request
@pytest.mark.parametrize('text',['Тоқта!','Замолчи.','Кайто, тоқта'])
def test_stop(text):assert is_stop_request(text)
@pytest.mark.parametrize('text',['сәлем','Кайто жүктеулер аш','не говори замолчи','тоқтама','почему он сказал замолчи'])
def test_keep_speaking(text):assert not is_stop_request(text)


def test_ordinary_speech_does_not_stop_monitor(qt_app, monkeypatch):
    from threading import Event
    from doai.services.barge_in import BargeInMonitor
    monitor=BargeInMonitor();monitor.active=True
    cancelled=Event();calls=[]
    def listen(token, language, cancellation):
        calls.append(token)
        if len(calls)==2:cancellation.set()
    monkeypatch.setattr(monitor,'_listen',listen)
    monitor._run(monitor.generation,'kk',cancelled)
    assert len(calls)==2
