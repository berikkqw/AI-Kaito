"""Render synthetic native phone states; never discover or open a real device."""
from pathlib import Path
import os,sys,json
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'.deps'),str(ROOT)]
os.environ['QT_QUICK_CONTROLS_STYLE']='Basic'
from PySide6.QtCore import QObject,Property,Signal,Slot,QUrl
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtQuick import QQuickWindow
from PySide6.QtWidgets import QApplication
from PySide6.QtTest import QTest
from doai.services.iphone_native import IPhoneNative
from doai.i18n import tr

class Bridge(QObject):
    changed=Signal()
    def __init__(self):
        super().__init__();self.p=IPhoneNative();self.language='kk';self.dark=True
    @Property(QObject,constant=True)
    def iphone(self):return self.p
    @Property('QVariantMap',notify=changed)
    def state(self):return dict(language=self.language,reduceMotion=True)
    @Property(bool,notify=changed)
    def darkTheme(self):return self.dark
    @Slot(str,result=str)
    def text(self,key):return tr(key,self.language)

app=QApplication([]);b=Bridge();engine=QQmlApplicationEngine();warnings=[]
engine.warnings.connect(lambda errors:warnings.extend(error.toString() for error in errors))
engine.rootContext().setContextProperty('B',b)
source='''import QtQuick
import QtQuick.Controls
ApplicationWindow {
 id:win;width:500;height:224;visible:true;color:surface
 readonly property var s:B.state
 readonly property color ink:B.darkTheme?"#fff":"#111"
 readonly property color surface:B.darkTheme?"#080A0C":"#fff"
 readonly property color raised:B.darkTheme?"#15191D":"#f5f5f5"
 readonly property color muted:B.darkTheme?"#aab1b9":"#666"
 readonly property color line:B.darkTheme?"#30353B":"#ddd"
 readonly property color hoverFill:B.darkTheme?"#272727":"#eee"
 readonly property color accent:B.darkTheme?"#71D5D1":"#248784"
 function sectionColor(section){return accent}
 function tint(color,alpha){return Qt.rgba(color.r,color.g,color.b,alpha)}
 function tr(key){s.language;return B.text(key)}
 function symbolFor(text){return "link"}
 PhonePairing { anchors.fill:parent;anchors.margins:6 }
}'''
engine.loadData(source.encode(),QUrl.fromLocalFile(str(ROOT/'doai/qml/NativePhoneFixture.qml')))
assert engine.rootObjects(),warnings
window=engine.rootObjects()[0];page=window.findChild(QObject,'phonePairingPage');out=ROOT/'artifacts/iphone-native';out.mkdir(parents=True,exist_ok=True)
count=0
for dark in (True,False):
 for language in ('kk','ru','en'):
  b.language=language;b.dark=dark;b.changed.emit()
  for view in ('idle','missing','found','connected','files','apps','trust'):
   p=b.p;p.disconnect();p.devices=[];p.total=0;p.offset=0
   if view=='missing':p.error='device_missing'
   if view in ('found','trust'):p.devices=[dict(id='synthetic',name='iPhone / iPad',transport='USB')]
   if view=='trust':p.status='trust';p.error='unpaired';p.selected=p.devices[0]
   if view in ('connected','files','apps'):
    p.status='connected';p.info=dict(name='Test iPhone',model='iPhone',ios='26',transport='Wi-Fi',battery=84,totalBytes=256*1024**3,freeBytes=91*1024**3,wifiEnabled=True)
   if view=='files':
    p.path='/DCIM';p.total=2;p.files=[dict(name='100APPLE',path='/DCIM/100APPLE',directory=True,size=0),dict(name='Example photo.jpg',path='/DCIM/Example photo.jpg',directory=False,size=2300000)]
   if view=='apps':p.apps=[dict(name='Notes',version='1.2'),dict(name='Music',version='3.0')]
   if view in ('apps','files'):page.setProperty('mode',view)
   p.changed.emit();QTest.qWait(130)
   window.grabWindow().save(str(out/f'{language}-{"dark" if dark else "light"}-{view}.png'));count+=1
assert not warnings,'\n'.join(warnings)
(out/'report.json').write_text(json.dumps(dict(rendered=count,warnings=warnings,discovery=False,device_reads=False)),encoding='utf-8')
b.p.stop();window.close();engine.deleteLater();app.processEvents()
print(f'{count} native phone states rendered without QML warnings; no real device accessed')
