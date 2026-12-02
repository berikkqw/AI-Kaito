"""Local reference import and asynchronous playback of cloned speech."""
import hashlib
import json
from pathlib import Path
import re
import shutil
import sys
import uuid
import wave
from PySide6.QtCore import QObject,QProcess,QProcessEnvironment,QTimer,QUrl,Signal

def runtime_dir():
    root=Path(sys.executable).parent if getattr(sys,'frozen',False) else Path(__file__).resolve().parents[2]
    return root/'voice-runtime'

def import_reference(url,directory):
    """Decode only a user-selected local file; retain at most 30 seconds."""
    import av
    import numpy as np
    source=QUrl(str(url))
    if not source.isLocalFile() or source.host():raise ValueError('voice_clone_sample_error')
    path=Path(source.toLocalFile())
    if not path.is_absolute() or str(path).startswith(('\\\\','//')) or not path.is_file() or path.stat().st_size>64*1024*1024:raise ValueError('voice_clone_sample_error')
    chunks=[];samples=0;limit=22050*30
    with av.open(str(path)) as container:
        if not container.streams.audio:raise ValueError('voice_clone_sample_error')
        resampler=av.AudioResampler(format='s16',layout='mono',rate=22050)
        for frame in container.decode(audio=0):
            for converted in resampler.resample(frame):
                value=converted.to_ndarray().reshape(-1)[:limit-samples]
                chunks.append(value);samples+=len(value)
            if samples>=limit:break
    if samples<22050*3:raise ValueError('voice_clone_sample_length')
    audio=np.concatenate(chunks).astype('<i2');floating=audio.astype(np.float32)/32768
    if float(np.sqrt(np.mean(floating*floating)))<.003:raise ValueError('voice_clone_sample_silent')
    directory=Path(directory);directory.mkdir(parents=True,exist_ok=True)
    name=hashlib.sha256(audio.tobytes()).hexdigest()[:24]+'.wav';target=directory/name
    temporary=target.with_suffix('.tmp')
    with wave.open(str(temporary),'wb') as output:
        output.setnchannels(1);output.setsampwidth(2);output.setframerate(22050);output.writeframes(audio.tobytes())
    temporary.replace(target)
    return dict(file=name,name=path.stem[:48],seconds=round(samples/22050,1))

class CloneSpeech(QObject):
    phaseChanged=Signal(str)
    levelChanged=Signal(float)
    visemeChanged=Signal(float,float,float)
    done=Signal(bool)
    failed=Signal(str)

    def __init__(self,directory,parent=None):
        super().__init__(parent);self.directory=Path(directory);self.runtime=runtime_dir()
        self.process=None;self.player=None;self.output=None;self.buffer_output=None;self.level=0.0;self.active=False;self.identifier=''
        self.queue=[];self.generating=False;self.playing=False;self.jobdir=None;self.muted=False
        self.timeout=QTimer(self);self.timeout.setSingleShot(True);self.timeout.setInterval(90000)
        self.timeout.timeout.connect(lambda:self.error('voice_clone_timeout'))
        self.idle=QTimer(self);self.idle.setSingleShot(True);self.idle.setInterval(120000);self.idle.timeout.connect(self.release)

    @property
    def available(self):
        files=['python.exe','engine/worker.py','models/openvoice/converter/checkpoint.pth']+[f'models/{language}/model.safetensors' for language in ('kk','ru','en')]
        return all((self.runtime/file).is_file() for file in files)

    def audio(self):
        if self.player:return
        from PySide6.QtMultimedia import QMediaPlayer,QAudioOutput,QAudioBufferOutput
        self.output=QAudioOutput(self);self.output.setMuted(self.muted)
        self.player=QMediaPlayer(self);self.player.setAudioOutput(self.output)
        self.buffer_output=QAudioBufferOutput(self);self.player.setAudioBufferOutput(self.buffer_output)
        self.buffer_output.audioBufferReceived.connect(self.audio_buffer)
        self.player.mediaStatusChanged.connect(self.media_status)
        self.player.errorOccurred.connect(lambda *_:self.error('voice_clone_error'))
        self.player.playbackStateChanged.connect(lambda state:self.phaseChanged.emit('speaking') if self.active and state==QMediaPlayer.PlayingState else None)

    def audio_buffer(self,buffer):
        if not self.active or not self.playing:return
        from .natural_voice import pcm_level,acoustic_viseme
        measured=pcm_level(buffer.constData(),buffer.format().sampleFormat()) if buffer.isValid() else 0.0
        self.level=measured if measured>self.level else self.level*.4+measured*.6
        self.levelChanged.emit(self.level)
        self.visemeChanged.emit(*(acoustic_viseme(buffer.constData(),buffer.format().sampleFormat()) if buffer.isValid() else (0.,0.,0.)))

    def ensure_process(self):
        if self.process and self.process.state()!=QProcess.NotRunning:return
        process=QProcess(self);self.process=process;process._buffer=b''
        process.setProgram(str(self.runtime/'python.exe'))
        process.setArguments(['-u',str(self.runtime/'engine/worker.py'),str(self.runtime/'models')])
        environment=QProcessEnvironment.systemEnvironment()
        environment.insert('PYTHONIOENCODING','utf-8');environment.insert('PYTHONDONTWRITEBYTECODE','1')
        process.setProcessEnvironment(environment)
        process.readyReadStandardOutput.connect(lambda:self.read(process))
        process.readyReadStandardError.connect(lambda:process.readAllStandardError())
        process.errorOccurred.connect(lambda *_:self.error('voice_clone_error') if process is self.process and self.active else None)
        process.finished.connect(lambda *_:self.process_finished(process))
        process.start()

    def speak(self,text,language,reference):
        self.stop();self.idle.stop()
        if not self.available:self.failed.emit('voice_clone_missing');self.done.emit(False);return
        if not Path(reference).is_file():self.failed.emit('voice_clone_no_sample');self.done.emit(False);return
        self.active=True;self.identifier=uuid.uuid4().hex;self.queue=[];self.generating=True
        self.jobdir=self.directory/'voice-cache'/self.identifier;self.jobdir.mkdir(parents=True,exist_ok=True)
        self.phaseChanged.emit('loading');self.timeout.start();self.ensure_process()
        from .spoken_text import spoken_text
        request=dict(id=self.identifier,text=spoken_text(text,language,clone=True),language=language,reference=str(reference),output=str(self.jobdir))
        self.process.write((json.dumps(request)+'\n').encode())

    def read(self,process):
        process._buffer+=bytes(process.readAllStandardOutput())
        if len(process._buffer)>65536:self.error('voice_clone_error');return
        while b'\n' in process._buffer:
            line,process._buffer=process._buffer.split(b'\n',1)
            try:result=json.loads(line)
            except (ValueError,UnicodeError):continue
            if process is not self.process or not self.active or result.get('id')!=self.identifier:continue
            if result.get('type')=='chunk':
                path=Path(result.get('path',''))
                if path.parent.resolve()!=self.jobdir.resolve() or not re.fullmatch(r'\d{3}\.wav',path.name):self.error('voice_clone_error');return
                self.timeout.start();self.queue.append(path);self.next_audio()
            elif result.get('type')=='done':
                self.generating=False;self.timeout.stop()
                if not self.playing and not self.queue:self.finish(True)
            elif result.get('type')=='error':self.error(result.get('key','voice_clone_error'))

    def next_audio(self):
        if not self.active or self.playing or not self.queue:return
        self.audio();self.playing=True
        self.player.setSource(QUrl.fromLocalFile(str(self.queue.pop(0))));self.player.play()

    def media_status(self,status):
        from PySide6.QtMultimedia import QMediaPlayer
        if status==QMediaPlayer.EndOfMedia and self.active:
            self.playing=False;self.level=0.0;self.levelChanged.emit(0.0);self.visemeChanged.emit(0.,0.,0.)
            if self.queue:self.next_audio()
            elif self.generating:self.phaseChanged.emit('loading')
            else:self.finish(True)

    def cleanup(self,path):
        if path and path.resolve().parent==(self.directory/'voice-cache').resolve() and re.fullmatch(r'[a-f0-9]{32}',path.name):
            shutil.rmtree(path,ignore_errors=True)

    def finish(self,success):
        if not self.active:return
        self.active=False;self.playing=False;self.generating=False;self.queue=[];self.timeout.stop()
        if self.player:self.player.stop();self.player.setSource(QUrl())
        self.level=0.0;self.levelChanged.emit(0.0);self.visemeChanged.emit(0.,0.,0.)
        self.cleanup(self.jobdir);self.jobdir=None;self.phaseChanged.emit('idle');self.done.emit(success);self.idle.start()

    def error(self,key):
        if not self.active:return
        self.failed.emit(key);self.stop()

    def stop(self):
        if self.active:
            # Killing only this private helper also cancels CPU inference immediately.
            if self.process:
                process,self.process=self.process,None;process._cleanup=self.jobdir;process.kill()
                self.jobdir=None
            self.finish(False)

    def process_finished(self,process):
        self.cleanup(getattr(process,'_cleanup',None))
        if process is self.process:
            self.process=None
            if self.active:self.error('voice_clone_error')
        process.deleteLater()

    def release(self):
        self.stop();self.idle.stop()
        if self.process:
            process,self.process=self.process,None;process.kill()


def smoke_test():
    """Packaged runtime check with a synthetic reference and muted playback."""
    import subprocess
    from PySide6.QtWidgets import QApplication
    from ..config import data_dir
    directory=data_dir();runtime=runtime_dir();reference=directory/'clone-smoke-reference'
    request=dict(id='reference',language='en',text='Hello, this is a synthetic reference recording for a local speech test.',output=str(reference))
    base=subprocess.run([str(runtime/'python.exe'),'-u',str(runtime/'engine/worker.py'),str(runtime/'models')],input=json.dumps(request)+'\n',text=True,capture_output=True,timeout=90,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    reports=[json.loads(line) for line in base.stdout.splitlines() if line.strip()]
    if base.returncode or any(r.get('type')=='error' for r in reports) or not any(r.get('type')=='done' for r in reports) or not (reference/'000.wav').exists():return 2
    app=QApplication([]);app.setQuitOnLastWindowClosed(False)
    speaker=CloneSpeech(directory,app);speaker.muted=True;events=[];failures=[];result={};stage=[0]
    speaker.phaseChanged.connect(events.append);speaker.failed.connect(failures.append)
    def done(success):
        if stage[0]==0 and success:
            stage[0]=1
            def cancel_check():
                speaker.speak('This test is cancelled before playback.','en',reference/'000.wav')
                QTimer.singleShot(100,speaker.stop)
            QTimer.singleShot(0,cancel_check)
        else:
            result.update(passed=stage[0]==1 and not success and not failures and 'speaking' in events,muted=True,cancelled=stage[0]==1)
            speaker.release();QTimer.singleShot(300,lambda:app.exit(0 if result['passed'] else 2))
    speaker.done.connect(done)
    speaker.speak('Hello! I am your assistant.','en',reference/'000.wav')
    QTimer.singleShot(90000,lambda:app.exit(2))
    code=app.exec();speaker.release()
    (directory/'clone-smoke.json').write_text(json.dumps(result),encoding='utf-8')
    return code
