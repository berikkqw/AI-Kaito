"""Learning/checkpoint/guidance checks use generated fixtures and fake providers."""
import json
from pathlib import Path
from threading import Event
from unittest.mock import Mock, patch
from zipfile import ZipFile, ZIP_DEFLATED

import pytest
from PySide6.QtCore import QUrl

from test_voice_commands import bridge
from doai.services.study import read_document, excerpts, learning_prompt
from doai.services.work_sessions import WorkSessions
from doai.services.screen_guidance import parse_guidance, guide_prompt


def document_zip(path,raw):
    with ZipFile(path,'w',compression=ZIP_DEFLATED) as archive:
        archive.writestr('word/document.xml',raw)
    return path


def pdf_with_text(path,text='A small lesson'):
    from pypdf import PdfWriter
    from pypdf.generic import DecodedStreamObject,NameObject,DictionaryObject
    writer=PdfWriter();page=writer.add_blank_page(width=300,height=300)
    font=DictionaryObject({NameObject('/Type'):NameObject('/Font'),NameObject('/Subtype'):NameObject('/Type1'),NameObject('/BaseFont'):NameObject('/Helvetica')})
    page[NameObject('/Resources')]=DictionaryObject({NameObject('/Font'):DictionaryObject({NameObject('/F1'):writer._add_object(font)})})
    stream=DecodedStreamObject();stream.set_data(('BT /F1 12 Tf 20 250 Td ('+text+') Tj ET').encode())
    page[NameObject('/Contents')]=writer._add_object(stream)
    writer.write(str(path));return path


def test_selected_docx_extracts_kazakh_paragraphs_and_tables_without_external_parts(tmp_path):
    raw='''<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body><w:p><w:r><w:t>Қазақша мәтін.</w:t></w:r></w:p><w:tbl><w:tr><w:tc><w:p><w:r><w:t>Екінші тармақ.</w:t></w:r></w:p></w:tc></w:tr></w:tbl></w:body></w:document>'''
    result=read_document(document_zip(tmp_path/'lesson.docx',raw))
    assert [row['text'] for row in result['parts']]==['Қазақша мәтін.','Екінші тармақ.']
    assert result['characters']==sum(len(row['text']) for row in result['parts'])


def test_docx_rejects_dtd_and_expansion(tmp_path):
    raw=b'<!DOCTYPE document [<!ENTITY foo "Do not expand">]><document>&foo;</document>'
    with pytest.raises(ValueError,match='study_invalid'):read_document(document_zip(tmp_path/'entity.docx',raw))
    giant=b'<document>'+b'x'*(8*1024*1024)+b'</document>'
    with pytest.raises(ValueError,match='study_large'):read_document(document_zip(tmp_path/'large.docx',giant))


def test_pdf_text_is_page_labelled_and_encrypted_or_scanned_pages_are_explicit(tmp_path):
    result=read_document(pdf_with_text(tmp_path/'lesson.pdf'))
    assert result['parts'][0]['label']=='p. 1' and 'small lesson' in result['parts'][0]['text']
    from pypdf import PdfWriter
    blank=PdfWriter();blank.add_blank_page(width=100,height=100);blank.write(str(tmp_path/'blank.pdf'))
    with pytest.raises(ValueError,match='study_no_text'):read_document(tmp_path/'blank.pdf')
    blank.encrypt('test fixture');blank.write(str(tmp_path/'encrypted.pdf'))
    with pytest.raises(ValueError,match='study_encrypted'):read_document(tmp_path/'encrypted.pdf')


def test_file_and_text_limits_are_checked_and_partial_document_is_labelled(tmp_path):
    source=tmp_path/'large.txt';source.write_text('a'*500,encoding='utf-8')
    with patch('doai.services.study.MAX_FILE',100),pytest.raises(ValueError,match='study_large'):read_document(source)
    with patch('doai.services.study.MAX_TEXT',100):result=read_document(source)
    assert result['truncated'] and result['characters']==100
    prompt=learning_prompt(result,'summary','','kk')
    assert 'not the complete document' in prompt and 'Reply in Kazakh' in prompt


def test_excerpts_are_bounded_and_relevant_labels_preserved():
    document=dict(name='Lesson',parts=[dict(label=f'p. {index}',text=('biology ' if index==19 else 'history ')*300) for index in range(1,21)])
    selected,partial=excerpts(document,'biology')
    assert partial and len(selected)<14500 and '[p. 19]' in selected
    prompt=learning_prompt(document,'grade','My answer','en','Earlier quiz')
    assert 'Earlier quiz' in prompt and 'My answer' in prompt and 'No computer actions' in prompt
    with pytest.raises(ValueError):learning_prompt(document,'execute','delete file','en')


def test_checkpoints_are_explicit_persistent_and_bounded(tmp_path):
    store=WorkSessions(tmp_path/'checkpoints.json')
    assert store.snapshot()==[] and 'No saved checkpoint' in store.recap('en')
    first=store.save(dict(title='Project',done='Interface finished',next='Test audio'))
    assert 'Test audio' in WorkSessions(store.path).recap('en')
    assert WorkSessions.matches('Кеше қайда тоқтадық?')
    assert not WorkSessions.matches('Не говори где мы остановились')
    with pytest.raises(ValueError):store.save(dict(title='x',done='a'*6001,next=''))
    store.delete(first['id']);assert store.snapshot()==[]


def test_guidance_maps_negative_monitor_origin_and_rejects_bad_coordinates():
    region=dict(x=-1920,y=100,width=1000,height=500)
    answer=json.dumps(dict(steps=[dict(text='Click the visible menu',x=.2,y=.4,width=.1,height=.2)]))
    assert parse_guidance(answer,region)==[dict(text='Click the visible menu',x=-1720,y=300,width=100,height=100)]
    for field,value in [('x',-1),('x',float('nan')),('width',True),('height',0),('y',.99)]:
        step=dict(text='Visible control',x=.2,y=.4,width=.1,height=.2);step[field]=value
        with pytest.raises(ValueError):parse_guidance(json.dumps(dict(steps=[step])),region)
    assert 'never' in guide_prompt('Show settings','en').casefold()


def test_study_remote_requires_confirmation_and_uses_readonly_provider(bridge):
    b=bridge;b.config.active_agent='claude_cli';b.confirm=Mock();jobs=[]
    b.run_job=lambda *args:jobs.append(args)
    b.study_document=dict(name='lesson.txt',parts=[dict(label='§ 1',text='2+2=4')],truncated=False)
    provider=Mock(last_error_type='');provider.reply.return_value='A short explanation'
    b.readonly_provider=Mock(return_value=provider)
    b.study_run(dict(operation='summary'))
    assert not jobs and b.confirm.call_count==1
    assert 'lesson.txt' in b.confirm.call_args.args[0]
    b.confirm.call_args.args[1]()
    work,done=jobs.pop(0)[:2];done(work())
    assert b.study_state['answer']=='A short explanation' and not b.study_state['busy']
    dispatch=provider.reply.call_args.args[2]
    assert dispatch('open_website',{})=={'error':'study_read_only'}
    assert provider.reply.call_args.args[1]==[]


def test_actual_readonly_provider_has_no_history_tools_or_personal_memory(bridge):
    b=bridge;b.config.active_agent='claude_cli';b.config.share_personal_context=True
    b.provider.history=[{'role':'user','content':'private earlier chat'}]
    provider=b.readonly_provider()
    assert provider is not b.provider and provider.history==[]
    assert provider.tools=={} and provider.tool_names==set() and not provider.config.share_personal_context


def test_study_switch_before_approval_or_completion_discards_stale_work(bridge):
    b=bridge;b.config.active_agent='claude_cli';b.confirm=Mock();jobs=[]
    b.run_job=lambda *args:jobs.append(args)
    b.study_document=dict(name='first.txt',parts=[dict(label='§ 1',text='First')])
    b.study_run(dict(operation='summary'))
    approval=b.confirm.call_args.args[1]
    b.action('study_clear');approval()
    assert not jobs and b.study_document is None
    b.config.active_agent='ollama';b.study_document=dict(name='second.txt',parts=[dict(label='§ 1',text='Second')])
    b.study_run(dict(operation='summary'))
    _,done=jobs.pop(0)[:2]
    b.action('study_clear');done('Stale private response')
    assert b.study_state['answer']==''


def test_checkpoint_recap_stays_local_and_out_of_ai_history(bridge):
    b=bridge;b.work_store.save(dict(title='Private work',done='Finished a page',next='Test it'))
    b.provider=Mock(last_error_type='');b.provider.history=[];b.speak=Mock();jobs=[]
    b.run_job=lambda *args:jobs.append(args)
    b.send('Кеше қайда тоқтадық?',spoken=True)
    work,done=jobs.pop(0)[:2];done(work())
    b.provider.reply.assert_not_called()
    assert all(row['local_only'] for row in b.messages[-2:])
    assert 'Private work' in b.messages[-1]['text']


def test_guidance_only_highlights_and_discards_capture_after_analysis(bridge):
    b=bridge;jobs=[];b.run_job=lambda *args:jobs.append(args)
    provider=Mock(last_error_type='');provider.reply.return_value=json.dumps(dict(steps=[dict(text='Menu',x=.1,y=.2,width=.1,height=.2)]))
    b.readonly_provider=Mock(return_value=provider)
    attachments=[dict(type='image',source=dict(data='synthetic'))]
    with patch('doai.platform_win.mouse_action') as mouse:
        b.run_guidance(attachments,dict(x=0,y=0,width=1000,height=500),'Show menu')
        work,done=jobs.pop(0)[:2];done(work())
        assert attachments==[] and not b.guide['visible']
        assert provider.reply.call_args.args[2]('mouse_action',{})=={'error':'guidance_read_only'}
        b.action('guide_show')
        assert b.guide['visible']
        b.hide_guide();assert not b.guide['visible']
        mouse.assert_not_called()


def test_stale_phone_approval_is_not_executed_and_text_is_draft_only(bridge):
    b=bridge;b.phone_service.is_current=Mock(return_value=False);b.send=Mock();b.phone_service.complete=Mock()
    b.phone_approved(dict(id='old',kind='command',text='open youtube'))
    b.send.assert_not_called()
    b.phone_service.is_current.return_value=True
    b.phone_approved(dict(id='text',kind='text',text='A draft'))
    b.send.assert_not_called()
    assert b.phone_service.complete.call_args.args[1] is True
