"""Opt-in real-account check: close Kaito first. Plays two muted playlist endings.
Uses the current Yandex profile; pauses playback on exit. Network required."""
import sys,time,json
sys.path[:0]=['.deps','.']
from PySide6.QtCore import QObject,Signal,Qt
from PySide6.QtWidgets import QApplication
from PySide6.QtTest import QTest
from doai.config import load_config
from doai.services.yandex_music import YandexMusic
QApplication.setAttribute(Qt.AA_ShareOpenGLContexts);app=QApplication([]);app.setQuitOnLastWindowClosed(False)
class B(QObject):
 changed=Signal();mediaChanged=Signal();config=load_config();tab='home'
b=B();h=YandexMusic(b)
def wait(test,seconds=30):
 end=time.monotonic()+seconds
 while not test() and time.monotonic()<end:QTest.qWait(100)
 return bool(test())
try:
 h.set_panel_visible(True);h.open();h.view.page().setAudioMuted(True)
 assert wait(lambda:h.catalog_ready),'Player did not load'
 h.browse('search',{'query':'ABBA'})
 assert wait(lambda:any(r['kind']=='playlist' and 'abba' in r['title'].lower() for r in h.rows)),'Search playlist missing'
 QTest.qWait(3500);print('Search ready',[(r['title'],r['id']) for r in h.rows if r['kind']=='playlist'],flush=True)
 playlist=next(r for r in h.rows if r['kind']=='playlist' and 'abba' in r['title'].lower());h.browse('select',{'id':playlist['id']})
 ok=wait(lambda:len([r for r in h.rows if r['kind']=='track'])>=3,90);print('Catalog',h.catalog_title,[(r['kind'],r['title']) for r in h.rows],flush=True);assert ok,'Playlist tracks missing'
 print('Playlist ready',flush=True)
 rows=[dict(r) for r in h.rows if r['kind']=='track']
 h.browse('select',{'id':rows[0]['id']})
 assert wait(lambda:h.track.get('playing') and h.track.get('duration',0)>5),'First track failed'
 h.set_panel_visible(False)
 for index in range(2):
  QTest.qWait(4000)
  assert wait(lambda:h.track.get('playing') and h.track.get('position',0)>1 and h.track.get('duration',0)>5,10),'Track not settled'
  title=h.track['title'];duration=h.track['duration']
  assert title==rows[index]['title'],('Unexpected order',index)
  h.control('seek',duration-2,title)
  assert wait(lambda:h.track.get('position',0)>=duration-4 or h.track.get('title')!=title,5),'Seek not applied'
  changed=wait(lambda:h.track.get('title')!=title and h.track.get('playing'),20)
  print(json.dumps(dict(transition=index+1,advanced=changed,expected=rows[index+1]['title'],actual=h.track.get('title'),hidden=not h.panel_visible,frozen=h.frozen)),flush=True)
  if not changed:
   h.view.page().runJavaScript("JSON.stringify({buttons:[...document.querySelectorAll('button[aria-label]')].filter(x=>/повтор|случайн|следующ/i.test(x.ariaLabel)).map(x=>({label:x.ariaLabel,pressed:x.getAttribute('aria-pressed'),test:x.getAttribute('data-test-id')})),text:document.body.innerText.slice(-350)})",print);QTest.qWait(500)
  assert changed and h.track['title']==rows[index+1]['title'],'Auto advance failed'
 assert not h.frozen
 print('PASS two natural endings advance in playlist order while hidden',flush=True)
finally:
 h.control('pause');QTest.qWait(500);h.close()




