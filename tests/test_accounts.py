from pathlib import Path
from unittest.mock import patch
import pytest
from doai.services.accounts import AccountStore,activate
from doai.services import accounts

@pytest.fixture
def store(tmp_path):return AccountStore(tmp_path/'DoAI')

def register(store,email='one@example.test'):
    return store.register('Test User',email,'Secure-pass-123','Secure-pass-123')

def test_first_account_preserves_legacy_next_is_isolated(store):
    (store.root/'chats.json').write_text('legacy',encoding='utf-8')
    first=register(store);second=register(store,'two@example.test')
    path,legacy=store.workspace(first);other,old=store.workspace(second)
    assert path==store.root and legacy and not old
    assert other!=path and other.is_relative_to(store.root)
    assert not (other/'chats.json').exists()
    assert (path/'chats.json').read_text()=='legacy'
    again=AccountStore(store.root)
    assert again.login('one@example.test','Secure-pass-123')==first
    assert again.workspace(second)==(other,False)

def test_profile_password_and_unique_email(store):
    uid=register(store);register(store,'two@example.test')
    store.update_profile(uid,'Берік','one@example.test','Профиль','')
    assert store.profile(uid)['name']=='Берік'
    with pytest.raises(ValueError,match='login_invalid'):store.update_profile(uid,'Берік','new@example.test','','wrong')
    with pytest.raises(ValueError,match='email_exists'):store.update_profile(uid,'Берік','two@example.test','','Secure-pass-123')
    store.change_password(uid,'Secure-pass-123','Updated-pass-123','Updated-pass-123')
    with pytest.raises(ValueError):store.login('one@example.test','Secure-pass-123')
    assert store.login('one@example.test','Updated-pass-123')==uid

def test_photo_validated_and_persistent(store,tmp_path):
    from PySide6.QtGui import QImage,QColor
    uid=register(store);source=tmp_path/'face.png';image=QImage(800,600,QImage.Format_RGB32);image.fill(QColor('blue'));image.save(str(source))
    store.set_photo(uid,source);photo=Path(store.profile(uid)['photo'])
    assert photo.is_relative_to(store.root/'account-avatars')
    assert QImage(str(photo)).width()<=384
    bad=tmp_path/'bad.png';bad.write_text('not an image')
    with pytest.raises(ValueError,match='photo_invalid'):store.set_photo(uid,bad)
    assert store.profile(uid)['photo']==str(photo)
    store.set_photo(uid,'');assert store.profile(uid)['photo']==''
    assert source.exists()

def test_api_credentials_are_account_scoped(store,monkeypatch):
    import keyring
    first=register(store);second=register(store,'two@example.test');values={('Do AI','api'):'legacy-token'}
    originals=dict(get_password=lambda s,u:values.get((s,u)),set_password=lambda s,u,v:values.__setitem__((s,u),v),delete_password=lambda s,u:values.pop((s,u),None))
    monkeypatch.setattr(keyring,'_kaito_original',originals,raising=False)
    for name in originals:monkeypatch.setattr(keyring,name,getattr(keyring,name))
    monkeypatch.setattr(accounts,'ACTIVE',None)
    activate(store,second)
    assert keyring.get_password('Do AI','api') is None
    keyring.set_password('Do AI','api','second-token')
    assert keyring.get_password('Do AI','api')=='second-token'
    activate(store,first);assert keyring.get_password('Do AI','api')=='legacy-token'

def test_password_reset_activates_after_delivery_only(store):
    uid=register(store);store.set_preference(uid,'smtp',dict(host='smtp.example.test',port=587,user='u',sender='one@example.test'))
    with patch.object(store,'mail_password',return_value='secret'),patch('doai.services.academic_reports.send_mail') as send:
        store.request_reset('one@example.test');body=send.call_args.args[4];code=body.splitlines()[0].split(': ')[1]
    store.reset_password('one@example.test',code,'Reset-pass-123','Reset-pass-123')
    assert store.login('one@example.test','Reset-pass-123')==uid
    with pytest.raises(ValueError):store.reset_password('one@example.test',code,'Reset-pass-456','Reset-pass-456')

def test_remembered_session_survives_restart_and_logout(store):
    uid=register(store);store.remember(uid)
    reopened=AccountStore(store.root)
    assert reopened.remembered()==uid
    assert b'Secure-pass-123' not in (store.root/'account-session.bin').read_bytes()
    reopened.forget();assert AccountStore(store.root).remembered() is None

def test_changed_password_and_corrupt_token_require_login(store):
    uid=register(store);store.remember(uid)
    store.change_password(uid,'Secure-pass-123','Updated-pass-123','Updated-pass-123')
    assert store.remembered() is None
    store.remember(uid);(store.root/'account-session.bin').write_bytes(b'broken')
    assert AccountStore(store.root).remembered() is None

def test_remembered_token_not_transferable_to_other_database(store,tmp_path):
    import shutil
    uid=register(store);store.remember(uid)
    other=AccountStore(tmp_path/'Other');register(other)
    shutil.copy2(store.root/'account-session.bin',other.root/'account-session.bin')
    assert other.remembered() is None

def test_startup_skips_login_dialog_when_session_valid(store):
    from doai.services.account_ui import authenticate
    uid=register(store);store.remember(uid)
    with patch('doai.services.account_ui.AccountDialog',side_effect=AssertionError('Login dialog should not open')),patch('doai.services.accounts.activate',return_value={'uid':uid}) as started:
        assert authenticate(None,store.root)=={'uid':uid}
        assert started.call_args.args[1]==uid


def test_anime_avatar_persists_without_changing_existing_photo(store):
    uid=register(store)
    assert store.profile(uid)['avatar']=='gojo'
    store.set_avatar(uid,'mikasa')
    assert AccountStore(store.root).profile(uid)['avatar']=='mikasa'
    for bad in ('../../photo.png','cat','',None):
        with pytest.raises(ValueError):store.set_avatar(uid,bad)
    assert store.profile(uid)['avatar']=='mikasa'
