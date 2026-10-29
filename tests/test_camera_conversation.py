import base64
import time
from unittest.mock import Mock, patch
import pytest
from PySide6.QtCore import QPoint, QRect
from PySide6.QtGui import QImage, QColor, QRegion
from PySide6.QtMultimedia import QVideoFrame


@pytest.fixture
def bridge(qt_app):
    from doai.island import IslandController
    b=IslandController(qt_app,integration=False);b.clock.stop()
    b.pool.waitForDone(5000);qt_app.processEvents()
    b.config.name='Test';b.config.language='en';b.config.always_show_pill=False
    yield b
    b.conversation.stop();b.clone_speech.release();b.pool.waitForDone(5000);qt_app.processEvents()


def fake_frame(camera):
    image=QImage(1280,960,QImage.Format_RGB32);image.fill(QColor('white'))
    camera.requested=True;camera._frame(QVideoFrame(image))


def test_camera_off_until_started_and_frames_expire(bridge,tmp_path):
    camera=bridge.camera
    assert not camera.requested and not camera.latest.isValid()
    with pytest.raises(ValueError,match='camera_wait'):camera.snapshot()
    fake_frame(camera)
    attachment=camera.snapshot()
    image=QImage.fromData(base64.b64decode(attachment['source']['data']))
    assert image.width()==960 and image.height()==720
    camera.frame_time=time.monotonic()-3
    with pytest.raises(ValueError,match='camera_wait'):camera.snapshot()
    camera.stop()
    assert not camera.latest.isValid() and not camera.requested


def test_camera_stops_on_disconnect_and_never_opens_replacement(bridge):
    camera=bridge.camera;fake_frame(camera);camera.selected='missing'
    with patch('doai.services.camera.QMediaDevices.videoInputs',return_value=[]):
        camera._devices_changed()
    assert camera.error=='camera_missing' and not camera.requested


def test_camera_request_uses_local_provider_and_forgets_frame(bridge):
    from doai.services import conversation
    call=bridge.conversation;fake_frame(bridge.camera)
    bridge.config.provider='anthropic';bridge.config.speak_answers=False
    remote=Mock();bridge.provider=remote;jobs=[]
    bridge.run_job=lambda *args:jobs.append(args)
    provider=Mock(last_error_type='');provider.history=[]
    seen=[]
    def reply(text,attachments,*_):
        seen.append(attachments)
        provider.history=[{'role':'user','content':text,'images':['private-frame']},{'role':'assistant','content':'A white rectangle.'}]
        return 'A white rectangle.'
    provider.reply.side_effect=reply
    with patch.object(conversation,'OllamaProvider',return_value=provider):
        call.askFrame('What is visible?')
        work,done=jobs[-1][:2];done(work())
    assert call.answer=='A white rectangle.' and not bridge.busy
    assert seen==[[]]  # The transient attachment list is released after inference.
    assert all('images' not in row for row in call.history)
    remote.reply.assert_not_called()


def test_conversation_does_not_listen_during_tts_and_stop_invalidates_callbacks(bridge):
    from doai.services import conversation
    call=bridge.conversation;jobs=[];timers=[]
    bridge.run_job=lambda *args:jobs.append(args);bridge.speak=Mock();bridge.stop_speech=Mock()
    provider=Mock(last_error_type='');provider.history=[];provider.reply.return_value='Hello'
    with patch('doai.local_voice.available',return_value=True),patch.object(conversation,'OllamaProvider',return_value=provider),patch.object(conversation.QTimer,'singleShot',side_effect=lambda ms,fn:timers.append(fn)):
        call.start();assert bridge.recording and len(jobs)==1
        jobs.pop()[1]('Hello')
        assert not bridge.recording and len(jobs)==1
        work,done=jobs.pop()[:2];done(work())
        assert call.phase=='call_speaking' and not jobs and not bridge.recording
        callback=bridge.speak.call_args.args[1]
        callback(True)
        assert len(timers)==1 and not bridge.recording
        call.stop();timers.pop()()
        assert not bridge.recording and not call.active and not jobs


def test_stop_pending_recognition_discards_text_and_cannot_restart(bridge):
    call=bridge.conversation;jobs=[];bridge.run_job=lambda *args:jobs.append(args)
    with patch('doai.local_voice.available',return_value=True):
        call.start();call.stop();call.start()
    assert len(jobs)==1 and call.pending
    jobs[0][1]('This must not be sent')
    assert not call.pending and not call.active and not bridge.busy
    assert not bridge.messages


def test_recording_stop_button_finishes_capture_instead_of_only_stopping_tts(bridge):
    bridge.recording=True
    bridge.action('voice_stop')
    assert bridge.voice_stop.is_set()


def test_stopping_unused_conversation_does_not_unlock_an_unrelated_chat_job(bridge):
    bridge.busy=True;bridge.recording=True;bridge.stop_speech=Mock()
    bridge.conversation.stop()
    assert bridge.busy and bridge.recording
    bridge.stop_speech.assert_not_called()


def test_mouse_leave_hides_focused_settings_even_while_busy_but_dialog_and_pin_hold(bridge):
    b=bridge;b.window=Mock();b.window.screen().geometry.return_value=QRect(0,0,1920,1080)
    b.window.mapFromGlobal.return_value=QPoint(1000,900);b.window.mask.return_value=QRegion(QRect(0,0,520,310));b.window.width.return_value=560
    b.input_active=b.form_active=True;b.busy=True;b.page='settings';b.level=3;b.away_since=time.monotonic()-2
    with patch('doai.island.QCursor.pos',return_value=QPoint(1000,900)):
        b.tick();assert b.level==0
        for attribute in ('dialog_active','pinned'):
            b.level=3;b.away_since=time.monotonic()-2;setattr(b,attribute,True)
            b.tick();assert b.level==3
            setattr(b,attribute,False)
    b.window=None
