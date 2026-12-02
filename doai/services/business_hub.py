"""Local work records; no account data or automatic cloud sharing."""
import sqlite3
from decimal import Decimal, InvalidOperation
from datetime import datetime
from ..config import data_dir

def database():
    path=data_dir()/'work-center.sqlite3'
    path.parent.mkdir(parents=True,exist_ok=True)
    db=sqlite3.connect(path)
    db.row_factory=sqlite3.Row
    db.execute('CREATE TABLE IF NOT EXISTS records (id INTEGER PRIMARY KEY, kind TEXT NOT NULL, title TEXT NOT NULL, detail TEXT NOT NULL, amount INTEGER NOT NULL DEFAULT 0)')
    return db

def add(data):
    kind=str(data.get('kind',''));title=str(data.get('title','')).strip();detail=str(data.get('detail','')).strip()
    if kind not in ('meeting','client','income','expense') or not title or len(title)>200 or len(detail)>2000:raise ValueError('Invalid record')
    amount=0
    if kind=='meeting':
        datetime.strptime(detail,'%Y-%m-%d %H:%M')
    if kind in ('income','expense'):
        try:value=Decimal(str(data.get('amount','')).replace(',','.'))
        except InvalidOperation:raise ValueError('Invalid amount')
        if not value.is_finite() or value<=0 or value>Decimal('1000000000000') or value.as_tuple().exponent < -2:raise ValueError('Invalid amount')
        amount=int(value*100)
    with database() as db:
        db.execute('INSERT INTO records(kind,title,detail,amount) VALUES(?,?,?,?)',(kind,title,detail,amount))

def snapshot():
    with database() as db:
        rows=[dict(row) for row in db.execute('SELECT * FROM records ORDER BY id DESC LIMIT 200')]
        totals=dict(db.execute("SELECT kind,SUM(amount) FROM records WHERE kind IN ('income','expense') GROUP BY kind").fetchall())
    for row in rows:row['amountText']=f"{Decimal(row['amount'])/100:.2f}"
    income=totals.get('income',0);expense=totals.get('expense',0)
    return dict(rows=rows,income=f'{Decimal(income)/100:.2f}',expense=f'{Decimal(expense)/100:.2f}',balance=f'{Decimal(income-expense)/100:.2f}')


def reply(text,language):
    key=text.strip(' .!?').casefold()
    groups={'клиенттерді көрсет':'client','покажи клиентов':'client','show clients':'client','кездесулерді көрсет':'meeting','покажи встречи':'meeting','show meetings':'meeting','кіріс шығысты көрсет':'money','покажи доходы и расходы':'money','show income and expenses':'money'}
    kind=groups.get(key)
    if not kind:return None
    state=snapshot()
    if kind=='money':
        labels={'kk':('Кіріс','Шығыс','Баланс'),'ru':('Доход','Расход','Баланс'),'en':('Income','Expense','Balance')}[language]
        return '\n'.join(f'{label}: {state[field]} ₸' for label,field in zip(labels,('income','expense','balance')))
    rows=[row for row in state['rows'] if row['kind']==kind]
    return '\n'.join(row['title']+' — '+row['detail'] for row in rows) or {'kk':'Жазба жоқ.','ru':'Записей нет.','en':'No records.'}[language]
