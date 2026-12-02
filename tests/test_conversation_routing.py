"""Local conversation routing with fake providers, never a real microphone."""
from unittest.mock import Mock, patch

import pytest

from test_camera_conversation import bridge
from doai.ai.prompts import system_prompt
from doai.services import conversation


@pytest.mark.parametrize('language,question,expected', [
    ('kk', 'Ғарыш туралы сөйлесейік', 'Kazakh'),
    ('ru', 'Почему небо голубое?', 'Russian'),
    ('en', 'How do I learn to draw?', 'English'),
])
def test_voice_call_keeps_selected_language_through_reply_and_speech(bridge, language, question, expected):
    call = bridge.conversation
    call.active = True
    bridge.config.language = 'ru' if language != 'ru' else 'en'
    bridge.config.speech_language = language
    bridge.config.share_personal_context = False
    jobs = []
    bridge.run_job = lambda *args: jobs.append(args)
    bridge.speak = Mock()
    bridge.command_service.execute_sequence = Mock()
    provider = Mock(last_error_type='')
    provider.history = []
    provider.reply.return_value = 'Answer'
    with patch.object(conversation, 'AppToolCLI', return_value=provider) as factory:
        call.ask(question, call.generation)
        config = factory.call_args.args[1]
        assert config.provider == 'claude_cli'
        assert config.language == language
        assert provider.voice_reply is True
        assert 'selected speech language: ' + expected in system_prompt(config, voice=provider.voice_reply)
        # A preference change while inference runs must not change this turn.
        bridge.config.speech_language = 'en' if language != 'en' else 'kk'
        work, done = jobs.pop()[:2]
        done(work())
    provider.reply.assert_called_once()
    assert provider.reply.call_args.args[0] == question
    bridge.command_service.execute_sequence.assert_not_called()
    assert bridge.speak.call_args.kwargs['language'] == language
    assert bridge.config.language != language


def test_local_call_runs_exact_multiple_commands_without_model_or_camera(bridge):
    call = bridge.conversation
    call.active = True
    bridge.config.language = 'en'
    bridge.config.speech_language = 'kk'
    bridge.camera.requested = True
    bridge.camera.snapshot = Mock(side_effect=AssertionError('No camera frame needed for commands'))
    bridge.speak = Mock()
    bridge.command_service.execute = Mock(return_value='Ашылды.')
    jobs = []
    bridge.run_job = lambda *args: jobs.append(args)
    provider = Mock(last_error_type='')
    provider.history = []
    with patch.object(conversation, 'AppToolCLI', return_value=provider):
        call.ask('ютуб аш, сосын гугл аш', call.generation)
        work, done = jobs.pop()[:2]
        done(work())
    assert [args.args[0].value for args in bridge.command_service.execute.call_args_list] == [
        'https://www.youtube.com/', 'https://www.google.com/']
    assert all(args.args[2] == 'kk' for args in bridge.command_service.execute.call_args_list)
    provider.reply.assert_not_called()
    bridge.camera.snapshot.assert_not_called()


@pytest.mark.parametrize('question', [
    'гугл аш и белгісіз нәрсе жаса',
    'Не открывай ютуб',
    'Как открыть YouTube?',
])
def test_question_or_partly_unknown_sequence_never_executes_partial_fast_action(bridge, question):
    call = bridge.conversation
    bridge.config.speak_answers = False
    bridge.command_service.execute_sequence = Mock()
    jobs = []
    bridge.run_job = lambda *args: jobs.append(args)
    provider = Mock(last_error_type='')
    provider.history = []
    provider.reply.return_value = 'Clarification'
    with patch.object(conversation, 'AppToolCLI', return_value=provider):
        call.ask(question, call.generation)
        work, done = jobs.pop()[:2]
        done(work())
    bridge.command_service.execute_sequence.assert_not_called()
    provider.reply.assert_called_once()


def test_typed_camera_question_does_not_switch_to_voice_language_or_style(bridge):
    call = bridge.conversation
    bridge.config.language = 'en'
    bridge.config.speech_language = 'kk'
    bridge.config.speak_answers = True
    bridge.speak = Mock()
    jobs = []
    bridge.run_job = lambda *args: jobs.append(args)
    provider = Mock(last_error_type='')
    provider.history = []
    provider.reply.return_value = 'A window.'
    with patch.object(conversation, 'AppToolCLI', return_value=provider) as factory:
        call.ask('What is this?', call.generation)
        work, done = jobs.pop()[:2]
        done(work())
    assert factory.call_args.args[1].language == 'en'
    assert provider.voice_reply is False
    assert bridge.speak.call_args.kwargs['language'] == 'en'
