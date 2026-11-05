import json
import pytest

from doai.services.scenarios import (
    ScenarioStore, commands_for, match_routine, normalize_routine, preview_steps,
    safe_url,
)


def example(**changes):
    return dict(name='Оқу режимі', trigger='сабақты бастайық', steps=[
        dict(kind='open_url', value='https://example.com/course'),
        dict(kind='volume', value=20), dict(kind='timer', value=25)], **changes)


def test_routine_roundtrip_edit_delete_and_immutable_snapshot(tmp_path):
    path = tmp_path / 'routines.json'
    store = ScenarioStore(path)
    assert store.snapshot() == []
    row = store.save(example())
    assert ScenarioStore(path).get(row['id']) == row
    row['steps'][0]['value'] = 'https://changed.example/course'
    assert store.get(row['id'])['steps'][0]['value'] == 'https://example.com/course'
    store.save(row)
    assert len(store.snapshot()) == 1
    assert store.get(row['id']) == row
    assert store.delete(row['id']) and not store.delete(row['id'])
    assert json.loads(path.read_text()) == []


@pytest.mark.parametrize('value', [
    'file:///C:/Windows/cmd.exe', 'javascript:alert(1)',
    'https://user:password@example.com', 'https://example.com\\@evil.test',
    'https://example.com\narg', 'https://localhost/', 'https://example.com:99999',
    'https://[::1]/', 'https://example.com/x <bad>',
])
def test_routine_urls_never_accept_shell_or_local_handlers(value):
    with pytest.raises(ValueError):
        safe_url(value)


def test_routines_plan_only_no_execution_or_network(monkeypatch):
    import doai.platform_win as platform
    monkeypatch.setattr(platform, 'open_website', lambda *_: pytest.fail('preview executed'))
    monkeypatch.setattr(platform, 'volume_control', lambda *_: pytest.fail('preview executed'))
    row = normalize_routine(example())
    commands = commands_for(row)
    assert [(c.kind, c.value) for c in commands] == [
        ('website', 'https://example.com/course'), ('volume', '20'), ('timer', '1500')]
    assert preview_steps(row, 'kk') == [
        'Сайтты ашу: https://example.com/course', 'Дыбыс: 20%', 'Таймер: 25 минут']


@pytest.mark.parametrize('step', [dict(kind='shell', value='cmd'), dict(kind='timer', value=0),
    dict(kind='volume', value=101), dict(kind='volume', value=True),
    dict(kind='timer', value=1.5), dict(kind='timer', value='1.5'),
    dict(kind='timer', value=1441)])
def test_routine_invalid_steps_rejected_before_save(tmp_path, step):
    store = ScenarioStore(tmp_path / 'routines.json')
    value = example();value['steps'] = [step]
    with pytest.raises(ValueError):
        store.save(value)
    assert not store.path.exists()


def test_voice_routines_exact_only_unique_and_3languages(tmp_path):
    store = ScenarioStore(tmp_path / 'routines.json')
    row = store.save(example())
    for phrase in ('оқу режимі', 'Оқу режимі іске қос!', 'Сабақты бастайық.',
                   'run оқу режимі', 'запусти оқу режимі'):
        assert store.match_command(phrase)['id'] == row['id']
    for phrase in ('оқу режимі не үшін', 'не запускай оқу режимі',
                   'what is оқу режимі', 'run оқу режимі and delete files', ''):
        assert store.match_command(phrase) is None
    duplicate = normalize_routine(example())
    assert match_routine('сабақты бастайық', [row, duplicate]) is None
    with pytest.raises(ValueError, match='routine_trigger_exists'):
        store.save(example())


def test_corrupt_store_does_not_overwrite_user_data(tmp_path):
    store = ScenarioStore(tmp_path / 'routines.json')
    store.path.write_text('{broken')
    with pytest.raises(ValueError):
        store.save(example())
    assert store.path.read_text() == '{broken'
