"""Render every vector character without microphone, camera, or account access."""
import json
import os
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'.deps'),str(ROOT)]
os.environ.setdefault('QSG_RHI_BACKEND','opengl')
from PySide6.QtCore import QUrl
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtQuick import QQuickWindow
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication
from shiboken6 import delete
from doai.services.skin_catalog import skin_rows


def main():
    app=QApplication([]);app.setQuitOnLastWindowClosed(False)
    engine=QQmlApplicationEngine();warnings=[]
    engine.warnings.connect(lambda rows:warnings.extend(row.toString() for row in rows))
    rows=[row for row in skin_rows('en') if row['id']!='agent']
    engine.rootContext().setContextProperty('skinRows',rows)
    source='''import QtQuick
import QtQuick.Window
import "QML_DIRECTORY" as UI
Window {
    id:win;width:900;height:800;visible:true;color:light?"#F6F7FA":"#090B11"
    property bool light:false
    property color ink:light?"#151923":"#F6F8FF"
    property color surface:light?"white":"#151923"
    property string testMood:"idle"
    property real testGaze:0.4
    property bool motion:false
    Grid {
        anchors.centerIn:parent;columns:5;spacing:10
        Repeater { model:skinRows
            Rectangle {
                required property var modelData
                width:162;height:144;radius:22;color:win.surface
                border.color:win.light?"#DDE2EA":"#283042"
                UI.Mascot { id:mascot;objectName:"gallery_"+modelData.id;anchors.horizontalCenter:parent.horizontalCenter;y:5;width:104;height:104;skin:modelData.id;mood:win.testMood;animate:win.motion;gazeX:win.testGaze;gazeY:-0.3;speechLevel:win.testMood==="speaking"?0.65:0 }
                UI.Mascot { x:128;y:10;width:26;height:26;skin:modelData.id;mood:win.testMood;animate:false }
                Text { anchors.horizontalCenter:parent.horizontalCenter;y:115;text:modelData.label;color:win.ink;font.pixelSize:13;font.weight:Font.Medium }
            }
        }
    }
}'''.replace('QML_DIRECTORY',QUrl.fromLocalFile(str(ROOT/'doai/qml')).toString())
    engine.loadData(source.encode(),QUrl.fromLocalFile(str(ROOT/'.test-data/mascot-gallery.qml')))
    assert engine.rootObjects(),warnings
    window=engine.rootObjects()[0]
    def pixels():
        image=window.grabWindow()
        return bytes(image.constBits())
    out=ROOT/'artifacts/mascot029';out.mkdir(parents=True,exist_ok=True)
    checked=[];renderings={}
    try:
        for light in (False,True):
            window.setProperty('light',light)
            for mood in ('idle','listening','speaking','laughing','offended','thinking','sleepy'):
                window.setProperty('testMood',mood);QTest.qWait(160)
                rendered=window.grabWindow();assert not rendered.isNull()
                renderings[(light,mood)]=bytes(rendered.constBits())
                checked.append(dict(theme='light' if light else 'dark',mood=mood,skins=len(rows)))
                if mood in ('idle','speaking'):
                    assert rendered.save(str(out/f'{"light" if light else "dark"}-{mood}.png'))
        assert renderings[(False,'idle')]!=renderings[(False,'speaking')],'Speech amplitude did not change mouth rendering'
        assert renderings[(True,'idle')]!=renderings[(True,'offended')],'Poke expression did not change face rendering'
        window.setProperty('motion',True);window.setProperty('testMood','thinking');QTest.qWait(450)
        window.setProperty('motion',False);QTest.qWait(100)
        stopped=pixels();QTest.qWait(200)
        assert stopped==pixels(),'Reduced motion still animates'
        window.setProperty('testGaze',-0.7);QTest.qWait(50)
        assert stopped!=pixels(),'Cursor gaze does not move'
        assert not warnings,'\n'.join(warnings)
        (out/'gallery.json').write_text(json.dumps(dict(passed=True,states=checked,sensors=False,gaze=True,speech=True,reduced_motion=True,warnings=warnings),indent=2),encoding='utf-8')
        print(f'{len(rows)} vector skins, 14 mood/theme combinations and reduced-motion transition passed; no sensors',flush=True)
    finally:
        window.hide();delete(engine)


if __name__=='__main__':main()
