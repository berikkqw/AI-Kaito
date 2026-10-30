"""Native synthetic UI preview: routines/styles only, without sensors or accounts."""
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / '.deps'), str(ROOT)]
os.environ['QT_QUICK_CONTROLS_STYLE'] = 'Basic'
from PySide6.QtCore import QUrl
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtQuick import QQuickWindow
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

app = QApplication([])
engine = QQmlApplicationEngine()
warnings = []
engine.warnings.connect(lambda rows: warnings.extend(row.toString() for row in rows))
source = '''
import QtQuick
import QtQuick.Controls
ApplicationWindow {
    id:win;width:500;height:270;visible:true;color:surface
    property string page:"Routines.qml"
    property var s: ({language:"kk",reduceMotion:true,error:"",busy:false,
        ttsVoice:"natural",naturalConsent:true,voiceReference:true,skin:"cat",
        activeAgent:"one",agentSkins:({one:"cat",two:"ghost"}),
        agentPreferences:({one:({personality:"Calm and concise",voice:"natural",gender:"male",skin:"cat"})}),
        routines:[{id:"12345678-1234-1234-1234-123456789abc",name:"Оқу режимі",trigger:"сабақты бастайық",steps:[{kind:"open_url",value:"https://example.com/course"},{kind:"volume",value:20},{kind:"timer",value:25}]}]})
    property var agentItems:[{id:"one",name:"Kaito"},{id:"two",name:"Second agent"}]
    property string focusedAgentId:"one"
    property color ink:"#FFFFFF"
    property color surface:"#000000"
    property color raised:"#131313"
    property color muted:"#A1A1A1"
    property color line:"#292929"
    property color hoverFill:"#272727"
    property var calls:[]
    function tr(k){return k}
    function symbolFor(k){return "more"}
    function act(k,data){calls=calls.concat([{action:k,data:data}])}
    function changeLanguage(code){var value=Object.assign({},s);value.language=code;s=value}
    function editRoutine(){pageLoader.item.edit(s.routines[0])}
    function switchAgent(){pageLoader.item.load("two")}
    Loader { id:pageLoader;objectName:"testLoader";anchors.fill:parent;anchors.margins:8;source:win.page }
}
'''
engine.loadData(source.encode(), QUrl.fromLocalFile(str(ROOT / 'doai/qml/RoutinePreview.qml')))
assert engine.rootObjects(), warnings
window = engine.rootObjects()[0]
out = ROOT / 'artifacts/routines-styles'
out.mkdir(parents=True, exist_ok=True)
for language in ('kk', 'ru', 'en'):
    window.changeLanguage(language)
    for page in ('Routines.qml', 'AgentStyle.qml'):
        window.setProperty('page', page)
        QTest.qWait(180)
        window.grabWindow().save(str(out / (page[:-4] + '-' + language + '.png')))
        if page == 'Routines.qml':
            window.editRoutine()
            QTest.qWait(180)
            window.grabWindow().save(str(out / ('routine-editor-' + language + '.png')))
        else:
            window.switchAgent()
            QTest.qWait(80)
assert not warnings, '\n'.join(warnings)
window.close()
print(json.dumps({'pages': 2, 'languages': 3, 'warnings': warnings, 'sensors': False}))
