"""Render every vector character without microphone, camera, or account access."""
import json
import os
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'.deps'),str(ROOT)]
os.environ.setdefault('QSG_RHI_BACKEND','opengl')
os.environ.setdefault('QSG_RENDER_LOOP','basic')
from PySide6.QtCore import QUrl, QObject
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
    if os.getenv('DOAI_PREVIEW_AVAILABLE')=='1':rows=[row for row in rows if (ROOT/'doai/ui/characters/chibi'/(row['id']+'.png')).is_file()]
    engine.rootContext().setContextProperty('skinRows',rows)
    source='''import QtQuick
import QtQuick.Window
import "QML_DIRECTORY" as UI
Window {
    id:win;width:1220;height:670;visible:true;color:light?"#F6F7FA":"#090B11"
    property bool light:false
    property color ink:light?"#151923":"#F6F8FF"
    property color surface:light?"white":"#151923"
    property string testMood:"idle"
    property real testGaze:0.4
    property bool motion:false
    property string overrideColor:""
    property real glow:0.8
    property bool spectrum:false
    property real spectrumHue:0
    property bool hero:false
    property var s:({skinColor:overrideColor,glowStrength:glow,glowSpectrum:spectrum})
    Grid {
        anchors.centerIn:parent;columns:win.hero?3:7;spacing:10
        Repeater { model:win.hero?skinRows.slice(0,3):skinRows
            Rectangle {
                required property var modelData
                width:win.hero?276:162;height:win.hero?316:144;radius:22;color:win.surface
                border.color:win.light?"#DDE2EA":"#283042"
                UI.Mascot { id:mascot;objectName:"gallery_"+modelData.id;anchors.horizontalCenter:parent.horizontalCenter;y:win.hero?18:5;width:win.hero?240:104;height:width;skin:modelData.id;mood:win.testMood;animate:win.motion;gazeX:win.testGaze;gazeY:-0.3;speechLevel:win.testMood==="speaking"?0.65:0 }
                UI.Mascot { x:win.hero?230:128;y:10;width:win.hero?36:26;height:width;skin:modelData.id;mood:win.testMood;animate:false }
                Text { anchors.horizontalCenter:parent.horizontalCenter;y:win.hero?277:115;text:modelData.label;color:win.ink;font.pixelSize:win.hero?18:13;font.weight:Font.Medium }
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
    out=ROOT/'artifacts/chibi033';out.mkdir(parents=True,exist_ok=True)
    checked=[];renderings={}
    try:
        for light in (False,True):
            window.setProperty('light',light)
            for mood in ('idle','listening','speaking','laughing','shy','surprised','offended','thinking','sleepy','special'):
                window.setProperty('testMood',mood);QTest.qWait(160)
                rendered=window.grabWindow();assert not rendered.isNull()
                renderings[(light,mood)]=bytes(rendered.constBits())
                checked.append(dict(theme='light' if light else 'dark',mood=mood,skins=len(rows)))
                if mood in ('idle','speaking','laughing','shy','surprised','offended','special'):
                    assert rendered.save(str(out/f'{"light" if light else "dark"}-{mood}.png'))
        assert renderings[(False,'idle')]!=renderings[(False,'speaking')],'Speech amplitude did not change mouth rendering'
        assert renderings[(True,'idle')]!=renderings[(True,'offended')],'Poke expression did not change face rendering'
        window.setProperty('motion',True);window.setProperty('testMood','thinking');QTest.qWait(450)
        window.setProperty('motion',False);QTest.qWait(100)
        stopped=pixels();QTest.qWait(200)
        assert stopped==pixels(),'Reduced motion still animates'
        window.setProperty('testGaze',-0.7);QTest.qWait(50)
        assert stopped!=pixels(),'Cursor gaze does not move'
        window.setProperty('testMood','idle');window.setProperty('light',False)
        if any(row['id']=='eren' for row in rows):
            def find_visual(item,name):
                if item.objectName()==name:return item
                for child in item.childItems():
                    found=find_visual(child,name)
                    if found is not None:return found
                return None
            eren=find_visual(window.contentItem(),'gallery_eren')
            assert eren is not None,'Eren preview is missing'
            window.setProperty('motion',True);window.setProperty('testMood','offended');QTest.qWait(650)
            assert eren.property('currentFrame')==7,'Eren anger did not transform: '+str({k:eren.property(k) for k in ('mood','live','animate','transformed','currentFrame')})
            window.setProperty('testMood','happy');QTest.qWait(100)
            assert eren.property('currentFrame')==1 and not eren.property('transformed'),'Pet did not cancel transformation'
            window.setProperty('testMood','offended');QTest.qWait(650)
            window.setProperty('motion',False);QTest.qWait(100)
            assert not eren.property('transformed'),'Reduced motion did not cancel automatic transformation'
        window.setProperty('hero',True);window.setWidth(920);window.setHeight(380)
        window.setProperty('spectrum',False);window.setProperty('overrideColor','');window.setProperty('glow',0.85);window.setProperty('testGaze',0.15)
        for light in (False,True):
            window.setProperty('light',light)
            for mood in ('idle','speaking'):
                window.setProperty('testMood',mood);QTest.qWait(100)
                assert window.grabWindow().save(str(out/f'anime-{"light" if light else "dark"}-{mood}.png'))
        assert not warnings,'\n'.join(warnings)
        (out/'gallery.json').write_text(json.dumps(dict(passed=True,states=checked,sensors=False,gaze=True,speech=True,reduced_motion=True,custom_color=False,glow_strength=False,spectrum=False,warnings=warnings),indent=2),encoding='utf-8')
        print(f'{len(rows)} portrait skins, 20 mood/theme combinations and reduced-motion transition passed; no sensors',flush=True)
    finally:
        window.hide();delete(engine)


if __name__=='__main__':main()
