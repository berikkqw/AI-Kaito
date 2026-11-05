"""Native UI fixture only: synthetic phone data, no server or account access."""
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
from doai.services.phone_pairing import qr_data
from doai.i18n import tr

class Phone(QObject):
    changed=Signal()
    def __init__(self):
        super().__init__();self.value=dict(enabled=True,starting=False,error='',expires=200,
            url='https://192.168.1.10:12345/#synthetic',qr=qr_data('https://192.168.1.10:12345/#synthetic'),
            address='https://192.168.1.10:12345',pairCode='482915',onlineCount=0,received=[],
            fingerprint=':'.join(['AB']*32),addresses=['192.168.1.10'],pending=[],devices=[])
    @Property('QVariantMap',notify=changed)
    def state(self):return self.value
    @Slot(str)
    def start(self,address):pass
    @Slot()
    def stop(self):pass
    @Slot()
    def refreshPair(self):pass
    @Slot()
    def copyAddress(self):pass
    @Slot(str)
    def openReceived(self,identifier):pass
    @Slot(str)
    def revoke(self,identifier):pass
    @Slot(str,bool)
    def decide(self,identifier,allow):pass
class Bridge(QObject):
    changed=Signal()
    def __init__(self):super().__init__();self.p=Phone();self.language='kk';self.dark=True
    @Property(QObject,constant=True)
    def phone(self):return self.p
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
 readonly property color ink:B.darkTheme?"#fff":"#000"
 readonly property color surface:B.darkTheme?"#000":"#fff"
 readonly property color raised:B.darkTheme?"#131313":"#f5f5f5"
 readonly property color muted:B.darkTheme?"#aaa":"#666"
 readonly property color line:B.darkTheme?"#333":"#ddd"
 readonly property color hoverFill:B.darkTheme?"#272727":"#eee"
 readonly property color accent:B.darkTheme?"#71D5D1":"#248784"
 function sectionColor(section){return accent}
 function tint(color,alpha){return Qt.rgba(color.r,color.g,color.b,alpha)}
 function tr(key){s.language;return B.text(key)}
 function symbolFor(text){return "link"}
 PhoneWebTransfer { anchors.fill:parent;anchors.margins:6 }
}'''
engine.loadData(source.encode(),QUrl.fromLocalFile(str(ROOT/'doai/qml/PhoneFixture.qml')))
assert engine.rootObjects(),warnings
window=engine.rootObjects()[0];out=ROOT/'artifacts/phone-pairing';out.mkdir(parents=True,exist_ok=True)
count=0
for dark in (True,False):
 for language in ('kk','ru','en'):
  b.language=language;b.dark=dark;b.changed.emit()
  for pending in (False,True):
   b.p.value['pending']=[dict(id='fake',kind='pair',name='Test phone',peer='192.168.1.11',code='482915')] if pending else []
   b.p.changed.emit();QTest.qWait(200)
   window.grabWindow().save(str(out/f'{language}-{"dark" if dark else "light"}-{"approve" if pending else "code"}.png'));count+=1
assert not warnings,'\n'.join(warnings)
(out/'report.json').write_text(json.dumps(dict(rendered=count,warnings=warnings,network_started=False)),encoding='utf-8')
window.close();engine.deleteLater();app.processEvents();print(f'{count} phone views rendered without QML warnings; no server started')
