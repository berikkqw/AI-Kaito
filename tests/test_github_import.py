import zipfile
import pytest
from doai.services.github_import import prepare,publish

def test_zip_import_unwraps_project_and_skips_hidden_files(tmp_path):
    archive=tmp_path/'example.zip'
    with zipfile.ZipFile(archive,'w') as z:
        z.writestr('app/main.py','print(1)')
        z.writestr('app/.env','secret')
    result=prepare(archive,tmp_path/'stage')
    assert result.name=='app' and [p.name for p in result.iterdir()]==['main.py']

@pytest.mark.parametrize('path',['../evil','C:/evil','dir/CON','dir\\..\\evil'])
def test_unsafe_zip_rejected_before_publish(tmp_path,path):
    archive=tmp_path/'bad.zip'
    with zipfile.ZipFile(archive,'w') as z:z.writestr(path,'data')
    with pytest.raises(ValueError):prepare(archive,tmp_path/'stage')

def test_account_must_match_preview(monkeypatch):
    monkeypatch.setattr('doai.services.github_import.account',lambda:'other')
    with pytest.raises(ValueError,match='account'):publish('unused.zip','demo','owner')
