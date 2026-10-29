"""Exercise helper -> authenticated server -> Qt permission card -> helper stdout."""
import json,os,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'.deps'),str(ROOT)]
os.environ['DOAI_DATA_DIR']=str(ROOT/'.test-data/relay-ui');os.environ['QT_QUICK_CONTROLS_STYLE']='Basic'
from PySide6.QtCore import QTimer,QUrl,QProcess
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtWidgets import QApplication
from doai.island import IslandController
app=QApplication([]);app.setQuitOnLastWindowClosed(False)
bridge=IslandController(app,integration=False);bridge.config.name='Preview';bridge.config.provider='demo'
bridge.relay_ready(bridge.start_relay())
engine=QQmlApplicationEngine();engine.rootContext().setContextProperty('B',bridge);engine.load(QUrl.fromLocalFile(str(ROOT/'doai/qml/Island.qml')));bridge.bind(engine.rootObjects()[0])
events=[dict(hook_event_name='SessionStart'),dict(hook_event_name='PreToolUse',tool_name='Read',tool_input={}),dict(hook_event_name='PermissionRequest',tool_name='Read',tool_input={'file_path':'synthetic.txt'}),dict(hook_event_name='PreToolUse',tool_name='AskUserQuestion',tool_input={'questions':[{'question':'Pick one','options':[{'label':'Compact'}]}]}),dict(hook_event_name='Stop',last_assistant_message='Synthetic session finished')]
process=QProcess();outputs=[];errors=[];index=0
def advance():
    global index
    if index==len(events):
        assert len(outputs)==2,outputs
        assert outputs[0]['hookSpecificOutput']['decision']['behavior']=='deny'
        assert outputs[1]['hookSpecificOutput']['updatedInput']['answers']=={'Pick one':'Compact'}
        assert bridge.session_rows['ui-fixture']['status']=='done'
        output=ROOT/'artifacts/island/relay-ui.json';output.write_text(json.dumps({'passed':True,'events':index,'decisions':outputs},indent=2))
        print('Helper / Qt permission and question round trips passed',flush=True);bridge.shutdown();return
    data=dict(events[index],session_id='ui-fixture',cwd=str(ROOT));index+=1
    process.start(str(ROOT/'dist/island/DoAI/relay/DoAIRelay.exe'),['--doai-owned-hook-v1'])
    process.write(json.dumps(data).encode());process.closeWriteChannel()
def finished(code,status):
    raw=bytes(process.readAllStandardOutput())
    if raw:outputs.append(json.loads(raw))
    assert code==0;QTimer.singleShot(200,advance)
process.finished.connect(finished)
def respond():
    if not bridge.approval:return
    data=bridge.approval
    if data.get('questions'):bridge.action('question_answer',json.dumps({'id':data['id'],'answers':{'Pick one':'Compact'}}))
    else:bridge.action('decision',json.dumps({'id':data['id'],'allow':False}))
timer=QTimer();timer.timeout.connect(respond);timer.start(80)
QTimer.singleShot(200,advance)
QTimer.singleShot(15000,lambda:(errors.append('timeout'),bridge.shutdown()))
app.exec()
assert not errors,errors
