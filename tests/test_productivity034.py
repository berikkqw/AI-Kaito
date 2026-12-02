import json
from pathlib import Path
from threading import Event
from unittest.mock import Mock,patch
import pytest
from PySide6.QtCore import QUrl
from test_voice_commands import bridge
from doai import database
from doai.services.study import parse_cards,search_documents,learning_prompt
from doai.services.scenarios import normalize_step,normalize_routine,commands_for
from doai.services.personal import daily_review


def test_cards_fenced_json_and_validation():
    assert parse_cards('```json\n[{"question":" Q ","answer":" A "}]\n```')==[dict(question='Q',answer='A')]
    for raw in ('{}','[]','[{"question":"Q"}]','[{"question":1,"answer":"A"}]','not json'):
        with pytest.raises(ValueError):parse_cards(raw)


def test_local_search_sources_skips_hidden_and_damaged_documents(tmp_path):
    (tmp_path/'lesson.txt').write_text('First paragraph\n\nҚазақша атом құрылысы.','utf-8')
    (tmp_path/'bad.pdf').write_text('broken','utf-8')
    (tmp_path/'.hidden.md').write_text('атом private','utf-8')
    report=search_documents(tmp_path,'атом')
    assert len(report['results'])==1 and report['skipped']==1
    row=report['results'][0]
    assert row['label']=='§ 2' and row['name']=='lesson.txt' and Path(row['path']).is_absolute()
    assert 'атом' in row['snippet']
    cancel=Event();cancel.set()
    with pytest.raises(InterruptedError):search_documents(tmp_path,'атом',cancel)


def test_topic_and_draft_prompts_are_readonly_and_do_not_invent_sources():
    doc=dict(name='Physics',topic=True,parts=[dict(label='topic',text='Physics')])
    prompt=learning_prompt(doc,'explain','','kk')
    assert 'general knowledge' in prompt and 'Reply in Kazakh' in prompt and 'No computer actions' in prompt
    draft=learning_prompt(doc,'draft','Tone: formal','ru')
    assert 'Do not add citations' in draft and 'Never claim it has been sent' in draft


@pytest.mark.parametrize('kind,value',[('application','powershell'),('application','cmd'),('document','relative.txt'),('document','C:/bad.exe'),('document','C:/bad.lnk'),('document','C:/bad.ps1')])
def test_routine_rejects_executables_and_shells(kind,value):
    with pytest.raises(ValueError):normalize_step(dict(kind=kind,value=value))


def test_routine_new_steps_still_need_individual_approval(bridge,tmp_path):
    b=bridge;doc=tmp_path/'notes.txt';doc.write_text('notes')
    row=normalize_routine(dict(name='Work',trigger='begin work',steps=[dict(kind='application',value='notepad'),dict(kind='document',value=str(doc))]))
    assert [c.kind for c in commands_for(row)]==['application','document']
    b.ask=Mock(side_effect=[(True,False),(False,False)]);b.command_service.execute=Mock(return_value='Opened')
    b.execute_routine(row,Event(),'en')
    assert b.ask.call_count==2 and b.command_service.execute.call_count==1
    assert str(doc) in b.ask.call_args.args[0]


def test_daily_review_completion_reopen_and_no_duplicates():
    task=database.create_task('Lesson');database.create_task('Homework')
    database.update_task(task['id'],status='done')
    database.update_task(task['id'],status='done')
    assert len(database.completed_today())==1
    report=daily_review('en');assert 'Completed today: 1' in report and 'Remaining tasks: 1' in report
    database.update_task(task['id'],status='todo');assert database.completed_today()==[]
    database.update_task(task['id'],status='done');assert len(database.completed_today())==1
    with database.connect() as db:db.execute("UPDATE task_events SET happened_at='2000-01-01T00:00:00+00:00'")
    assert database.completed_today()==[]


def test_topic_cards_and_draft_apply_without_sending(bridge):
    b=bridge;b.config.active_agent='ollama';jobs=[];b.run_job=lambda *args:jobs.append(args)
    provider=Mock(last_error_type='');provider.reply.return_value='A lesson';b.readonly_provider=Mock(return_value=provider)
    b.study_topic('Atoms');work,done=jobs.pop(0)[:2];done(work())
    assert b.page=='study' and b.study_state['answer']=='A lesson'
    provider.reply.return_value='[{"question":"Q","answer":"A"}]'
    b.study_run(dict(operation='cards'));work,done=jobs.pop(0)[:2];done(work())
    assert b.study_state['cards']==[dict(question='Q',answer='A')]
    state=b.messengers.states['whatsapp'];state.update(chat='test',title='Friend',messages=[dict(text='Old',mine=False),dict(text='Latest incoming',mine=False),dict(text='My message',mine=True)])
    provider.reply.return_value='Thank you!';b.messengers.send=Mock()
    b.reply_draft(dict(service='whatsapp',tone='friendly'));work,done=jobs.pop(0)[:2];done(work())
    assert 'Latest incoming' in provider.reply.call_args.args[0] and 'My message' not in provider.reply.call_args.args[0]
    b.action('apply_reply_draft');assert state['draft']=='Thank you!' and b.tab=='whatsapp'
    b.messengers.send.assert_not_called()


def test_reply_draft_remote_asks_first_and_changed_chat_never_receives_draft(bridge):
    b=bridge;b.config.active_agent='claude_cli';b.confirm=Mock();b.run_job=Mock()
    state=b.messengers.states['telegram'];state.update(chat='first',title='First',messages=[dict(text='Private message',mine=False)])
    b.reply_draft(dict(service='telegram',tone='formal'))
    b.run_job.assert_not_called();assert b.confirm.call_count==1
    b.study_state.update(answer='Draft',busy=False);state.update(chat='second',draft='existing')
    b.action('apply_reply_draft');assert state['draft']=='existing'


def test_screen_explanation_cannot_execute_actions_and_releases_capture(bridge):
    b=bridge;jobs=[];b.run_job=lambda *args:jobs.append(args);b.show_card=Mock()
    provider=Mock(last_error_type='');provider.reply.return_value='Explanation';b.readonly_provider=Mock(return_value=provider)
    b.attachments=[dict(type='image',source=dict(data='synthetic'))];capture=b.attachments
    b.explain_selection('Explain this error');work,done=jobs.pop(0)[:2];done(work())
    assert capture==[] and not b.busy
    assert provider.reply.call_args.args[2]('open_application',{})['error']
    b.show_card.assert_called_once_with('Explanation')


def test_failed_text_request_is_manual_retry_and_not_replayed_after_tool(bridge):
    b=bridge;jobs=[];b.run_job=lambda *args:jobs.append(args);b.config.auto_fallback=False;b.config.speak_answers=False
    b.provider=Mock(last_error_type='',supports_stream=False);b.provider.reply.side_effect=ValueError('network_error')
    b.send('Explain atoms');work,done=jobs.pop(0)[:2];done(work())
    assert b.pending_retry['text']=='Explain atoms'
    b.send=Mock();b.action('retry_pending');b.send.assert_called_once_with('Explain atoms');assert b.pending_retry is None


def test_retry_is_bound_to_original_chat(bridge):
    b=bridge;b.pending_retry=dict(text='Question',chat='another-chat',length=2);b.send=Mock()
    b.action('retry_pending');b.send.assert_not_called()

@pytest.mark.parametrize('attachment,tool_call',[(True,False),(False,True)])
def test_retry_never_replays_attachment_or_dispatched_tool(bridge,attachment,tool_call):
    b=bridge;jobs=[];b.run_job=lambda *args:jobs.append(args);b.config.auto_fallback=False;b.config.active_agent='anthropic';b.config.speak_answers=False
    b.provider=Mock(last_error_type='',supports_stream=False)
    if attachment:b.attachments=[dict(type='image',source=dict(data='synthetic'))]
    def reply(text,attachments,dispatch,cancelled):
        if tool_call:dispatch(next(iter(b.tools)),{})
        raise ValueError('service_error')
    b.provider.reply.side_effect=reply
    with patch('doai.island.ToolDispatcher',return_value=Mock(return_value={'ok':True})):
        b.send('Explain atoms');work,done=jobs.pop(0)[:2];done(work())
    assert b.pending_retry is None

def test_vision_without_anthropic_key_uses_local_readonly_provider(bridge):
    b=bridge;b.config.active_agent='anthropic';b.key=''
    from doai.ai.ollama_provider import OllamaProvider
    provider=b.readonly_provider(vision=True)
    assert isinstance(provider,OllamaProvider) and provider.tools=={} and provider.history==[]
