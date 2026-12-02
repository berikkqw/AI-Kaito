"""Measure frame intervals during eight actual QML island transitions."""
import json,os,sys,time,statistics
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'.deps'),str(ROOT)]
os.environ['DOAI_DATA_DIR']=str(ROOT/'.test-data'/'island-motion')
os.environ['QT_QUICK_CONTROLS_STYLE']='Basic'
from PySide6.QtCore import QTimer,QUrl
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtWidgets import QApplication
from doai.island import IslandController
app=QApplication([]);app.setQuitOnLastWindowClosed(False)
bridge=IslandController(app,integration=False);bridge.config.name='Preview';bridge.pinned=True
bridge.page='';bridge.level=0;bridge.clock.stop()
engine=QQmlApplicationEngine();engine.rootContext().setContextProperty('B',bridge)
engine.load(QUrl.fromLocalFile(str(ROOT/'doai/qml/Island.qml')))
window=engine.rootObjects()[0];bridge.bind(window)
frames=[];previous=0;until=0;index=0
def frame():
    global previous
    now=time.perf_counter()
    if now<=until:
        if previous:frames.append((now-previous)*1000)
        previous=now
def transition():
    global previous,until,index
    if index==8:
        ordered=sorted(frames)
        result=dict(frames=len(frames),median_ms=round(statistics.median(frames),2),p95_ms=round(ordered[int(len(ordered)*.95)],2),max_ms=round(max(frames),2),over_33ms=sum(v>33 for v in frames))
        target=Path(os.environ.get('DOAI_BENCHMARK_DIR',str(ROOT/'artifacts/commands-015')));target.mkdir(parents=True,exist_ok=True)
        (target/'motion.json').write_text(json.dumps(result,indent=2))
        print(json.dumps(result),flush=True);bridge.shutdown();return
    previous=0;until=time.perf_counter()+.35
    bridge.level=(3,1,3,0)[index%4];index+=1;bridge.changed.emit()
    QTimer.singleShot(650,transition)
window.frameSwapped.connect(frame)
QTimer.singleShot(1500,transition)
raise SystemExit(app.exec())
