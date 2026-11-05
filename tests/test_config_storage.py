import json
from string import Formatter
from unittest.mock import Mock, patch

from doai.config import Config, load_config, save_config
from doai.i18n import catalog
from doai import storage


def test_windows_kazakh_locale_alias():
    from doai.i18n import system_language
    with patch('doai.i18n.locale.getlocale', return_value=('Kazakh_Kazakhstan', '1251')):
        assert system_language() == 'kk'


def test_corrupted_config_recovers(tmp_path):
    path = tmp_path / "config.json"
    for content in ('{broken', '[]', '{"name":5,"language":"xx","theme":"wrong"}'):
        path.write_text(content)
        config = load_config(path)
        assert config.name == ""
        assert config.language in {"en", "ru", "kk"}
        assert config.theme == "light"


def test_translation_placeholders_match():
    def placeholders(value):
        return {field for _, field, _, _ in Formatter().parse(value) if field}
    for key, value in catalog('en').items():
        for language in ('ru', 'kk'):
            assert placeholders(value) == placeholders(catalog(language)[key]), (key, language)


def test_keyring_failure_uses_secure_fallback(tmp_path):
    with patch('keyring.set_password', side_effect=RuntimeError()), patch('doai.platform_win.write_secret') as write:
        storage.set_api_key('test-value')
        assert write.call_args.args[0].name == 'api_key.bin'
        assert write.call_args.args[1] == 'test-value'


def test_successful_keyring_write_removes_obsolete_fallback():
    path = storage.data_dir() / 'api_key.bin'
    path.write_bytes(b'old')
    with patch('keyring.set_password'):
        storage.set_api_key('test-value')
    assert not path.exists()
