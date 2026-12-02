"""Exercise the embedded player with synthetic media; optional public-site check."""
import os,sys,time,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'.deps'),str(ROOT)]
out=ROOT/'.test-data/yandex-player';out.mkdir(parents=True,exist_ok=True)
os.environ['DOAI_DATA_DIR']=str(out/'data')
from PySide6.QtCore import QObject,Signal,Qt,QUrl
from PySide6.QtWidgets import QApplication
from PySide6.QtWebEngineCore import QWebEnginePage,QWebEngineProfile,QWebEngineScript
from PySide6.QtTest import QTest
from doai.config import Config
from doai.services.yandex_music import YandexMusic,HOOK,CATALOG,CODEC_HOOK
QApplication.setAttribute(Qt.AA_ShareOpenGLContexts)
app=QApplication([]);app.setQuitOnLastWindowClosed(False)
class Bridge(QObject):
    changed=Signal();mediaChanged=Signal()
    config=Config(language='kk')
b=Bridge();hub=YandexMusic(b)
def wait_until(condition,seconds=15):
    start=time.monotonic()
    while not condition() and time.monotonic()-start<seconds:QTest.qWait(50)
    assert condition(),'Timed out'
def js(page,source):
    values=[];page.runJavaScript('JSON.stringify(eval('+json.dumps(source)+'))',values.append);wait_until(lambda:bool(values));return json.loads(values[0]) if values[0] else None
class EventPage(QWebEnginePage):
    def javaScriptConsoleMessage(self,level,message,line,source):
        if message.startswith('__KAITO_MEDIA__'):hub.receive_media(json.loads(message[len('__KAITO_MEDIA__'):]))
profile=QWebEngineProfile();page=EventPage(profile)
script=QWebEngineScript();script.setSourceCode(CODEC_HOOK+HOOK);script.setInjectionPoint(QWebEngineScript.DocumentCreation);script.setWorldId(QWebEngineScript.MainWorld);page.scripts().insert(script)
loaded=[];page.loadFinished.connect(loaded.append)
page.setHtml('<html><body>Synthetic media test</body></html>',QUrl('https://test.invalid'))
wait_until(lambda:bool(loaded));assert loaded[-1]
assert js(page,"['flac','aac','he-aac','mp3','flac-mp4','aac-mp4','he-aac-mp4'].join(',')")=='mp3'
assert js(page,"['one','two','three','four'].join('|')")=='one|two|three|four'
assert js(page,"Array.prototype.join.call({0:'a',1:'b',length:2},'-')")=='a-b'
js(page,"navigator.mediaSession.metadata=new MediaMetadata({title:'Track A',artist:'Artist A',artwork:[{src:'https://example.org/a.png'}]});navigator.mediaSession.playbackState='playing';navigator.mediaSession.setActionHandler('pause',()=>navigator.mediaSession.playbackState='paused');navigator.mediaSession.setActionHandler('play',()=>navigator.mediaSession.playbackState='playing');navigator.mediaSession.setActionHandler('seekto',e=>navigator.mediaSession.setPositionState({duration:120,position:e.seekTime,playbackRate:1}));window.__kaitoMusic.snapshot();navigator.mediaSession.setPositionState({duration:120,position:10,playbackRate:1});")
state=js(page,'window.__kaitoMusic.snapshot()');assert state['title']=='Track A' and state['playing']
assert hub.track['title']=='Track A' and hub.track['artwork']=='https://example.org/a.png' and hub.track['playing']
assert js(page,"window.__kaitoMusic.command('pause',0)")
assert not js(page,'window.__kaitoMusic.snapshot()')['playing']
assert not hub.track['playing'], 'Pause event must propagate without polling'
assert js(page,"window.__kaitoMusic.command('seek',45)")
assert abs(js(page,'window.__kaitoMusic.snapshot()')['position']-45)<1
js(page,"navigator.mediaSession.metadata=new MediaMetadata({title:'Track B',artist:'Artist B'});")
state=js(page,'window.__kaitoMusic.snapshot()');assert state['title']=='Track B' and state['position']==0 and state['artwork']==''
assert hub.track['title']=='Track B' and hub.track['artwork']=='', 'New track must not retain old cover'
assert js(page,"window.__kaitoMusic.command('play',0)")
assert js(page,'window.__kaitoMusic.snapshot()')['playing']
html='<nav data-test-id="NAVBAR"></nav><div data-test-id="SEARCH_TRACK_CARD"><button data-test-id="PLAY_BUTTON_WITH_COVER" onclick="window.clicked=true"></button><span data-test-id="TRACK_TITLE">Search song</span><span data-test-id="SEPARATED_ARTIST_TITLE">Artist</span></div><div data-test-id="TRACK_PLAYLIST"><button data-test-id="PLAY_BUTTON_WITH_COVER"></button><a data-test-id="TRACK_TITLE" href="/album/1/track/2">Playlist song</a></div><a href="/playlists/lk.sample"></a>'
js(page,'document.body.innerHTML='+json.dumps(html))
catalog=js(page,CATALOG)
assert catalog['ready'] and len(catalog['rows'])==3,catalog
assert [r['kind'] for r in catalog['rows']]==['track','track','playlist']
identifier=catalog['rows'][0]['id']
js(page,'window.__kaitoTargets.get('+json.dumps(identifier)+').querySelector("button").click()')
assert js(page,'window.clicked') is True
js(page,'document.body.innerHTML='+json.dumps('<nav data-test-id="NAVBAR"></nav>'))
assert js(page,CATALOG)['rows']==[]
js(page,"navigator.mediaSession.metadata=new MediaMetadata({title:'Track C',artist:'Artist C'});navigator.mediaSession.setPositionState({duration:200,position:17,playbackRate:1});")
fresh=js(page,'window.__kaitoMusic.snapshot()');assert fresh['duration']==200 and fresh['position']>=17
result={'synthetic_pause_seek_track_change':True,'native_catalog_span_anchor_playlist_and_click':True}

from PySide6.QtWebEngineWidgets import QWebEngineView
view=QWebEngineView();view.setPage(page)
hub.view=view;hub.window=view;hub.rows=[{'id':'sample'}];hub.track={'session':True,'playing':False}
hub.release_if_idle();assert hub.frozen and not hub.poll.isActive()
assert page.lifecycleState()==QWebEnginePage.Frozen
hub.set_panel_visible(True);assert not hub.frozen
assert page.lifecycleState()==QWebEnginePage.Active
hub.poll.stop();hub.view=None;hub.window=None
from shiboken6 import delete
delete(view)
result['hidden_paused_freezes_and_reopens']=True
if '--live' in sys.argv:
    hub.open(login='--login' in sys.argv)
    assert hub.view is not None
    completed=[];hub.view.loadFinished.connect(completed.append)
    wait_until(lambda:bool(completed),50)
    QTest.qWait(2000)
    result.update(public_page_loaded=not bool(hub.error),url=hub.view.url().toString(),title=hub.view.title(),mp3=js(hub.view.page(),"document.createElement('audio').canPlayType('audio/mpeg')"))
    assert not hub.error and hub.view.title(),result
    assert hub.view.grab().save(str(out/'public-player.png'))
    hub.close()
from shiboken6 import delete
delete(page);delete(profile)
(out/'result.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(result,ensure_ascii=False))
