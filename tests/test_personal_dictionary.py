import json
from threading import Event
from types import SimpleNamespace
from unittest.mock import Mock, patch

import numpy as np
import pytest

from doai.config import Config, save_config
from doai.services.personal_dictionary import (DictionaryStore, correct_transcript,
    vocabulary_hint, normalize_entry, MAX_HINT)
from doai.services.voice_text import VoiceText, has_negation


def test_dictionary_persists_edits_and_deletes_without_duplicate_rows():
    store=DictionaryStore()
    entry=store.save(dict(word='Берік',aliases='Бәрік, Берек'))
    assert DictionaryStore().snapshot()==[entry]
    edited=store.save(dict(id=entry['id'],word='Берік',aliases=['Береке']))
    assert store.snapshot()==[edited] and edited['id']==entry['id']
    assert store.delete(entry['id']) and store.snapshot()==[]
    assert not store.delete(entry['id'])


def test_duplicate_aliases_and_canonical_collision_are_rejected():
    store=DictionaryStore();store.save(dict(word='Берік',aliases=['Берек']))
    for row in [dict(word='Ермек',aliases=['берек']),dict(word='Берек'),dict(word='БЕРІК')]:
        with pytest.raises(ValueError,match='dictionary_duplicate'):store.save(row)


@pytest.mark.parametrize('value',['ашпа','аш','not','не','открой','delete','Kaito','қайта','коспа','он','set volume','http://example.com','one','<script>','50'])
def test_dictionary_cannot_rewrite_commands_wake_names_or_parameters(value):
    with pytest.raises(ValueError):normalize_entry(dict(word='Берік',aliases=[value]))
    with pytest.raises(ValueError):normalize_entry(dict(word=value,aliases=['Берек']))


def test_exact_alias_correction_preserves_language_and_unmatched_text():
    DictionaryStore().save(dict(word='Берік',aliases=['Бәрік']))
    text=correct_transcript(VoiceText('БӘРІК, Бәрікпен кездесу туралы айт.','kk'))
    assert text=='Берік, Бәрікпен кездесу туралы айт.'
    assert text.language=='kk'


def test_multiword_alias_preserves_canonical_case_and_cannot_chain():
    store=DictionaryStore();store.save(dict(word='VS Code',aliases=['ви эс код']))
    assert correct_transcript(VoiceText('ви  эс код туралы айт','kk'))=='VS Code туралы айт'
    with pytest.raises(ValueError):store.save(dict(word='Терминал',aliases=['VS Code']))


@pytest.mark.parametrize('text',['Бәрікке айтпа, YouTube ашпа','do not call Бәрік','не открывай ютуп','ютупашпа'])
def test_negated_requests_remain_verbatim(text):
    DictionaryStore().save(dict(word='Берік',aliases=['Бәрік']))
    DictionaryStore().save(dict(word='YouTube',aliases=['ютуп']))
    value=correct_transcript(VoiceText(text,'kk'))
    assert value==text and value.language=='kk' and has_negation(value)


def test_assistant_name_change_cannot_turn_existing_alias_into_wake_trigger():
    save_config(Config(name='Kaito'))
    store=DictionaryStore();store.save(dict(word='Берік',aliases=['Берек']))
    save_config(Config(name='Берік'))
    assert correct_transcript('Берек, аш')=='Берек, аш'
    assert 'Берік' not in (vocabulary_hint() or '')
    with pytest.raises(ValueError,match='dictionary_reserved'):store.save(dict(word='Берік',aliases=['Бәрік']))


def test_hints_are_bounded_unique_vocabulary_without_alias_sentences():
    store=DictionaryStore();store.save(dict(word='YouTube',aliases=['ютуп']))
    store.save(dict(word='Берік',aliases=['Бәрік']))
    value=vocabulary_hint('Kaito, YouTube')
    assert value.count('YouTube')==1 and 'Берік' in value and 'Бәрік' not in value
    assert vocabulary_hint(value)==value
    for i in range(60):
        store.save(dict(word='Атау'+chr(0x0410+i//26)+chr(0x0410+i%26)+' Ұзынсөз'))
    assert len(vocabulary_hint('Kaito'))<=MAX_HINT


def test_malformed_dictionary_does_not_disable_recognition():
    store=DictionaryStore();store.path.write_text('{bad json',encoding='utf-8')
    assert correct_transcript(VoiceText('hello','en'))=='hello'
    assert vocabulary_hint('Kaito')=='Kaito'


def test_whisper_receives_vocabulary_and_returns_corrected_local_transcript():
    from doai import local_voice
    DictionaryStore().save(dict(word='Берік',aliases=['Бәрік']))
    model=Mock();model.transcribe.return_value=([SimpleNamespace(text='Бәрік',avg_logprob=0,compression_ratio=1)],SimpleNamespace(language='ru'))
    with patch.object(local_voice,'_whisper_model',return_value=model):
        result=local_voice.transcribe(np.zeros(1600,dtype=np.float32),'ru',Event(),speech_segment=True)
    assert result=='Берік' and result.language=='kk'
    assert model.transcribe.call_args.kwargs['initial_prompt']=='Берік'


def test_kazakh_decoder_keeps_kazakh_language_after_correction():
    from doai import local_voice
    DictionaryStore().save(dict(word='Берік',aliases=['Бәрік']))
    with patch('doai.services.kazakh_asr.available',return_value=True),patch('doai.services.kazakh_asr.transcribe',return_value='Бәрік досым'):
        result=local_voice.transcribe(np.zeros(1600),'kk',Event(),speech_segment=True)
    assert result=='Берік досым' and result.language=='kk'


def test_wake_decoder_does_not_apply_aliases_before_confirming_raw_name():
    from doai import local_voice
    save_config(Config(name='Kaito'))
    DictionaryStore().save(dict(word='Берік',aliases=['Берек']))
    heard=Mock()
    with patch.object(local_voice,'_transcribe',return_value=VoiceText('Берек, hello','en')) as raw:
        result=local_voice.decode_wake_audio([0],'auto',Event(),'Берік',on_detect=heard)
    assert result=='Берек, hello' and raw.call_count==1
    heard.assert_not_called()


def test_wake_command_alias_is_corrected_only_after_name_was_confirmed():
    from doai.services.voice import wait_for_phrase
    DictionaryStore().save(dict(word='YouTube',aliases=['ютуп']))
    with patch('doai.local_voice.available',return_value=True),patch('doai.local_voice.prepare'),patch('doai.local_voice.recognize',return_value=VoiceText('Кайто, ютуп аш','kk')):
        result=wait_for_phrase('Kaito','auto',Event())
    assert result=='YouTube аш' and result.language=='kk'


def test_cancelled_transcription_never_reads_or_corrects_dictionary():
    from doai import local_voice
    cancelled=Event();cancelled.set()
    with patch('doai.services.personal_dictionary.current_entries') as entries:
        assert local_voice.transcribe([0],'kk',cancelled)==''
    entries.assert_not_called()
