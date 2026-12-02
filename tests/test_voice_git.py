import subprocess
from threading import Event
import pytest
from doai.services.voice_git import perform,parse

def test_team_workflow(tmp_path):
    repo=tmp_path/'repo'
    remote=tmp_path/'team.git'
    def git(*args):
        return subprocess.check_output(['git',*map(str,args)],text=True).strip()
    git('init','--bare',remote)
    git('init','-b','main',repo)
    for key,value in [('user.name','Test'),('user.email','test@example.invalid')]:
        git('-C',repo,'config',key,value)
    def voice(phrase,allow=True):
        kind,value=parse(phrase)
        return perform(kind,value,str(repo),'ru',lambda *a:(allow,False),Event())
    assert voice('гит история')=='Коммитов пока нет.'
    (repo/'Readme.txt').write_text('test')
    assert '1' in voice('гит статус')
    with pytest.raises(InterruptedError):voice('гит добавь файл Readme.txt',False)
    assert not git('-C',repo,'diff','--cached','--name-only')
    voice('гит добавь файл Readme.txt')
    voice('гит коммит первый релиз')
    git('-C',repo,'remote','add','origin',remote)
    git('-C',repo,'config','branch.main.remote','origin')
    git('-C',repo,'config','branch.main.merge','refs/heads/main')
    voice('гит пуш')
    assert git('--git-dir',remote,'show','main:Readme.txt')=='test'
    assert 'первый релиз' in voice('гит история')
