from unittest.mock import Mock,patch
from threading import Event
from test_voice_commands import bridge


def test_undo_always_asks_and_denial_does_not_execute(bridge):
    b=bridge;b.action_history=Mock();b.action_history.latest_undoable.return_value='id'
    b.action_history.preview_undo.return_value='Move back: C:/one → C:/two'
    b.ask=Mock(return_value=(False,False))
    b.execute_undo(None,Event(),'en')
    b.ask.assert_called_once_with('Move back: C:/one → C:/two',{},False,b.ask.call_args.args[3])
    b.action_history.undo.assert_not_called()


def test_checkpoint_recap_bypasses_provider_and_persistent_history(bridge):
    b=bridge;b.work_store.save(dict(title='Robot',done='UI ready',next='Test voice'))
    jobs=[];b.run_job=lambda *a:jobs.append(a);b.provider=Mock();b.speak=Mock();b.config.save_history=True
    b.send('Кеше қайда тоқтадық?',spoken=True)
    work,done=jobs.pop(0)[:2];done(work())
    assert 'Test voice' in b.messages[-1]['text']
    assert b.messages[-1]['local_only']
    b.provider.reply.assert_not_called()


def test_phone_revoke_or_expiry_discards_already_queued_action(bridge):
    b=bridge;b.phone_service.is_current=Mock(return_value=False);b.send=Mock()
    b.phone_approved(dict(id='expired',kind='command',text='open YouTube'))
    b.send.assert_not_called()


def test_approved_phone_text_is_draft_not_execution(bridge):
    b=bridge;b.phone_service.is_current=Mock(return_value=True);b.phone_service.complete=Mock();b.send=Mock()
    drafts=[];b.reviewText.connect(drafts.append)
    b.phone_approved(dict(id='text',kind='text',text='open YouTube'))
    assert drafts==['open YouTube'];b.send.assert_not_called()
    b.phone_service.complete.assert_called_once()


def test_study_remote_confirmation_freezes_destination(bridge):
    b=bridge;b.study_document=dict(name='lesson.txt',parts=[dict(label='§ 1',text='Lesson')],truncated=False)
    b.config.active_agent='claude_cli';b.config.language='kk';b.confirm=Mock();jobs=[];b.run_job=lambda *a:jobs.append(a)
    b.study_run(dict(operation='summary'))
    assert not jobs;b.confirm.assert_called_once()
    b.config.active_agent='other-cloud'
    b.confirm.call_args.args[1]()
    provider=Mock(last_error_type='');provider.reply.return_value='Notes'
    b.readonly_provider=Mock(return_value=provider)
    work,done=jobs.pop(0)[:2];done(work())
    assert b.readonly_provider.call_args.kwargs['config'].active_agent=='claude_cli'
    assert provider.reply.call_args.args[1]==[]
    assert b.study_state['answer']=='Notes'


def test_clear_study_discards_late_result(bridge):
    b=bridge;b.config.active_agent='ollama';b.study_document=dict(name='lesson.txt',parts=[dict(label='§ 1',text='Hello')],truncated=False)
    jobs=[];b.run_job=lambda *a:jobs.append(a)
    b.study_run(dict(operation='quiz'));done=jobs[0][1]
    b.action('study_clear');done('Late quiz')
    assert b.study_state['name']=='' and b.study_state['answer']==''


def test_guide_timer_and_close_never_execute_a_click(bridge):
    b=bridge;b.guide=dict(steps=[dict(text='Next',x=1,y=2,width=30,height=20)],index=0,visible=False)
    with patch('doai.platform_win.mouse_action') as mouse:
        b.action('guide_show');assert b.guide['visible'] and b.guide_timer.isActive()
        b.action('guide_close');assert not b.guide['visible']
        mouse.assert_not_called()
