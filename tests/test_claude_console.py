import json
from unittest.mock import Mock
import pytest
from PySide6.QtCore import QObject,Signal,QCoreApplication
from doai.services.claude_console import ClaudeConsole

class Bridge(QObject):
    changed=Signal()
    claudeWindowRequested=Signal()

@pytest.fixture
def console(qt_app,tmp_path):
    bridge=Bridge();c=ClaudeConsole(bridge,tmp_path/'console.json');c.process=Mock();c.busy=True
    yield c
    c.notify.stop();c.deadline.stop();c.save_timer.stop();c.process=None

def test_permission_requires_explicit_exact_request(console):
    c=console
    c.receive(dict(type='control_request',request_id='one',request=dict(subtype='can_use_tool',tool_name='Write',input={'file_path':'sample.txt','content':'test'})))
    c.process.write.assert_not_called()
    assert c.snapshot()['permissions'][0]['tool']=='Write'
    c.permission('stale',True);c.process.write.assert_not_called()
    c.permission('one',True)
    reply=json.loads(c.process.write.call_args.args[0])['response']
    assert reply['request_id']=='one' and reply['response']==dict(behavior='allow',updatedInput={'file_path':'sample.txt','content':'test'})
    assert not c.pending

def test_deny_and_cancel(console):
    c=console
    for key in ('denied','cancelled'):
        c.receive(dict(type='control_request',request_id=key,request=dict(subtype='can_use_tool',tool_name='Bash',input={'command':'example'})))
    c.permission('denied',False)
    assert json.loads(c.process.write.call_args.args[0])['response']['response']['behavior']=='deny'
    c.receive(dict(type='control_cancel_request',request_id='cancelled'))
    assert not c.pending

def test_stream_answer_not_duplicated(console):
    c=console;c.add('user','Hello')
    for text in ('Сәлем','!'):
        c.receive(dict(type='stream_event',event=dict(type='content_block_delta',delta=dict(type='text_delta',text=text))))
    c.receive(dict(type='assistant',message=dict(content=[dict(type='text',text='Сәлем!')])))
    assert c.rows==[dict(role='user',text='Hello'),dict(role='assistant',text='Сәлем!')]

def test_initialize_queues_prompt_only_after_success(console):
    c=console;c.prompt='Hello';c.started(c.process)
    first=json.loads(c.process.write.call_args.args[0]);assert first['request']['subtype']=='initialize'
    c.receive(dict(type='control_response',response=dict(request_id='initialize',subtype='success',response={})))
    assert json.loads(c.process.write.call_args.args[0])['message']['content']=='Hello'

def test_busy_preserves_active_process(console):
    assert not console.send('another task')
    console.process.kill.assert_not_called()

def test_unknown_control_fails_closed(console):
    console.receive(dict(type='control_request',request_id='unknown',request=dict(subtype='unexpected')))
    assert json.loads(console.process.write.call_args.args[0])['response']['subtype']=='error'

def test_history_session_draft_survive_restart(console):
    import uuid
    c=console;c.rows=[dict(role='user',text='Қазақша сұрақ'),dict(role='assistant',text='Русский ответ')]
    c.session=str(uuid.uuid4());c.cwd='C:/project';c.model='opus';c.busy=False
    c.set_draft('Жалғастыру',project='C:/other');c.save()
    restored=ClaudeConsole(c.bridge,c.path)
    assert restored.rows==c.rows and restored.session==c.session
    assert restored.draft=='Жалғастыру' and restored.project=='C:/other'
    assert restored.process is None and not restored.busy

def test_interrupted_task_is_not_replayed(console):
    console.busy=True;console.save()
    restored=ClaudeConsole(console.bridge,console.path)
    assert not restored.busy and restored.process is None
    assert 'interrupted' in restored.rows[-1]['text']

def test_corrupt_history_is_preserved(console):
    console.path.write_text('{invalid',encoding='utf-8')
    restored=ClaudeConsole(console.bridge,console.path);restored.save()
    assert restored.load_failed and console.path.read_text()=='{invalid'
