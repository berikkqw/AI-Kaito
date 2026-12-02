"""Application identity, profile storage and per-account runtime context."""
import hashlib
import os
import json,secrets,hmac
from pathlib import Path
from .academic_store import AcademicStore

ACTIVE = None

class AccountStore(AcademicStore):
    """Reuse the tested identity operations without exposing comparison features."""
    def __init__(self,root):
        self.root=Path(root).resolve()
        super().__init__(self.root/'accounts.sqlite3')
        with self.connect() as db:
            columns={r['name'] for r in db.execute('PRAGMA table_info(users)')}
            if 'avatar' not in columns:db.execute("ALTER TABLE users ADD COLUMN avatar TEXT NOT NULL DEFAULT 'gojo'")
            if 'photo' not in columns:db.execute("ALTER TABLE users ADD COLUMN photo TEXT NOT NULL DEFAULT ''")
            db.execute('CREATE TABLE IF NOT EXISTS workspaces(user_id INTEGER PRIMARY KEY REFERENCES users(id),legacy INTEGER NOT NULL DEFAULT 0)')
            db.execute('CREATE TABLE IF NOT EXISTS remembered_sessions(token_hash TEXT PRIMARY KEY,user_id INTEGER NOT NULL REFERENCES users(id),password_stamp TEXT NOT NULL)')
    def remember(self,uid):
        from ..platform_win import write_secret
        token=secrets.token_urlsafe(32);digest=hashlib.sha256(token.encode()).hexdigest()
        with self.connect() as db:
            user=db.execute('SELECT digest FROM users WHERE id=?',(uid,)).fetchone()
            if not user:raise ValueError('login_required')
            db.execute('DELETE FROM remembered_sessions')
            db.execute('INSERT INTO remembered_sessions VALUES(?,?,?)',(digest,uid,user['digest']))
        target=self.root/'account-session.bin';temporary=target.with_suffix('.tmp')
        try:
            write_secret(temporary,json.dumps(dict(token=token)))
            temporary.replace(target)
        except Exception:
            with self.connect() as db:db.execute('DELETE FROM remembered_sessions WHERE token_hash=?',(digest,))
            temporary.unlink(missing_ok=True)
            raise ValueError('session_save_failed')
    def remembered(self):
        from ..platform_win import read_secret
        try:
            token=json.loads(read_secret(self.root/'account-session.bin'))['token']
            if not isinstance(token,str) or not 30<=len(token)<=128:return None
            digest=hashlib.sha256(token.encode()).hexdigest()
            with self.connect() as db:
                row=db.execute('SELECT s.user_id,s.password_stamp,u.digest FROM remembered_sessions s JOIN users u ON u.id=s.user_id WHERE s.token_hash=?',(digest,)).fetchone()
            return row['user_id'] if row and hmac.compare_digest(row['password_stamp'],row['digest']) else None
        except (OSError,ValueError,KeyError,TypeError):return None
    def forget(self):
        with self.connect() as db:db.execute('DELETE FROM remembered_sessions')
        (self.root/'account-session.bin').unlink(missing_ok=True)
    def register(self,*args,**kwargs):
        uid=super().register(*args,**kwargs)
        self.workspace(uid)
        return uid
    def workspace(self,uid):
        self.profile(uid)
        with self.connect() as db:
            db.execute('BEGIN IMMEDIATE')
            row=db.execute('SELECT legacy FROM workspaces WHERE user_id=?',(uid,)).fetchone()
            if row is None:
                # The earliest registered identity owns the pre-account installation.
                first=db.execute('SELECT MIN(id) FROM users').fetchone()[0]
                db.execute('INSERT INTO workspaces(user_id,legacy) VALUES(?,?)',(uid,int(uid==first)))
                legacy=uid==first
            else:legacy=bool(row['legacy'])
        target=self.root if legacy else self.root/'profiles'/str(uid)
        target.mkdir(parents=True,exist_ok=True)
        return target,legacy
    def profile(self,uid):
        result=super().profile(uid)
        with self.connect() as db:
            columns={r['name'] for r in db.execute('PRAGMA table_info(users)')}
            result['avatar']=db.execute('SELECT avatar FROM users WHERE id=?',(uid,)).fetchone()[0] if 'avatar' in columns else 'gojo'
            result['photo']=db.execute('SELECT photo FROM users WHERE id=?',(uid,)).fetchone()[0] if 'photo' in columns else ''
        return result
    def set_avatar(self,uid,avatar):
        from .skin_catalog import ANIME_SKINS
        if avatar not in ANIME_SKINS:raise ValueError('avatar_invalid')
        self.profile(uid)
        with self.connect() as db:db.execute('UPDATE users SET avatar=? WHERE id=?',(avatar,uid))
        self.audit(uid,'profile','Anime avatar updated',{})
    def set_photo(self,uid,path):
        self.profile(uid)
        target=self.root/'account-avatars'/f'{uid}.png'
        if path:
            from PySide6.QtGui import QImageReader
            from PySide6.QtCore import QSize,Qt
            source=Path(path)
            if not source.is_file() or source.stat().st_size>10*1024*1024:raise ValueError('photo_invalid')
            reader=QImageReader(str(source));reader.setAutoTransform(True)
            size=reader.size()
            if not size.isValid() or size.width()*size.height()>40000000:raise ValueError('photo_invalid')
            reader.setScaledSize(size.scaled(QSize(384,384),Qt.KeepAspectRatio))
            image=reader.read()
            if image.isNull():raise ValueError('photo_invalid')
            target.parent.mkdir(parents=True,exist_ok=True)
            if not image.save(str(target),'PNG'):raise ValueError('photo_invalid')
        with self.connect() as db:db.execute('UPDATE users SET photo=? WHERE id=?',(str(target) if path else '',uid))
        self.audit(uid,'profile','Profile photo updated',{})
    def mail_password(self,uid,value=None):
        import keyring
        key=hashlib.sha256(str(self.root).encode()).hexdigest()[:20]+':'+str(uid)
        if value is not None:keyring.set_password('Kaito.Accounts.SMTP',key,value)
        return keyring.get_password('Kaito.Accounts.SMTP',key) or ''
    def request_reset(self,email):
        from .academic_reports import send_mail
        request=self.prepare_reset(email)
        if not request:return
        cfg=self.preferences(request['uid'])['smtp']
        if not cfg:raise ValueError('smtp_required')
        try:send_mail(cfg,self.mail_password(request['uid']),request['email'],'Kaito — password reset','Код / Код / Code: '+request['code']+'\n10 минут / 10 minutes.')
        except Exception:raise ValueError('mail_failed')
        self.activate_reset(request['uid'],request['salt'])

def activate(store,uid):
    global ACTIVE
    workspace,legacy=store.workspace(uid)
    ACTIVE=dict(store=store,uid=uid,root=store.root,workspace=workspace,legacy=legacy)
    os.environ['DOAI_DATA_DIR']=str(workspace)
    # Services already use data_dir for files. Namespace app-owned keyring entries
    # too, so a second app account cannot inherit the first account's API tokens.
    import keyring
    if not hasattr(keyring,'_kaito_original'):
        keyring._kaito_original={name:getattr(keyring,name) for name in ('get_password','set_password','delete_password')}
    prefix='' if legacy else 'Kaito.Account.'+hashlib.sha256(str(store.root).encode()).hexdigest()[:12]+'.'+str(uid)+'.'
    for name,original in keyring._kaito_original.items():
        def wrapped(service,*args,_original=original,**kwargs):
            scoped=service if service=='Kaito.Accounts.SMTP' else prefix+service
            return _original(scoped,*args,**kwargs)
        setattr(keyring,name,wrapped)
    return ACTIVE
