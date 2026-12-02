"""Voice Git commands operate only in the project selected in Workspaces."""
import re
import subprocess
from pathlib import Path
from .github_import import cli

WORDS={
    'status':('статус','статус проекта','status','мәртебесі'),
    'branch':('ветка','текущая ветка','қай тармақ','тармақ','branch'),
    'log':('история','последние коммиты','история коммитов','тарихы','соңғы коммиттер','history','log'),
    'push':('пуш','push','отправь коммиты','коммиттерді жібер'),
}
def parse(text):
    match=re.fullmatch(r'(?:git|гит|гиттің)\s+(.+)',text,re.I)
    if not match:return None
    value=match[1].strip()
    for kind,words in WORDS.items():
        if value.casefold() in words:return kind,''
    stage=re.fullmatch(r'(?:добавь файл|добавь|файлды қос|add)\s+(.{1,230})',value,re.I)
    if stage:return 'stage',stage[1]
    commit=re.fullmatch(r'(?:коммит жаса|коммит|commit)\s+(.{1,160})',value,re.I)
    return ('commit',commit[1]) if commit else None

def perform(kind,message,folder,language,approve,cancelled):
    def say(kk,ru,en):return {'kk':kk,'ru':ru,'en':en}.get(language,en)
    if not folder or not Path(folder).is_dir():
        return say('Жұмыс бөлімінен жобаны таңдаңыз.','Выберите проект с папкой в рабочем пространстве.','Select a workspace project with a folder.')
    def git(*args):
        p=subprocess.run([cli('git'),'-C',folder,'--no-pager',*args],capture_output=True,encoding='utf-8',errors='replace',timeout=45,creationflags=subprocess.CREATE_NO_WINDOW)
        if p.returncode:raise ValueError('Git command failed')
        return p.stdout.rstrip()
    if git('rev-parse','--is-inside-work-tree')!='true':raise ValueError('Not a working tree')
    branch=git('branch','--show-current')
    if kind=='branch':return branch or 'HEAD'
    if kind=='status':
        rows=git('--no-optional-locks','status','--porcelain=v1','--no-renames','-z')
        count=sum(1 for row in rows.split('\0') if len(row)>2 and row[2]==' ')
        return f'{branch or "HEAD"}. '+say(f'Өзгерген файлдар саны {count}.',f'Изменённых файлов: {count}.',f'Changed files: {count}.')
    if kind=='log':
        if not git('rev-list','--all','--max-count=1'):return say('Коммит жоқ.','Коммитов пока нет.','No commits yet.')
        return git('log','-3','--format=%h %s')[:600]
    if kind=='stage':
        base=Path(folder).resolve()
        source=(base/message).resolve()
        if not source.is_relative_to(base) or not source.is_file() or '.git' in [part.casefold() for part in source.relative_to(base).parts]:
            raise ValueError('Select a file in this project')
        details=str(source)
        args=('--literal-pathspecs','add','--',str(source.relative_to(base)))
    elif kind=='commit':
        staged=git('diff','--cached','--name-only')
        if not staged:return say('Коммитке дайын файл жоқ.','Нет подготовленных файлов для коммита.','No staged files to commit.')
        details=f'{folder}\n{branch}\n{message}\n{staged}'
        args=('commit','-m',message)
    elif kind=='push':
        if not branch:raise ValueError('Detached HEAD')
        remote=git('config','--get',f'branch.{branch}.remote')
        ref=git('config','--get',f'branch.{branch}.merge')
        if remote.startswith('-') or remote=='.' or not ref.startswith('refs/heads/'):raise ValueError('No upstream')
        details=f'{folder}\n{branch} → {remote}/{ref[11:]}'
        args=('push','--',remote,'HEAD:'+ref)
    else:raise ValueError('Unknown Git operation')
    if cancelled.is_set() or not approve('Git '+kind+'\n'+details,{},False,cancelled)[0] or cancelled.is_set():raise InterruptedError()
    git(*args)
    return say('Дайын.','Готово.','Done.')
