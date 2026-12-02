"""Measure the actual Windows Qt process, with optional services disabled."""
import json,os,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'.deps'),str(ROOT)]
os.environ['DOAI_DATA_DIR']=str(ROOT/'.test-data'/'island-performance')
os.environ['QT_QUICK_CONTROLS_STYLE']='Basic'
import psutil
from PySide6.QtCore import QTimer,QUrl
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtWidgets import QApplication
from doai.island import IslandController
app=QApplication([]);app.setQuitOnLastWindowClosed(False)
bridge=IslandController(app,integration=False);bridge.config.name='Preview';bridge.config.provider='demo';bridge.pinned=True
bridge.page='';bridge.level=0
engine=QQmlApplicationEngine();engine.rootContext().setContextProperty('B',bridge)
engine.load(QUrl.fromLocalFile(str(ROOT/'doai/qml/Island.qml')));bridge.bind(engine.rootObjects()[0])
process=psutil.Process();results={};started=0;cpu=0
def begin(level):
    global started,cpu
    bridge.level=level;bridge.changed.emit()
    def sample_start():
        global started,cpu
        started=time.perf_counter();cpu=sum(process.cpu_times()[:2]);QTimer.singleShot(8000,lambda:finish(level))
    QTimer.singleShot(1000,sample_start)
def finish(level):
    results['L'+str(level)]={'cpu_one_core_percent':round((sum(process.cpu_times()[:2])-cpu)/(time.perf_counter()-started)*100,2),'working_set_mb':round(process.memory_info().rss/1024**2,2),'private_mb':round(process.memory_info().private/1024**2,2)}
    if level==0:begin(1)
    else:
        target=Path(os.environ.get('DOAI_BENCHMARK_DIR',str(ROOT/'artifacts/commands-015')))/'performance.json';target.parent.mkdir(parents=True,exist_ok=True);target.write_text(json.dumps(results,indent=2))
        print(json.dumps(results),flush=True);bridge.shutdown()
QTimer.singleShot(1500,lambda:begin(0))
raise SystemExit(app.exec())
