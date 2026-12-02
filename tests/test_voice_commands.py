from threading import Event,Thread
from unittest.mock import Mock,patch
import time
import pytest
from PySide6.QtTest import QTest
from PySide6.QtCore import QPoint,QRect
from PySide6.QtGui import QRegion
from doai.services.voice_commands import parse_command,Command
from doai.services.voice import wake_phrase


@pytest.mark.parametrize('text,kind,value',[
    ('YouTube аш','website','https://www.youtube.com/'),
    ('Открой ютуб','website','https://www.youtube.com/'),
    ('Open YouTube please','website','https://www.youtube.com/'),
    ('google.com аш','website','https://google.com'),
    ('open https://example.com/Case','website','https://example.com/Case'),
    ('калькулятор аш','application','calculator'),
    ('открой блокнот','application','notepad'),
    ('музыка қой','music','play'),('включи музыку','music','play'),
    ('музыканы тоқтат','music','stop'),('next track','music','next'),
    ('громкость 50','volume','50'),('дыбысты 20 пайыз қой','volume','20'),
    ('таймер 5 минут','timer','300'),('30 секунд таймер қой','timer','30'),
    ('play My Song','track','My Song')])
def test_direct_commands_in_three_languages(text,kind,value):
    assert parse_command(text)==Command(kind,value)


@pytest.mark.parametrize('text',[
    'Как открыть YouTube?', 'ютуб ашпа', 'не открывай ютуб', 'Don’t open YouTube',
    'open YouTube and delete a file', 'open calc; shutdown', 'open file:///C:/Windows',
    'open https://user:password@example.com', 'volume 200', 'таймер 999999 минут',
    'open powershell', 'open cmd', 'delete my documents', 'open "youtube"'])
def test_ambiguous_destructive_or_shell_text_never_uses_fast_path(text):
    assert parse_command(text) is None


@pytest.mark.parametrize('phrase,expected',[
    ('Kaito, open YouTube','open YouTube'),('Кайто, открой ютуб','открой ютуб'),
    ('Қайто музыка қой','музыка қой'),('Кайто!',''),
    ('Кайтос открой ютуб',None),('Открой ютуб Кайто',None),('қайта қос',None)])
def test_wake_aliases_preserve_exact_name_boundary(phrase,expected):
    assert wake_phrase(phrase,'Kaito')==expected


@pytest.fixture
def bridge(qt_app):
    from doai.island import IslandController
    b=IslandController(qt_app,integration=False);b.clock.stop();b.pool.waitForDone(5000);qt_app.processEvents()
    b.config.name='Kaito';b.config.language='kk';b.config.voice_enabled=True
    yield b
    b.conversation.stop();b.cancelled.set();b.voice_cancel.set();b.wake_cancel.set()
    b.clone_speech.release();b.pool.waitForDone(5000);qt_app.processEvents()


def test_wake_turn_opens_youtube_once_and_speaks_without_llm_or_speak_setting(bridge):
    b=bridge;jobs=[];b.run_job=lambda *args:jobs.append(args);b.speak=Mock();b.config.speak_answers=False
    b.provider=Mock(last_error_type='rate_error');b.provider.history=[]
    b.wake_detected('ютуб аш')
    assert b.speak.call_count==1 and b.speak.call_args.args[0]=='Тыңдап тұрмын.'
    ack_done=b.speak.call_args.args[1]
    assert len(jobs)==1
    with patch('doai.platform_win.open_website',return_value='Opened') as opened:
        worker,done=jobs.pop(0)[:2];done(worker())
    opened.assert_called_once_with('https://www.youtube.com/')
    b.provider.reply.assert_not_called()
    assert b.speak.call_count==1
    ack_done(True)
    assert 'ашылды' in b.speak.call_args.args[0]
    assert b.provider.history[-1]['role']=='assistant'


def test_cancelled_direct_command_does_not_launch_or_start_speech(bridge):
    b=bridge;jobs=[];b.run_job=lambda *args:jobs.append(args);b.speak=Mock()
    b.send('open YouTube',spoken=True);b.cancelled.set()
    with patch('doai.platform_win.open_website') as opened:
        work,done=jobs[0][:2];done(work())
    opened.assert_not_called();b.speak.assert_not_called()


def test_disabling_and_reenabling_wake_discards_old_acknowledgement(bridge):
    b=bridge;b.speak=Mock();b.send=Mock();b.run_job=Mock();b.config.wake_word_enabled=True
    b.wake_detected('');ready=b.speak.call_args.args[1];b.start_capture=Mock()
    b.action('wake_toggle');b.action('wake_toggle');ready(True)
    b.send.assert_not_called()
    b.start_capture.assert_not_called()
    assert b.config.wake_word_enabled and not b.wake_paused


def test_voice_question_is_spoken_when_checkbox_is_off(bridge):
    b=bridge;b.config.speech_language='en';b.config.speak_answers=False;b.speak=Mock();jobs=[];b.run_job=lambda *args:jobs.append(args)
    b.provider=Mock(last_error_type='',supports_stream=False);b.provider.reply.return_value='The answer is four.'
    b.send('What is two plus two?',spoken=True)
    work,done=jobs.pop(0)[:2];done(work())
    b.provider.reply.assert_called_once();assert b.speak.call_args.args[0]=='The answer is four.'
    assert b.speak.call_args.kwargs['language']=='en'


def test_music_does_not_claim_playback_until_player_reports_playing(bridge,qt_app):
    b=bridge;b.play_music=Mock();state={'playing':False,'error':'','title':'Test song'}
    b.music_player=Mock();b.music_player.row={};b.music_player.state=state
    result=[];cancel=Event()
    thread=Thread(target=lambda:result.append(b.command_service.execute(Command('music','play'),cancel)));thread.start()
    QTest.qWait(150);assert not result
    state['playing']=True
    deadline=time.monotonic()+2
    while thread.is_alive() and time.monotonic()<deadline:QTest.qWait(30)
    thread.join(1);assert result and 'Test song' in result[0]
    b.play_music.assert_called_once()


def test_native_music_cancel_invalidates_late_resolve(bridge,qt_app):
    b=bridge;b.play_music=Mock();b.music_player=Mock();b.music_player.row={};b.music_player.state={'playing':False,'error':'','title':''}
    errors=[];cancel=Event()
    def work():
        try:b.command_service.execute(Command('music','play'),cancel)
        except InterruptedError:errors.append('cancelled')
    thread=Thread(target=work);thread.start();deadline=time.monotonic()+2
    while not b.play_music.called and time.monotonic()<deadline:QTest.qWait(30)
    assert b.play_music.called
    original=b.music_request;cancel.set();QTest.qWait(250);thread.join(1)
    assert errors==['cancelled'] and b.music_request==original+1
    b.music_player.command.assert_called_with('stop')


def test_desktop_tools_available_but_force_fresh_confirmation(bridge):
    from doai.permissions import PermissionManager,Tier
    from doai.tools.dispatcher import ToolDispatcher
    names=('list_windows','control_window','type_text','press_shortcut','mouse_action','recycle_file')
    assert all(bridge.tools[n].tier==Tier.CRITICAL for n in names)
    bridge.config.allowed_tools=list(names)
    ask=Mock(return_value=(False,False));manager=PermissionManager(bridge.config,ask,Event())
    with patch('doai.platform_win.list_windows') as execute:
        assert ToolDispatcher(manager,lambda _:None,bridge.tools)('list_windows',{})=='user denied'
    execute.assert_not_called();assert ask.call_args.args[2] is False


def test_old_always_show_preference_no_longer_prevents_pointer_hide(bridge):
    b=bridge;b.window=Mock();b.window.screen().geometry.return_value=QRect(0,0,1920,1080)
    b.window.mapFromGlobal.return_value=QPoint(900,900);b.window.width.return_value=560
    b.window.mask.return_value=QRegion(QRect(0,0,520,310));b.config.always_show_pill=True
    b.level=3;b.tab='chat';b.page='settings';b.form_active=True;b.away_since=time.monotonic()-1
    with patch('doai.island.QCursor.pos',return_value=QPoint(900,900)):b.tick()
    assert b.level==0
    b.window=None


def test_wake_sensor_indicator_updates_even_when_panel_is_hidden(bridge):
    from PySide6.QtTest import QSignalSpy
    b=bridge;b.level=0;b.run_job=Mock();spy=QSignalSpy(b.changed)
    with patch('doai.local_voice.available',return_value=True):b.start_wake();b.start_wake()
    assert b.state['wakeListening'] and spy.count()==1 and b.run_job.call_count==2
    b.wake_cancel.set()


def test_pointer_can_reopen_hidden_panel_before_mask_expansion(bridge):
    b=bridge;b.window=Mock();b.window.screen().geometry.return_value=QRect(0,0,1920,1080)
    b.window.mapFromGlobal.return_value=QPoint(330,8);b.window.width.return_value=560
    b.window.mask.return_value=QRegion(QRect(257,0,46,30))
    b.level=0;b.page='';b.away_since=time.monotonic()-3
    with patch('doai.island.QCursor.pos',return_value=QPoint(1010,8)):
        b.tick();b.tick()
    assert b.level==1 and b.away_since is None
    b.window=None


def test_saved_audio_decodes_with_current_pyav(tmp_path):
    import wave,numpy as np
    from doai.local_voice import decode_local_audio
    file=tmp_path/'test.wav'
    with wave.open(str(file),'wb') as f:
        f.setnchannels(1);f.setsampwidth(2);f.setframerate(16000);f.writeframes(np.full(1600,4096,dtype='<i2').tobytes())
    samples=decode_local_audio(file,Event())
    assert len(samples)==1600 and samples.dtype==np.float32
    assert abs(float(samples.mean())-.125)<.001


def test_grok_web_opens_explicit_site_without_changing_chat_provider(bridge):
    b=bridge;active=b.config.active_agent;b.run_job=lambda work,done,*args,**kwargs:done(work())
    row=next(r for r in b.agent_cards() if r['id']=='grok_web')
    assert row['web'] and row['kind']=='launcher'
    with patch('doai.platform_win.open_website') as opened:
        b.action('launch_agent','{"id":"grok_web"}')
    opened.assert_called_once_with('https://grok.com/')
    assert b.config.active_agent==active
