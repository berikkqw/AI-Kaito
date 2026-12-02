from threading import Event
from urllib.parse import parse_qs, urlsplit
from doai.services.voice_commands import parse_sequence, CommandService
from doai.i18n import tr


def test_mixed_google_search():
    steps = parse_sequence('Гугл аш и поискқа Ютуб деп жаз')
    assert steps[0].value == 'https://www.google.com/'
    assert parse_qs(urlsplit(steps[1].value).query) == {'q':['Ютуб']}


def test_reject_partial_or_negative_plan():
    assert parse_sequence('гугл аш и уничтожь всё') is None
    assert parse_sequence('гугл аш и не включай музыку') is None


def test_sequence_stops_on_failure():
    class Stub:
        calls = []
        def execute(self, step, cancelled, language):
            self.calls.append(step.kind)
            return tr('command_failed', language)
    stub = Stub()
    CommandService.execute_sequence(stub, parse_sequence('гугл аш и пауза'), Event(), 'kk')
    assert stub.calls == ['website']

def test_folder_reference_is_scoped_to_preceding_creation():
    steps = parse_sequence('создай папку Доклады и собери туда файлы')
    assert [(s.kind,s.value) for s in steps] == [('create_named_folder','Доклады'),('collect_named_folder','Доклады')]
    assert parse_sequence('гугл аш и собери туда файлы') is None
    assert parse_sequence('оның ішіне файлдарды жина') is None


def test_kazakh_sequence_with_punctuated_connectors():
    steps = parse_sequence('гугл аш, сосын, поискқа кинопоиск деп жаз, одан кейін даусын азайт')
    assert [s.kind for s in steps] == ['website', 'website', 'volume_delta']
    assert parse_qs(urlsplit(steps[1].value).query) == {'q': ['кинопоиск']}


def test_youtube_search_uses_explicit_preceding_site():
    steps = parse_sequence('открой ютуб и затем, в поиске напиши музыка')
    assert urlsplit(steps[1].value).hostname == 'www.youtube.com'
    assert parse_qs(urlsplit(steps[1].value).query) == {'search_query': ['музыка']}
    assert urlsplit(parse_sequence('в поиске напиши музыка')[0].value).hostname == 'www.google.com'


def test_unknown_later_step_rejects_entire_extended_sequence():
    assert parse_sequence('ютуб аш, одан кейін белгісіз нәрсе жаса') is None


def test_cancel_between_steps_prevents_next_action():
    import pytest
    cancelled = Event()
    class Stub:
        calls = []
        def execute(self, step, token, language):
            self.calls.append(step.kind)
            token.set()
            return 'OK'
    stub = Stub()
    with pytest.raises(InterruptedError):
        CommandService.execute_sequence(stub, parse_sequence('гугл аш и пауза'), cancelled, 'kk')
    assert stub.calls == ['website']


def test_command_endpoint_keeps_clause_pause_but_finishes_on_silence():
    from doai.services.speech_activity import SpeechEndpoint
    endpoint = SpeechEndpoint(silence_ms=800)
    assert not endpoint.feed(True, 6400)
    assert not endpoint.feed(False, 9600)  # 600 ms between clauses
    assert not endpoint.feed(True, 6400)
    assert not endpoint.feed(False, 11200)
    assert endpoint.feed(False, 1600)
