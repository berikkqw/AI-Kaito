"""Real Qt windows, isolated profiles, synthetic pages; no account/network access."""
import os,sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'.deps'),str(ROOT)]
os.environ['DOAI_DATA_DIR']=str(ROOT/'.test-data/social-windows/data')
from PySide6.QtCore import QObject,Signal,Qt
from PySide6.QtGui import QWindow,QImage,QPainter
from PySide6.QtWidgets import QApplication
QApplication.setAttribute(Qt.AA_ShareOpenGLContexts)
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtTest import QTest
from doai.services.social_browser import SocialBrowser
app=QApplication([]);app.setQuitOnLastWindowClosed(False)
class Bridge(QObject):
    changed=Signal()
b=Bridge();b.config=SimpleNamespace(language='kk');b.level=3
b.window=QWindow();b.window.setGeometry(500,50,420,225);b.window.show()
music=QWindow(b.window);music.setObjectName('musicWindow');music.resize(300,400);music.show()
hub=SocialBrowser(b)
with patch.object(QWebEngineView,'setUrl',lambda self,url:self.setHtml('<html><body>Isolated layout fixture</body></html>')):
    for service in ('instagram','telegram','whatsapp'):hub.open(service)
QTest.qWait(1200)
assert music.isVisible()
# Test the actual web-hosting widget, not a standalone shape. Alpha must be
# fractional along every corner, and Chromium must not paint outside the frame.
shots=ROOT/'artifacts/social-rounded';shots.mkdir(parents=True,exist_ok=True)
for name,session in hub.sessions.items():
    window=session.window
    assert window.mask().isEmpty(), 'Binary masks produce stair-step corners'
    for scale in (1,1.25,1.5,2):
        image=QImage(round(window.width()*scale),round(window.height()*scale),QImage.Format_ARGB32_Premultiplied)
        image.setDevicePixelRatio(scale);image.fill(Qt.transparent)
        window.render(image)
        radius=round(20*scale)
        corners=[(0,0),(image.width()-radius,0),(0,image.height()-radius),(image.width()-radius,image.height()-radius)]
        for x,y in corners:
            alpha=[image.pixelColor(xx,yy).alpha() for xx in range(x,x+radius) for yy in range(y,y+radius)]
            assert any(0<a<255 for a in alpha),(name,scale,'Missing antialiasing')
        for x,y in [(0,0),(image.width()-1,0),(0,image.height()-1),(image.width()-1,image.height()-1)]:
            assert image.pixelColor(x,y).alpha()==0,(name,scale,'Opaque outside corner')
        image.save(str(shots/(name+'-'+str(scale)+'.png')))
print('PASS transparent corners and antialiased edges: 3 services at 100/125/150/200 percent')
pages={k:v.view.page() for k,v in hub.sessions.items()}
for session in hub.sessions.values():assert session.window.isVisible() and session.window.size().width()==300 and session.window.size().height()==(300 if session.service=="telegram" else 400)
hub.sessions['telegram'].hide()
hub.sessions['whatsapp'].set_pinned(True)
hub.sessions['whatsapp'].window.move(40,30)
b.level=1;QTest.qWait(700)
assert not hub.sessions['instagram'].window.isVisible()
assert hub.sessions['whatsapp'].window.isVisible()
assert hub.sessions['whatsapp'].window.pos().x()==40
b.level=3;QTest.qWait(700)
assert hub.sessions['instagram'].window.isVisible() and hub.sessions['whatsapp'].window.isVisible()
assert not hub.sessions['telegram'].window.isVisible()
assert all(pages[k] is v.view.page() for k,v in hub.sessions.items())
hub.open('telegram');assert all(pages[k] is v.view.page() for k,v in hub.sessions.items())
hub.sessions['instagram'].view.setHtml('<html>Direct fixture</html>')
with patch.object(hub.sessions['instagram'].view,'url',return_value=__import__('PySide6.QtCore',fromlist=['QUrl']).QUrl('https://www.instagram.com/direct/inbox/')):
    hub.sessions['instagram'].fit_content();assert hub.sessions['instagram'].window.width()==420
print('PASS independent pages, pinned window stays open and placed, collapse/restore, 420px Direct')
hub.close();music.hide();b.window.hide();QTest.qWait(500)
