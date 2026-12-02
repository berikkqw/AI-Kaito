from threading import Event
from unittest.mock import Mock,patch
from doai.config import Config,save_config,load_config


def test_speech_language_survives_interface_changes(tmp_path):
    path=tmp_path/'config.json'
    save_config(Config(language='ru',speech_language='kk'),path)
    cfg=load_config(path)
    assert cfg.language=='ru' and cfg.speech_language=='kk'
    cfg.speech_language='bad';save_config(cfg,path)
    assert load_config(path).speech_language=='kk'


def test_kazakh_capture_and_ack_do_not_follow_russian_ui(qt_app):
    from doai.island import IslandController
    b=IslandController(qt_app,integration=False);b.clock.stop();b.pool.waitForDone(5000);qt_app.processEvents()
    b.config.voice_enabled=True;b.config.language='ru';b.config.speech_language='kk'
    b.speak=Mock();b.wake_detected('')
    b.speak.assert_called_once()
    assert b.speak.call_args.args[0]=='Тыңдап тұрмын.' and b.speak.call_args.kwargs['language']=='kk'
    jobs=[];b.run_job=lambda *args:jobs.append(args)
    with patch('doai.local_voice.available',return_value=True),patch('doai.services.voice.record_and_transcribe',return_value='музыка қос') as capture:
        b.speak.call_args.args[1](True)
        jobs[0][0]()
        assert capture.call_args.args[0]=='kk'
    b.voice_cancel.set();b.wake_cancel.set();b.clone_speech.release()


def test_failed_ack_still_allows_user_command(qt_app):
    from doai.island import IslandController
    b=IslandController(qt_app,integration=False);b.clock.stop();b.config.voice_enabled=True
    b.speak=Mock();b.start_capture=Mock();b.wake_detected('')
    b.speak.call_args.args[1](False)
    b.start_capture.assert_called_once_with('wake_chat')
    b.pool.waitForDone(5000);qt_app.processEvents()


def test_complete_command_dispatches_during_ack_and_does_not_replay(qt_app):
    from doai.island import IslandController
    b=IslandController(qt_app,integration=False);b.clock.stop();b.config.voice_enabled=True
    b.speak=Mock();b.send=Mock();b.wake_detected('ютуб аш')
    b.send.assert_called_once_with('ютуб аш',spoken=True)
    assert b.speak.call_count==1 and b.speak.call_args.args[0]=='Тыңдап тұрмын.'
    b.wake_paused=True;b.wake_detected('музыка қос')
    assert b.send.call_count==1
    b.pool.waitForDone(5000);qt_app.processEvents()

import pytest
from doai.services.voice_commands import parse_command,Command

@pytest.mark.parametrize('text,command',[
 ('таймер бес минут қой',Command('timer','300')),
 ('бес минутқа таймер қой',Command('timer','300')),
 ('отыз екі секунд таймер қой',Command('timer','32')),
 ('дыбысты елу пайызға қой',Command('volume','50')),
 ('дыбысты жүз пайыз қой',Command('volume','100')),
 ('музыканы қосып берші',Command('music','play')),
 ('ютубты ашып берші',Command('website','https://www.youtube.com/')),
 ('таймер бес минутқа қою керек пе',None),
 ('бес минутқа таймер қойма',None),
 ('жүз бес минут таймер қой',None),
 ('музыканы қоспа',None),
])
def test_natural_kazakh_commands_and_number_words(text,command):
    assert parse_command(text)==command


def test_kazakh_asr_rejects_entire_low_confidence_utterance(monkeypatch):
    import numpy as np
    from doai.services import kazakh_asr
    monkeypatch.setattr(kazakh_asr,'prepare',lambda:object())
    monkeypatch.setattr(kazakh_asr,'model_directory',lambda:'fake-model')
    recognizer=Mock();recognizer.AcceptWaveform.return_value=False
    recognizer.FinalResult.return_value='{"text":"ютуб ашпа","result":[{"conf":0.2},{"conf":0.3}]}'
    with patch.dict(kazakh_asr._recognizers,{'fake-model':recognizer}):
        assert kazakh_asr.transcribe(np.ones(1600,dtype=np.float32)*.02,Event())==''
        recognizer.FinalResult.return_value='{"text":"ютуб ашпа","result":[{"conf":1.0},{"conf":0.95}]}'
        assert kazakh_asr.transcribe(np.ones(1600,dtype=np.float32)*.02,Event())=='ютуб ашпа'
        recognizer.FinalResult.return_value='{"text":"енді ютуб ашпа","result":[{"conf":1.0},{"conf":1.0},{"conf":0.2}]}'
        assert kazakh_asr.transcribe(np.ones(1600,dtype=np.float32)*.02,Event(),strict=True)==''
        assert kazakh_asr.transcribe(np.ones(1600,dtype=np.float32)*.02,Event())=='енді ютуб ашпа'
    cancelled=Event();cancelled.set()
    assert kazakh_asr.transcribe(np.zeros(100),cancelled)==''


def test_common_kazakh_words_cannot_wake_assistant():
    from doai.services.voice import wake_phrase,confirmed_kazakh_command
    for text in ('қайта қос','қайда музыка қой'):
        assert wake_phrase(text,'Kaito') is None
    assert confirmed_kazakh_command('қайда музыка қой','Kaito')=='музыка қой'
    assert confirmed_kazakh_command('қайта ютуб ашпа','Kaito')=='ютуб ашпа'
    assert parse_command(confirmed_kazakh_command('қайта ютуб ашпа','Kaito')) is None


def test_noise_is_not_classified_as_continuous_speech():
    import numpy as np
    from doai.services.speech_activity import SpeechActivity
    gate=SpeechActivity()
    assert gate.model is not None
    noise=np.random.default_rng(10).normal(0,.02,32000).astype(np.float32)
    assert not any(gate(noise[k:k+1600]) for k in range(0,len(noise),1600))


def test_unrecognized_command_shows_retry_instead_of_silent_failure(qt_app):
    from doai.island import IslandController
    b=IslandController(qt_app,integration=False);b.clock.stop();b.pool.waitForDone(5000);qt_app.processEvents()
    b.config.voice_enabled=True;jobs=[];b.run_job=lambda *args:jobs.append(args);b.send=Mock();b.speak_voice_answer=Mock()
    with patch('doai.local_voice.available',return_value=True):b.start_capture('wake_chat')
    jobs[0][1]('')
    b.send.assert_not_called();b.speak_voice_answer.assert_called_once()
    b.voice_cancel.set();b.wake_cancel.set()
