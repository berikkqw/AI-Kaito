"""Account-scoped agent comparisons; SQLite, password hashes, audit and reset codes."""
import hashlib,hmac,json,math,re,secrets,sqlite3,time
from contextlib import contextmanager
from pathlib import Path

def email_address(value):
    value=str(value).strip().casefold()
    if len(value)>254 or not re.fullmatch(r'[^\s@<>\r\n]+@[^\s@<>\r\n]+\.[^\s@<>\r\n]+',value):raise ValueError('email_invalid')
    return value

def password_hash(password,salt=None):
    if not isinstance(password,str) or not 10<=len(password)<=128:raise ValueError('password_length')
    salt=salt or secrets.token_hex(16)
    return salt,hashlib.pbkdf2_hmac('sha256',password.encode(),bytes.fromhex(salt),600000).hex()

def verify(password,salt,digest):
    try:return hmac.compare_digest(password_hash(password,salt)[1],digest)
    except (ValueError,TypeError):return False

def rank_agents(rows,weights):
    keys=('price','latency','quality')
    try:w={k:float(weights.get(k,0)) for k in keys}
    except (ValueError,TypeError,AttributeError):raise ValueError('weights_invalid')
    if any(not math.isfinite(v) or v<0 for v in w.values()) or not math.isfinite(sum(w.values())) or sum(w.values())<=0:raise ValueError('weights_invalid')
    if not rows:raise ValueError('records_empty')
    total=sum(w.values());w={k:v/total for k,v in w.items()}
    limits={k:(min(float(r[k]) for r in rows),max(float(r[k]) for r in rows)) for k in keys}
    result=[]
    for row in rows:
        parts={}
        for k in keys:
            low,high=limits[k];v=float(row[k])
            if not math.isfinite(v):raise ValueError('number_invalid')
            score=1 if high==low else (v-low)/(high-low) if k=='quality' else (high-v)/(high-low)
            parts[k]=round(score*w[k]*100,6)
        result.append(dict(row,score=round(sum(parts.values()),4),contributions=parts))
    result.sort(key=lambda r:(-r['score'],r['name'].casefold(),r['id']))
    return dict(rows=result,weights=w,winners=[r['id'] for r in result if abs(r['score']-result[0]['score'])<.0001],method='Weighted normalized sum',count=len(rows),averageQuality=sum(r['quality'] for r in rows)/len(rows),averagePrice=sum(r['price'] for r in rows)/len(rows),averageLatency=sum(r['latency'] for r in rows)/len(rows))

def intelligent_search(rows,query):
    """Explainable TF-IDF cosine retrieval over names and notes, computed locally."""
    def tokens(text):return re.findall(r'\w+',str(text).casefold(),re.UNICODE)
    query=tokens(query)
    if not query:return rows
    docs=[tokens(r['name']+' '+r['notes']) for r in rows];vocab=set(query)
    for doc in docs:vocab.update(doc)
    idf={word:math.log((len(docs)+1)/(1+sum(word in doc for doc in docs)))+1 for word in vocab}
    def vector(words):return {w:words.count(w)*idf[w] for w in set(words)}
    q=vector(query);qnorm=math.sqrt(sum(v*v for v in q.values()));scored=[]
    for row,doc in zip(rows,docs):
        v=vector(doc);norm=math.sqrt(sum(n*n for n in v.values()));score=sum(n*v.get(k,0) for k,n in q.items())/(qnorm*norm) if norm and qnorm else 0
        if score:scored.append(dict(row,relevance=round(score,5)))
    return sorted(scored,key=lambda r:-r['relevance'])

class AcademicStore:
    def __init__(self,path):
        self.path=Path(path);self.path.parent.mkdir(parents=True,exist_ok=True)
        with self.connect() as db:
            db.executescript('''
            CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY,name TEXT NOT NULL,email TEXT NOT NULL UNIQUE,salt TEXT NOT NULL,digest TEXT NOT NULL,bio TEXT NOT NULL DEFAULT '',failures INTEGER NOT NULL DEFAULT 0,locked_until REAL NOT NULL DEFAULT 0);
            CREATE TABLE IF NOT EXISTS agents(id INTEGER PRIMARY KEY,user_id INTEGER NOT NULL REFERENCES users(id),name TEXT NOT NULL,price REAL NOT NULL,latency REAL NOT NULL,quality REAL NOT NULL,notes TEXT NOT NULL,category TEXT NOT NULL,updated REAL NOT NULL);
            CREATE TABLE IF NOT EXISTS history(id INTEGER PRIMARY KEY,user_id INTEGER NOT NULL REFERENCES users(id),created REAL NOT NULL,kind TEXT NOT NULL,title TEXT NOT NULL,payload TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS resets(user_id INTEGER PRIMARY KEY REFERENCES users(id),salt TEXT NOT NULL,digest TEXT NOT NULL,expires REAL NOT NULL,attempts INTEGER NOT NULL DEFAULT 0,sent REAL NOT NULL,active INTEGER NOT NULL DEFAULT 0);
            CREATE TABLE IF NOT EXISTS preferences(user_id INTEGER PRIMARY KEY REFERENCES users(id),weights TEXT NOT NULL DEFAULT '{"price":1,"latency":1,"quality":1}',smtp TEXT NOT NULL DEFAULT '{}');
            CREATE INDEX IF NOT EXISTS agent_owner ON agents(user_id);
            CREATE INDEX IF NOT EXISTS history_owner ON history(user_id,created);
            ''')
    @contextmanager
    def connect(self):
        db=sqlite3.connect(self.path,timeout=10);db.row_factory=sqlite3.Row;db.execute('PRAGMA foreign_keys=ON')
        try:
            with db:yield db
        finally:db.close()
    def register(self,name,email,password,confirmation):
        name=str(name).strip();email=email_address(email)
        if not name or len(name)>100:raise ValueError('name_invalid')
        if password!=confirmation:raise ValueError('password_mismatch')
        salt,digest=password_hash(password)
        try:
            with self.connect() as db:
                uid=db.execute('INSERT INTO users(name,email,salt,digest) VALUES(?,?,?,?)',(name,email,salt,digest)).lastrowid
                db.execute('INSERT INTO preferences(user_id) VALUES(?)',(uid,))
        except sqlite3.IntegrityError:raise ValueError('email_exists')
        self.audit(uid,'account','Registered',{});return uid
    def login(self,email,password,now=None):
        email=email_address(email);now=time.time() if now is None else now
        with self.connect() as db:
            row=db.execute('SELECT * FROM users WHERE email=?',(email,)).fetchone()
            if not row:
                password_hash('constant-dummy-password');raise ValueError('login_invalid')
            if row['locked_until']>now:raise ValueError('login_locked')
            good=verify(password,row['salt'],row['digest'])
            if not good:
                failures=row['failures']+1;db.execute('UPDATE users SET failures=?,locked_until=? WHERE id=?',(failures,now+300 if failures>=5 else 0,row['id']))
            else:db.execute('UPDATE users SET failures=0,locked_until=0 WHERE id=?',(row['id'],))
        if not good:raise ValueError('login_invalid')
        self.audit(row['id'],'account','Signed in',{});return row['id']
    def profile(self,uid):
        with self.connect() as db:row=db.execute('SELECT id,name,email,bio FROM users WHERE id=?',(uid,)).fetchone()
        if not row:raise ValueError('login_required')
        return dict(row)
    def update_profile(self,uid,name,email,bio,password):
        name=str(name).strip();email=email_address(email);bio=str(bio).strip()
        if not name or len(name)>100 or len(bio)>1000:raise ValueError('name_invalid')
        with self.connect() as db:
            row=db.execute('SELECT * FROM users WHERE id=?',(uid,)).fetchone()
            if not row:raise ValueError('login_required')
            if email!=row['email'] and not verify(password,row['salt'],row['digest']):raise ValueError('login_invalid')
            try:db.execute('UPDATE users SET name=?,email=?,bio=? WHERE id=?',(name,email,bio,uid))
            except sqlite3.IntegrityError:raise ValueError('email_exists')
        self.audit(uid,'profile','Profile updated',{})
    def change_password(self,uid,old,new,confirmation):
        if new!=confirmation:raise ValueError('password_mismatch')
        salt,digest=password_hash(new)
        with self.connect() as db:
            row=db.execute('SELECT * FROM users WHERE id=?',(uid,)).fetchone()
            if not row or not verify(old,row['salt'],row['digest']):raise ValueError('login_invalid')
            db.execute('UPDATE users SET salt=?,digest=?,failures=0,locked_until=0 WHERE id=?',(salt,digest,uid));db.execute('DELETE FROM resets WHERE user_id=?',(uid,))
        self.audit(uid,'account','Password changed',{})
    def prepare_reset(self,email,now=None):
        email=email_address(email);now=time.time() if now is None else now
        with self.connect() as db:
            row=db.execute('SELECT id FROM users WHERE email=?',(email,)).fetchone()
            if not row:return None
            previous=db.execute('SELECT sent FROM resets WHERE user_id=?',(row['id'],)).fetchone()
            if previous and now-previous['sent']<60:raise ValueError('reset_wait')
            code=str(secrets.randbelow(100000000)).zfill(8);salt,digest=password_hash('reset:'+code)
            db.execute('INSERT OR REPLACE INTO resets(user_id,salt,digest,expires,attempts,sent,active) VALUES(?,?,?,?,0,?,0)',(row['id'],salt,digest,now+600,now))
        return dict(uid=row['id'],email=email,code=code,salt=salt)
    def activate_reset(self,uid,salt):
        with self.connect() as db:db.execute('UPDATE resets SET active=1 WHERE user_id=? AND salt=?',(uid,salt))
    def reset_password(self,email,code,password,confirmation,now=None):
        if password!=confirmation:raise ValueError('password_mismatch')
        salt,digest=password_hash(password);now=time.time() if now is None else now
        with self.connect() as db:
            db.execute('BEGIN IMMEDIATE')
            row=db.execute('SELECT resets.* FROM resets JOIN users ON users.id=resets.user_id WHERE users.email=?',(email_address(email),)).fetchone()
            good=bool(row and row['active'] and row['expires']>=now and row['attempts']<5 and verify('reset:'+str(code),row['salt'],row['digest']))
            if row:db.execute('UPDATE resets SET attempts=attempts+1 WHERE user_id=?',(row['user_id'],))
            if good:
                db.execute('UPDATE users SET salt=?,digest=?,failures=0,locked_until=0 WHERE id=?',(salt,digest,row['user_id']));db.execute('DELETE FROM resets WHERE user_id=?',(row['user_id'],))
        if not good:raise ValueError('reset_invalid')
    def agents(self,uid,query='',category='',sort='name'):
        self.profile(uid)
        with self.connect() as db:rows=[dict(r) for r in db.execute('SELECT * FROM agents WHERE user_id=?',(uid,))]
        if query:rows=[r for r in rows if query.casefold() in (r['name']+' '+r['notes']).casefold()]
        if category:rows=[r for r in rows if r['category']==category]
        key=sort if sort in ('name','price','latency','quality') else 'name'
        return sorted(rows,key=lambda r:r[key].casefold() if key=='name' else r[key],reverse=key=='quality')
    def save_agent(self,uid,data):
        self.profile(uid);name=str(data.get('name','')).strip();notes=str(data.get('notes','')).strip();category=str(data.get('category','')).strip()[:40]
        if not name or len(name)>120 or len(notes)>2000:raise ValueError('name_invalid')
        try:values=[float(str(data[k]).replace(',','.')) for k in ('price','latency','quality')]
        except (KeyError,ValueError,TypeError):raise ValueError('number_invalid')
        if any(not math.isfinite(v) or v<0 or v>1e9 for v in values) or values[2]>100:raise ValueError('number_invalid')
        with self.connect() as db:
            if data.get('id'):
                count=db.execute('UPDATE agents SET name=?,price=?,latency=?,quality=?,notes=?,category=?,updated=? WHERE id=? AND user_id=?',(name,*values,notes,category,time.time(),int(data['id']),uid)).rowcount
                if not count:raise ValueError('record_missing')
            else:db.execute('INSERT INTO agents(user_id,name,price,latency,quality,notes,category,updated) VALUES(?,?,?,?,?,?,?,?)',(uid,name,*values,notes,category,time.time()))
        self.audit(uid,'record','Agent saved',dict(name=name))
    def delete_agent(self,uid,identifier):
        self.profile(uid)
        with self.connect() as db:count=db.execute('DELETE FROM agents WHERE id=? AND user_id=?',(identifier,uid)).rowcount
        if not count:raise ValueError('record_missing')
        self.audit(uid,'record','Agent deleted',dict(id=identifier))
    def preferences(self,uid):
        self.profile(uid)
        with self.connect() as db:r=db.execute('SELECT * FROM preferences WHERE user_id=?',(uid,)).fetchone()
        return dict(weights=json.loads(r['weights']),smtp=json.loads(r['smtp']))
    def set_preference(self,uid,kind,value):
        if kind not in ('weights','smtp'):raise ValueError('invalid_settings')
        self.profile(uid)
        with self.connect() as db:db.execute('UPDATE preferences SET '+kind+'=? WHERE user_id=?',(json.dumps(value,ensure_ascii=False),uid))
    def audit(self,uid,kind,title,payload):
        with self.connect() as db:db.execute('INSERT INTO history(user_id,created,kind,title,payload) VALUES(?,?,?,?,?)',(uid,time.time(),kind,title,json.dumps(payload,ensure_ascii=False)))
    def history(self,uid,query='',kind=''):
        self.profile(uid)
        with self.connect() as db:rows=[dict(r) for r in db.execute('SELECT * FROM history WHERE user_id=? ORDER BY id DESC LIMIT 500',(uid,))]
        return [dict(r,payload=json.loads(r['payload'])) for r in rows if (not kind or r['kind']==kind) and (not query or query.casefold() in (r['title']+' '+r['payload']).casefold())]
