"""Native music playback and a local library; no Spotify account/session scraping."""
import copy
import hashlib
import json
import os
import random
import threading
import urllib.request
from pathlib import Path
from urllib.parse import urlparse
from PySide6.QtCore import QObject,Property,Signal,QTimer,QUrl

EXTENSIONS={'.mp3','.flac','.wav','.ogg','.opus','.m4a','.aac','.wma'}
RADIO=[dict(id='radio:'+key,title=title,artist='SomaFM',kind='radio',source='https://somafm.com/'+key+'.pls',favorite=False)
       for key,title in [('groovesalad','Groove Salad'),('dronezone','Drone Zone'),('indiepop','Indie Pop Rocks!')]]

class MusicLibrary:
    def __init__(self,path):
        self.path=Path(path);self.lock=threading.RLock();self.rows=copy.deepcopy(RADIO)
        try:
            if self.path.stat().st_size>2*1024*1024:return
            stored=json.loads(self.path.read_text(encoding='utf-8'))
            if not isinstance(stored,list):return
            seen={r['id'] for r in self.rows}
            for item in stored[:503]:
                if not isinstance(item,dict):continue
                radio=next((r for r in self.rows if r['id']==item.get('id')),None)
                if radio:radio['favorite']=item.get('favorite') is True;continue
                path=Path(str(item.get('source','')))
                if item.get('kind')!='file' or not path.is_absolute() or str(path).startswith(('\\\\','//')) or path.suffix.lower() not in EXTENSIONS:continue
                identifier='file:'+hashlib.sha256(os.path.normcase(str(path)).encode()).hexdigest()[:24]
                if identifier not in seen:
                    self.rows.append(dict(id=identifier,title=path.stem,artist='',kind='file',source=str(path),favorite=item.get('favorite') is True));seen.add(identifier)
        except (OSError,ValueError,TypeError):pass

    def snapshot(self):
        with self.lock:return copy.deepcopy(self.rows)

    def _save(self):
        self.path.parent.mkdir(parents=True,exist_ok=True)
        temporary=self.path.with_suffix('.tmp')
        temporary.write_text(json.dumps(self.rows,ensure_ascii=False),encoding='utf-8');temporary.replace(self.path)

    def add(self,urls):
        with self.lock:
            seen={r['id'] for r in self.rows}
            for value in list(urls)[:500]:
                url=QUrl(str(value))
                if not url.isLocalFile() or url.host():continue
                path=Path(url.toLocalFile())
                if not path.is_file() or path.suffix.lower() not in EXTENSIONS:continue
                path=path.resolve();identifier='file:'+hashlib.sha256(os.path.normcase(str(path)).encode()).hexdigest()[:24]
                if identifier in seen or len(self.rows)>=503:continue
                self.rows.append(dict(id=identifier,title=path.stem,artist='',kind='file',source=str(path),favorite=False));seen.add(identifier)
            self._save();return self.snapshot()

    def favorite(self,identifier):
        with self.lock:
            for row in self.rows:
                if row['id']==identifier:row['favorite']=not row['favorite']
            self._save();return self.snapshot()

    def remove(self,identifier):
        with self.lock:
            self.rows=[r for r in self.rows if r['id']!=identifier or r['kind']=='radio']
            self._save();return self.snapshot()

    def resolve(self,identifier):
        row=next((r for r in self.snapshot() if r['id']==identifier),None)
        if not row:raise ValueError('music_missing')
        if row['kind']=='file':
            if not Path(row['source']).is_file():raise ValueError('music_missing')
            return row,QUrl.fromLocalFile(row['source']).toString()
        # These are public broadcaster playlists, fetched only after the user presses Play.
        request=urllib.request.Request(row['source'],headers={'User-Agent':'DoAI/0.12 (desktop radio player)'})
        with urllib.request.urlopen(request,timeout=10) as response:
            raw=response.read(16385)
        if len(raw)>16384:raise ValueError('music_error')
        for line in raw.decode('utf-8',errors='replace').splitlines():
            if line.lower().startswith('file') and '=' in line:
                url=line.split('=',1)[1].strip();parsed=urlparse(url)
                if parsed.scheme in ('https','http') and (parsed.hostname or '').endswith('.somafm.com') and not parsed.username and not parsed.password:
                    return row,url
        raise ValueError('music_error')

class MusicPlayer(QObject):
    changed=Signal()
    advance=Signal(int)
    def __init__(self,parent=None):
        super().__init__(parent);self.player=None;self.output=None;self.row={};self.queue=[]
        self.loading=False;self.resolving=False;self.error='';self.shuffle=False;self.repeat=False;self.volume=50
        self.timer=QTimer(self);self.timer.setInterval(300);self.timer.timeout.connect(self.changed.emit)

    def ensure_player(self):
        if self.player:return
        from PySide6.QtMultimedia import QMediaPlayer,QAudioOutput
        self.output=QAudioOutput(self);self.output.setVolume(self.volume/100)
        self.player=QMediaPlayer(self);self.player.setAudioOutput(self.output)
        self.player.playbackStateChanged.connect(self.playback_changed)
        self.player.mediaStatusChanged.connect(self.status_changed)
        self.player.errorOccurred.connect(self.failed)
        self.player.metaDataChanged.connect(self.changed.emit)
        self.player.durationChanged.connect(lambda *_:self.changed.emit())

    def playback_changed(self,state):
        if int(state.value)==1:self.timer.start()
        else:self.timer.stop()
        self.changed.emit()

    def status_changed(self,status):
        from PySide6.QtMultimedia import QMediaPlayer
        self.loading=status in (QMediaPlayer.LoadingMedia,QMediaPlayer.StalledMedia,QMediaPlayer.BufferingMedia)
        if status==QMediaPlayer.EndOfMedia:
            if self.repeat:self.player.setPosition(0);self.player.play()
            elif self.row.get('id') in self.queue and self.queue.index(self.row['id'])<len(self.queue)-1:self.advance.emit(1)
        self.changed.emit()

    def failed(self,*args):
        self.loading=False;self.resolving=False;self.error='music_error';self.timer.stop();self.changed.emit()

    def prepare(self):
        if self.player:self.player.stop()
        self.loading=True;self.resolving=True;self.error='';self.changed.emit()

    def play(self,row,url):
        self.ensure_player();self.row=dict(row);self.loading=True;self.resolving=False;self.error=''
        self.player.setSource(QUrl(url));self.player.play();self.changed.emit()

    def command(self,action,value=0):
        if action=='shuffle':self.shuffle=not self.shuffle
        elif action=='repeat':self.repeat=not self.repeat
        elif action=='volume':
            self.volume=max(0,min(100,int(value)))
            if self.output:self.output.setVolume(self.volume/100)
        elif action=='stop':
            if self.player:self.player.stop()
            self.loading=False;self.resolving=False
        elif self.player and not self.resolving:
            if action=='toggle':self.player.pause() if self.player.isPlaying() else self.player.play()
            elif action=='seek' and self.player.isSeekable():self.player.setPosition(max(0,min(self.player.duration(),int(float(value)*1000))))
        self.changed.emit()

    def adjacent(self,direction):
        if not self.queue:return ''
        current=self.row.get('id','')
        if self.shuffle and len(self.queue)>1:return random.choice([i for i in self.queue if i!=current])
        index=self.queue.index(current) if current in self.queue else -1
        return self.queue[(index+direction)%len(self.queue)]

    @Property('QVariantMap',notify=changed)
    def state(self):
        player=self.player
        return dict(id=self.row.get('id',''),title=self.row.get('title',''),artist=self.row.get('artist',''),kind=self.row.get('kind',''),
                    playing=bool(player and player.isPlaying()),position=player.position()/1000 if player else 0,
                    duration=player.duration()/1000 if player else 0,seekable=bool(player and player.isSeekable()),
                    loading=self.loading,error=self.error,volume=self.volume,shuffle=self.shuffle,repeat=self.repeat)

    def close(self):
        self.timer.stop()
        if self.player:
            self.player.stop();self.player.setSource(QUrl())


def smoke_test():
    """Exercise the packaged audio backend using muted, synthetic silence."""
    import time,wave
    from PySide6.QtWidgets import QApplication
    from ..config import data_dir
    app=QApplication([]);app.setQuitOnLastWindowClosed(False)
    file=data_dir()/'music-smoke.wav'
    with wave.open(str(file),'wb') as output:
        output.setnchannels(1);output.setsampwidth(2);output.setframerate(16000);output.writeframes(b'\0\0'*64000)
    player=MusicPlayer();player.ensure_player();player.output.setMuted(True)
    player.play(dict(id='smoke',title='Silence'),QUrl.fromLocalFile(str(file)).toString())
    started=time.monotonic();phase=[0];result={}
    timer=QTimer();timer.setInterval(100)
    def check():
        state=player.state
        if state['error'] or time.monotonic()-started>12:
            result.update(passed=False,error=state['error'] or 'timeout');timer.stop();player.close();app.exit(2)
        elif phase[0]==0 and state['playing'] and state['duration']>=3.9 and state['position']>.1:
            player.command('seek',2);phase[0]=1
        elif phase[0]==1 and state['position']>=1.9:
            player.command('toggle');paused=not player.state['playing']
            player.command('toggle');resumed=player.state['playing']
            result.update(passed=paused and resumed,seek=True,muted=True)
            timer.stop();player.close();app.exit(0 if result['passed'] else 2)
    timer.timeout.connect(check);timer.start();code=app.exec()
    (data_dir()/'music-smoke.json').write_text(json.dumps(result),encoding='utf-8')
    return code
