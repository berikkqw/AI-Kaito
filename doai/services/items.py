"""SQLite collections for clipboard and inbox; each read/write uses its own connection."""
import json
import sqlite3
import threading
import uuid
import time


class ItemStore:
    def __init__(self,path):
        self.path=path;self.lock=threading.RLock()
        with sqlite3.connect(path) as db:
            db.execute('CREATE TABLE IF NOT EXISTS items(id TEXT PRIMARY KEY, kind TEXT, updated REAL, body TEXT)')

    def rows(self,kind):
        with self.lock,sqlite3.connect(self.path) as db:
            return [json.loads(r[0]) for r in db.execute('SELECT body FROM items WHERE kind=? ORDER BY updated DESC',(kind,))]

    def put(self,kind,item,limit=100):
        with self.lock,sqlite3.connect(self.path) as db:
            rows=[json.loads(r[0]) for r in db.execute('SELECT body FROM items WHERE kind=? ORDER BY updated DESC',(kind,))]
            if len(rows)>=limit and all(r.get('pinned') for r in rows) and not item.get('id'):return None
            value=dict(item,id=item.get('id') or str(uuid.uuid4()))
            db.execute('INSERT OR REPLACE INTO items VALUES(?,?,?,?)',(value['id'],kind,time.time(),json.dumps(value,ensure_ascii=False)))
            rows=[json.loads(r[0]) for r in db.execute('SELECT body FROM items WHERE kind=? ORDER BY updated DESC',(kind,))]
            excess=max(0,len(rows)-limit)
            for row in reversed(rows):
                if excess and not row.get('pinned'):
                    db.execute('DELETE FROM items WHERE id=?',(row['id'],));excess-=1
            return value

    def clear(self,kind):
        with self.lock,sqlite3.connect(self.path) as db:db.execute('DELETE FROM items WHERE kind=?',(kind,))
