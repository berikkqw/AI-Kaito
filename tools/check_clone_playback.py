"""Check async cloned speech, UI heartbeat, and cancellation without audible output."""
import json,os,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'.deps'),str(ROOT)]
os.environ['DOAI_DATA_DIR']=str(ROOT/'.test-data/clone-playback')
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication
from PySide6.QtTest import QTest
from doai.services.clone_voice import CloneSpeech
app=QApplication([]);app.setQuitOnLastWindowClosed(False)
speaker=CloneSpeech(Path(os.environ['DOAI_DATA_DIR']),app);speaker.muted=True
events=[];errors=[];done=[];ticks=[]
speaker.phaseChanged.connect(events.append);speaker.failed.connect(errors.append);speaker.done.connect(done.append)
heartbeat=QTimer();heartbeat.setInterval(16);heartbeat.timeout.connect(lambda:ticks.append(time.monotonic()));heartbeat.start()
reference=ROOT/'artifacts/voice-013/engine/reference/000.wav'
speaker.speak('Hello! This is a local voice playback check.','en',reference)
deadline=time.monotonic()+90
while not done and time.monotonic()<deadline:QTest.qWait(20)
assert done==[True],(done,errors,events)
assert 'loading' in events and 'speaking' in events and events[-1]=='idle'
speaker.speak('This speech is cancelled before playback.','en',reference)
QTest.qWait(50);started=time.monotonic();speaker.stop();elapsed=time.monotonic()-started
assert not speaker.active and done==[True,False] and elapsed<.1
speaker.release();QTest.qWait(350);heartbeat.stop()
intervals=sorted((b-a)*1000 for a,b in zip(ticks,ticks[1:]))
result=dict(passed=True,muted=True,cancel_ms=round(elapsed*1000,2),heartbeat_p95_ms=round(intervals[int(len(intervals)*.95)],2),phases=events)
(ROOT/'artifacts/voice-013/playback.json').write_text(json.dumps(result,indent=2));print(json.dumps(result),flush=True)
