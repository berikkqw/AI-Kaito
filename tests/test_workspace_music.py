import json,time
from threading import Event
from pathlib import Path
from unittest.mock import patch,Mock
import pytest
from doai.services.spotify import SpotifyClient,SpotifyError,REDIRECT
from doai.services.project_hub import ProjectStore,organize_plan,execute_plan,preferred_agent
from test_voice_commands import bridge


def test_pkce_callback_requires_exact_state_origin_and_expiry():
 c=SpotifyClient('a'*32);c.state='expected';c.verifier='private';c.deadline=time.monotonic()+60
 with patch.object(c,'request') as request:
  for url in ['https://evil.example/callback?state=expected&code=x',REDIRECT+'?state=wrong&code=x']:
   with pytest.raises(SpotifyError):c.finish(url)
  request.assert_not_called()
 c.deadline=0
 with pytest.raises(SpotifyError):c.finish(REDIRECT+'?state=expected&code=x')


def test_spotify_tokens_stay_in_keyring_and_single_use_callback():
 c=SpotifyClient('a'*32);c.state='expected';c.verifier='private';c.deadline=time.monotonic()+60
 with patch.object(c,'request',return_value={'access_token':'secret','refresh_token':'refresh','expires_in':3600}) as req,patch('keyring.set_password') as save:
  c.finish(REDIRECT+'?state=expected&code=code');save.assert_called_once_with('DoAI.Spotify','a'*32,'refresh')
  assert req.call_args.args[1]['code_verifier']=='private' and c.token()=='secret'
  with pytest.raises(SpotifyError):c.finish(REDIRECT+'?state=expected&code=code')


def test_missing_spotify_registration_is_not_fake_connected(bridge):
 b=bridge
 assert not b.spotify.data['connected'] and not b.spotify.data['configured']
 with pytest.raises(SpotifyError,match='app_not_configured'):b.spotify.client.begin(lambda _:None)
 assert 'access' not in b.spotify.snapshot()


def test_project_persistence_and_auto_agent_route(tmp_path):
 store=ProjectStore(tmp_path/'projects.json');folder=tmp_path/'folder';folder.mkdir()
 store.create('Lesson',str(folder));store.update({'memory':'Private facts','tasks':'Read','chat':'one'});store.update({'chat':'one'})
 assert ProjectStore(store.path).selected()['chats']==['one']
 assert preferred_agent(store,'Python bug','work',['ollama','catalog_codex'],'ollama')=='catalog_codex'
 store.data['routes']['code']='missing'
 assert preferred_agent(store,'Python bug','work',['ollama'],'ollama')=='ollama'


def test_desktop_plan_does_not_move_links_or_overwrite(tmp_path):
 (tmp_path/'a.txt').write_text('data');(tmp_path/'shortcut.lnk').write_text('link');(tmp_path/'Documents').mkdir();(tmp_path/'Documents/a.txt').write_text('existing')
 with patch('doai.platform_win.editable_path',side_effect=Path):assert organize_plan(tmp_path)==[]
 (tmp_path/'b.txt').write_text('another')
 with patch('doai.platform_win.editable_path',side_effect=Path):rows=organize_plan(tmp_path)
 with patch('doai.platform_win.move_file') as move:
  assert execute_plan(rows,lambda *_:False,Event())==[];move.assert_not_called()
 (tmp_path/'b.txt').write_text('changed')
 with pytest.raises(ValueError,match='file_changed'):execute_plan(rows,lambda *_:True,Event())


@pytest.mark.parametrize('phrase,kind,value',[('ватсаптан келген хабарламаны оқы','messages','whatsapp'),('прочитай сообщения в телеграм','messages','telegram'),('read instagram messages','messages','instagram'),('терминал аш','application','terminal'),('майнкрафт аш','application','minecraft'),('жұмыс үстелін жина','organize','')])
def test_service_voice_commands(phrase,kind,value):
 from doai.services.voice_commands import parse_command,Command
 assert parse_command(phrase)==Command(kind,value)


def test_document_exports_are_readable_and_spreadsheet_has_no_formula(tmp_path,qt_app):
 from doai.services.answer_export import export_answer
 from docx import Document
 from openpyxl import load_workbook
 from pptx import Presentation
 from pypdf import PdfReader
 text='Қазақша жауап\n=HYPERLINK("https://example.com")'
 doc=export_answer(text,'docx',tmp_path);assert 'Қазақша' in Document(doc).paragraphs[0].text
 sheet=load_workbook(export_answer(text,'xlsx',tmp_path)).active;assert sheet['A2'].data_type!='f'
 assert len(Presentation(export_answer(text,'pptx',tmp_path)).slides)==1
 assert len(PdfReader(export_answer(text,'pdf',tmp_path)).pages)>0
 assert export_answer(text,'docx',tmp_path)!=doc


def test_read_messages_does_not_send_to_ai(bridge):
 b=bridge;hub=b.messengers;hub.states['telegram'].update(status='connected',chats=[dict(id='1',name='Saved contact',unread=1)])
 hub.submit=Mock(return_value=True);spoken=[];hub.read_aloud('telegram','kk',spoken.append)
 assert hub.submit.call_args.args[1]=='voice_read'
 hub.finish('telegram',dict(op='voice_read',speech='Saved contact: Hello'))
 assert spoken==['Saved contact: Hello']


def test_explicit_spotify_voice_opens_panel_without_browser():
 from doai.services.voice_commands import parse_command,Command
 assert parse_command('спотифай аш')==Command('panel','music')
 assert parse_command('спотифайдан музыка қой')==Command('spotify','музыка')
 assert parse_command('play My Song on spotify')==Command('spotify','My Song')


def test_cancel_during_file_approval_prevents_move(tmp_path):
 source=tmp_path/'a.txt';source.write_text('data');destination=tmp_path/'Documents';destination.mkdir()
 with patch('doai.platform_win.editable_path',side_effect=Path):rows=organize_plan(tmp_path)
 cancelled=Event()
 def approve(*_):cancelled.set();return True
 with patch('doai.platform_win.move_file') as move:
  assert execute_plan(rows,approve,cancelled)==[];move.assert_not_called()


def test_comparison_uses_real_confirmation_callback_contract(bridge):
 b=bridge;jobs=[];b.run_job=lambda *args:jobs.append(args);b.confirm=lambda detail,callback:callback()
 provider=Mock(last_error_type='');provider.reply.return_value='Synthetic answer';b.readonly_provider=Mock(return_value=provider)
 b.workbench.compare(dict(first='ollama',second='claude_cli',prompt='Compare this'))
 assert b.workbench.busy and b.busy and b.page=='workspace'
 work,done=jobs.pop(0)[:2];done(work())
 assert len(b.workbench.comparison)==2 and not b.busy
 assert provider.reply.call_count==2
