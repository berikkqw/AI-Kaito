"""Synthetic history page check: no files, account, microphone or undo invoked."""
import json
import os
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'.deps'),str(ROOT)]
os.environ['QT_QUICK_CONTROLS_STYLE']='Basic'
from PySide6.QtCore import QObject,QMetaObject,QUrl
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtQuick import QQuickWindow
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

app=QApplication([])
engine=QQmlApplicationEngine();warnings=[]
engine.warnings.connect(lambda rows:warnings.extend(row.toString() for row in rows))
source='''import QtQuick
import QtQuick.Controls
ApplicationWindow {
 id:win;width:500;height:236;visible:true;color:surface
 property var s:({language:"kk",reduceMotion:true,busy:false,historyStatus:"",actionHistory:[
 {id:"first",title:"Файлды жылжыту",detail:"C:/Documents/project/report.docx → C:/Documents/archive/report.docx",time:"30.10 16:40",status:"completed",undoable:true,reason:""},
 {id:"second",title:"Дыбыс деңгейі",detail:"20%",time:"30.10 16:37",status:"undone",undoable:false,reason:""},
 {id:"third",title:"Сайт ашу",detail:"youtube.com",time:"30.10 16:30",status:"completed",undoable:false,reason:"Кері қайтару қолжетімсіз"}]})
 property bool dark:true
 property color ink:dark?"#FFFFFF":"#000000"
 property color surface:dark?"#000000":"#FFFFFF"
 property color raised:dark?"#131313":"#F5F5F5"
 property color muted:dark?"#A1A1A1":"#666666"
 property color line:dark?"#292929":"#E2E2E2"
 property color hoverFill:dark?"#272727":"#EAEAEA"
 property var calls:[]
 function tr(k){return k}
 function act(k,data){calls=calls.concat([{action:k,data:data}])}
 function changeLanguage(code){var value=Object.assign({},s);value.language=code;s=value}
 Loader { id:loader;anchors.fill:parent;anchors.margins:8;source:"ActionHistory.qml" }
}'''
engine.loadData(source.encode(),QUrl.fromLocalFile(str(ROOT/'doai/qml/HistoryPreview.qml')))
assert engine.rootObjects(),warnings
window=engine.rootObjects()[0]
out=ROOT/'artifacts/action-history';out.mkdir(parents=True,exist_ok=True)
for dark in (True,False):
    window.setProperty('dark',dark)
    for language in ('kk','ru','en'):
        window.changeLanguage(language);QTest.qWait(150)
        window.grabWindow().save(str(out/f"history-{'dark' if dark else 'light'}-{language}.png"))
def find_visual(item,name):
    if item.objectName()==name:return item
    for child in item.childItems():
        result=find_visual(child,name)
        if result:return result
    return None
undo=find_visual(window.contentItem(),'undoAction_first')
assert undo and undo.property('enabled')
assert QMetaObject.invokeMethod(undo,'clicked')
calls=window.property('calls').toVariant()
assert calls==[dict(action='history_action',data=dict(action='undo',id='first'))]
assert not warnings,'\n'.join(warnings)
window.close()
print(json.dumps(dict(renders=6,warnings=warnings,undo_invoked=False,correct_action_id=True)))
