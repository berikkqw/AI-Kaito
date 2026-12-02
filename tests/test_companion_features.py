from threading import Event
from unittest.mock import Mock, patch

import pytest
from PySide6.QtGui import QPixmap, QColor, QImage
from PySide6.QtCore import QByteArray

from test_voice_commands import bridge
from doai import database
from doai.config import Config
from doai.services.agent_chat import chat_prompt
from doai.services.screen_selection import selection_rect, screen_prompt


def test_explicit_memory_command_is_local_without_agent_or_history_leak(bridge):
    b=bridge; jobs=[];b.run_job=lambda *a:jobs.append(a)
    b.provider=Mock();b.provider.history=[];b.speak=Mock()
    b.config.save_history=True
    b.send('Есте сақта: менің атым Берік',spoken=True)
    work,done=jobs.pop(0)[:2];done(work())
    assert database.list_memory()[0]['text']=='менің атым Берік'
    b.provider.reply.assert_not_called()
    assert all(row['local_only'] for row in b.messages[-2:])
    assert database.history()==[]
    assert 'Берік' in b.personal_store.snapshot['memory'][0]['text']
    assert b.speak.call_count==1


def test_shared_text_adapter_prompt_respects_memory_opt_out():
    database.remember_fact('Favorite subject','Robotics')
    config=Config(personality='A concise, calm tutor',share_personal_context=True)
    assert 'Robotics' in chat_prompt(config)
    assert config.personality in chat_prompt(config)
    config.share_personal_context=False
    assert 'Robotics' not in chat_prompt(config)
    assert 'no computer tools' in chat_prompt(config)


def test_routine_denial_stops_remaining_steps_and_never_replays(bridge):
    b=bridge
    routine=b.scenario_store.save(dict(name='Study',steps=[dict(kind='open_url',value='https://example.com'),dict(kind='volume',value=25),dict(kind='timer',value=20)]))
    b.ask=Mock(side_effect=[(True,False),(False,False)])
    b.command_service.execute=Mock(return_value='Website opened')
    result=b.execute_routine(routine,Event(),'en')
    assert 'Remaining steps were not run' in result
    assert b.ask.call_count==2 and b.command_service.execute.call_count==1
    assert 'https://example.com' in b.ask.call_args_list[0].args[0]
    assert '25%' in b.ask.call_args_list[1].args[0]


def test_routine_failure_stops_even_after_approval(bridge):
    b=bridge
    routine=b.scenario_store.save(dict(name='Study',steps=[dict(kind='open_url',value='example.com'),dict(kind='timer',value=20)]))
    b.ask=Mock(return_value=(True,False))
    from doai.i18n import tr
    b.command_service.execute=Mock(return_value=tr('command_failed','en'))
    assert b.execute_routine(routine,Event(),'en')==tr('command_failed','en')
    assert b.ask.call_count==1


def test_agent_style_does_not_change_global_settings_or_other_agent(bridge):
    b=bridge;b.config.personality='Global';b.config.tts_voice='natural';b.config.natural_voice_consent=True
    b.agent_preferences={'ollama':dict(personality='Patient tutor',skin='cat',voice='natural',gender='male')}
    local=b.effective_config('ollama');cloud=b.effective_config('anthropic')
    assert (local.personality,local.natural_voice_gender,local.mascot_skin)==('Patient tutor','male','cat')
    assert cloud.personality==b.config.personality=='Global'
    assert cloud.natural_voice_gender=='female'


@pytest.mark.parametrize('selection',[{'x':float('nan')},{'width':0},{'x':-1},{'width':.001}])
def test_invalid_screen_selections_are_rejected(selection):
    with pytest.raises(ValueError):selection_rect(1000,600,selection)


def test_screen_helper_sends_only_selected_crop_on_explicit_action(bridge):
    import base64
    b=bridge;b.screen_picture=QPixmap(1000,600);b.screen_picture.fill(QColor('white'))
    b.screen_preview='synthetic';b.explain_selection=Mock()
    assert not b.attachments
    b.analyze_screen(dict(x=.1,y=.2,width=.3,height=.4,operation='translate'))
    assert b.screen_picture is None and b.screen_preview==''
    img=QImage.fromData(QByteArray(base64.b64decode(b.attachments[0]['source']['data'])))
    # Scaling preserves the selected crop's 300:240 aspect ratio.
    assert img.width()/img.height()==pytest.approx(300/240,abs=.01)
    assert b.explain_selection.call_args.args[0]==screen_prompt('translate','kk')


def test_capture_requires_confirmation_and_does_not_start_on_page_open(bridge):
    b=bridge;b.confirm=Mock();b.prepare_screen=Mock()
    b.action('screen_help')
    b.prepare_screen.assert_not_called()
    b.action('screen_vision')
    b.confirm.assert_called_once()
    b.prepare_screen.assert_not_called()
