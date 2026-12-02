import pytest
from doai.services import business_hub as hub

def test_records_and_exact_totals():
 hub.add(dict(kind='income',title='Order',amount='10.15'))
 hub.add(dict(kind='expense',title='Cost',amount='3.10'))
 hub.add(dict(kind='meeting',title='Call',detail='2026-11-05 15:30'))
 hub.add(dict(kind='client',title='A',detail='Phone'))
 state=hub.snapshot()
 assert state['balance']=='7.05' and len(state['rows'])==4

@pytest.mark.parametrize('amount',['NaN','Infinity','-1','0','1.001'])
def test_invalid_money(amount):
 with pytest.raises(ValueError):hub.add(dict(kind='income',title='Test',amount=amount))
 assert not hub.snapshot()['rows']

def test_invalid_date():
 with pytest.raises(ValueError):hub.add(dict(kind='meeting',title='Call',detail='tomorrow'))


def test_chat_summary_and_unrelated_query():
 hub.add(dict(kind='client',title='Айдана',detail='Тапсырыс'))
 assert 'Айдана' in hub.reply('клиенттерді көрсет','kk')
 assert hub.reply('hello','en') is None
 assert '0.00' in hub.reply('show income and expenses','en')
