"""Synthetic audio/pointer checks for continuous GPU facial animation; no sensors."""
import os,sys,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'.deps'),str(ROOT)]
os.environ.setdefault('QSG_RHI_BACKEND','opengl')
os.environ.setdefault('QSG_RENDER_LOOP','basic')
from PySide6.QtCore import QUrl
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtWidgets import QApplication
from PySide6.QtQuick import QQuickWindow
from PySide6.QtTest import QTest
from shiboken6 import delete
app=QApplication([]);engine=QQmlApplicationEngine();warnings=[]
engine.warnings.connect(lambda rows:warnings.extend(r.toString() for r in rows))
source='''import QtQuick
import QtQuick.Window
import "QML" as UI
Window { width:360;height:360;visible:true;color:"#11131a"
 UI.Mascot { objectName:"face";anchors.centerIn:parent;width:320;height:320;skin:"itachi";animate:false }
}'''.replace('QML',QUrl.fromLocalFile(str(ROOT/'doai/qml')).toString())
engine.loadData(source.encode());assert engine.rootObjects(),warnings
window=engine.rootObjects()[0]
face=window.contentItem().childItems()[0]
out=ROOT/'artifacts/live-face033';out.mkdir(parents=True,exist_ok=True)
def capture():
 QTest.qWait(110);return window.grabWindow()
try:
 frames=[]
 face.setProperty('mood','speaking')
 for level in (0,.07,.15,.30,.45):
  face.setProperty('speechLevel',level);im=capture();frames.append(im)
  im.save(str(out/f'mouth-{level}.png'))
 assert len({bytes(i.constBits()) for i in frames})==5,'Mouth is still binary'
 assert len({bytes(i.copy(0,0,360,200).constBits()) for i in frames})==1,'Speech moves the whole head'
 face.setProperty('speechLevel',0);face.setProperty('animate',True);QTest.qWait(250)
 face.setProperty('speechLevel',.4);QTest.qWait(30)
 jaw=face.property('jaw');assert 0<jaw<.88,('No jaw interpolation',jaw)
 QTest.qWait(120);assert abs(face.property('jaw')-.88)<.01
 face.setProperty('gazeX',1);QTest.qWait(40)
 gaze=face.property('lookX');assert 0<gaze<1,('Gaze snapped',gaze)
 QTest.qWait(200);assert abs(face.property('lookX')-1)<.01
 face.setProperty('mood','happy');QTest.qWait(100)
 pet=face.property('affection');assert 0<pet<1,('Pet snapped',pet)
 QTest.qWait(450);assert face.property('affection')>.99
 face.setProperty('mood','idle');QTest.qWait(500)
 face.setProperty('blink',True);QTest.qWait(35)
 assert 0<face.property('eyelid')<1,'Blink snapped'
 QTest.qWait(90);window.grabWindow().save(str(out/'blink.png'))
 face.setProperty('animate',False);QTest.qWait(200)
 stillImage=window.grabWindow();stillImage.save(str(out/'stopped1.png'));still=bytes(stillImage.constBits());QTest.qWait(250)
 nextImage=window.grabWindow();nextImage.save(str(out/'stopped2.png'))
 # A few GPU interpolation rounding bytes may differ after the final sync.
 # A moving feature affects thousands of bytes and exceeds both bounds.
 delta=[abs(a-b) for a,b in zip(still,bytes(nextImage.constBits()))]
 assert max(delta)<=5 and sum(delta)/len(delta)<.001,'Reduced motion not stable'
 # Viseme shapes vary independently from loudness.
 face.setProperty('mood','speaking');face.setProperty('speechLevel',.5);face.setProperty('speechMouth',.6)
 face.setProperty('speechRound',1.);round_image=capture()
 face.setProperty('speechRound',0.);face.setProperty('speechWide',1.);wide_image=capture()
 assert bytes(round_image.constBits())!=bytes(wide_image.constBits()),'Rounded/wide shapes identical'
 face.setProperty('speechMouth',0.);closed_image=capture()
 assert bytes(closed_image.constBits())!=bytes(wide_image.constBits()),'Bilabial closure failed'
 face.setProperty('mood','idle');face.setProperty('animate',True);QTest.qWait(200)
 hair=face.property('hairSway');QTest.qWait(230)
 assert abs(face.property('hairSway')-hair)>.00001,'Hair rig is static'
 assert not warnings,warnings
 (out/'result.json').write_text(json.dumps({'passed':True,'continuousMouthLevels':5,'stableHair':True,'interpolatedGaze':True,'interpolatedBlink':True,'gradualPet':True,'warnings':warnings},indent=2))
 print('Continuous mouth, anchored hair, smooth gaze/blink/petting and reduced motion passed')
finally:
 window.hide();delete(engine)
