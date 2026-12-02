"""Exercise every QML page using isolated synthetic data, without OS integrations."""
import os
import sys
import math
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'.deps'),str(ROOT)]
os.environ['DOAI_DATA_DIR']=str(ROOT/'.test-data'/'island-qml-review')
os.environ['QT_QUICK_CONTROLS_STYLE']='Basic'
from PySide6.QtCore import QUrl,QPoint,QObject,Qt
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtWidgets import QApplication
from PySide6.QtTest import QTest
from doai.island import IslandController

app=QApplication([]);app.setQuitOnLastWindowClosed(False)
bridge=IslandController(app,integration=False)
bridge.config.mascot_skin='orbit';bridge.config.island_theme='dark';bridge.config.name='Preview';bridge.config.provider='demo';bridge.pinned=True;bridge.rebuild_provider()
if os.environ.get('DOAI_QA_LANGUAGE') in ('kk','ru','en'):bridge.config.language=os.environ['DOAI_QA_LANGUAGE']
bridge.messages=[dict(role='user',text='Hello'),dict(role='assistant',text='Local preview')]
engine=QQmlApplicationEngine();warnings=[]
engine.warnings.connect(lambda errors:(warnings.extend(e.toString() for e in errors),print('\n'.join(e.toString() for e in errors),flush=True)))
engine.rootContext().setContextProperty('B',bridge)
engine.load(QUrl.fromLocalFile(str(ROOT/'doai/qml/Island.qml')))
assert engine.rootObjects(),'QML failed to load'
window=engine.rootObjects()[0];bridge.bind(window)
for _ in range(20):
    QTest.qWait(25)
    if not window.mask().isEmpty():break
assert not window.mask().isEmpty(),'Initial input mask was not applied'
assert not window.mask().contains(QPoint(0,0)),'Transparent corner captures clicks'
bridge.pool.waitForDone(5000);app.processEvents()
bridge.clock.stop()
window.setProperty('dialogOpen',True);app.processEvents()
assert bridge.form_active,'File chooser must prevent the panel from auto-hiding'
assert bridge.dialog_active,'File chooser must hold auto-hide independently of editor focus'
window.setProperty('dialogOpen',False);app.processEvents()
assert not bridge.form_active,'Closing the file chooser must release the auto-hide hold'
header_pixels=[]
def snapshot():
    image=window.grabWindow()
    if bridge.level>1 and bridge.config.island_theme=='dark':
        surface=window.findChild(QObject,'islandSurface')
        x,y,w,h=(surface.property(k) for k in ('x','y','width','height'))
        ratio=window.devicePixelRatio()
        chrome=sum(image.pixelColor(px,py).red()>100 for px in range(round((x+w-135)*ratio),round((x+w-10)*ratio)) for py in range(round((y+7)*ratio),round((y+32)*ratio)))
        assert chrome>40*ratio*ratio,f'Missing header controls on {bridge.page or bridge.tab}: {chrome}'
        # Assert the shell survives every clipped page and language transition.
        assert window.y()==window.screen().geometry().top(),'Island is not flush with the monitor top'
        assert window.mask().contains(QPoint(round(x+2),round(y+2))),'Square top corner is missing'
        for px,py in ((x+2,y+h/2),(x+w-2,y+h/2),(x+w/2,y+h-2)):
            ix,iy=round(px*ratio),round(py*ratio)
            assert any(image.pixelColor(ix+dx,iy+dy).red()>10 for dx in (-1,0,1) for dy in (-1,0,1)),f'Missing shell on {bridge.page or bridge.tab}'
    return image

sample=dict(id='preview',agent='Claude Code',updated=100,weekly_usage=53,project='Do AI',cwd=str(ROOT),active=False,status='done',step=3,periods=[[100,225]],action='Reviewing changes',message='Updated the island interface. All checks passed.',file='doai/qml/Island.qml',diff='--- Island.qml\n+++ Island.qml\n@@ -1,2 +1,2 @@\n-width: 320\n+width: 680\n radius: 28',added=1,removed=1,subagents={},terminal={},usage=36)
from doai.services.plan_usage import codex_plan,claude_plan
import time
sample['plan']=claude_plan({'five_hour':{'used_percentage':36,'resets_at':time.time()+7200},'seven_day':{'used_percentage':53,'resets_at':time.time()+86400}})
bridge.codex_usage=codex_plan({'rateLimitsByLimitId':{'codex':{'planType':'plus','primary':{'usedPercent':22,'resetsAt':time.time()+4000,'windowDurationMins':300},'secondary':{'usedPercent':47,'resetsAt':time.time()+86400,'windowDurationMins':10080}},'review':{'limitName':'Review','primary':{'usedPercent':10,'windowDurationMins':1440}}}})
bridge.catalog_rows=[dict(id='codex',name='Codex',installed=True),dict(id='gemini',name='Gemini CLI',installed=False)]
bridge.load_sessions([sample])
out=Path(os.environ.get('DOAI_QML_ARTIFACTS',str(ROOT/'artifacts'/'island')));out.mkdir(parents=True,exist_ok=True)
for tab in ('home','claude','music','chat','camera','timer','inbox','clipboard','notes','agents','mail','whatsapp','telegram','instagram'):
    bridge.action('tab','{"tab":"'+tab+'"}')
    QTest.qWait(650)
    snapshot().save(str(out/(tab+'.png')))
    if tab=='camera':
        # Exercise preview delivery and page teardown using a generated frame.
        # No QCamera is ever constructed or activated by this check.
        from unittest.mock import Mock
        from PySide6.QtGui import QImage,QColor
        from PySide6.QtMultimedia import QVideoFrame
        camera=bridge.camera_service
        camera.device=Mock();camera.device.isActive.return_value=True;camera.requested=True
        frame=QImage(640,480,QImage.Format_RGB32);frame.fill(QColor('white'))
        camera._frame(QVideoFrame(frame));camera.changed.emit();QTest.qWait(400)
        active=snapshot();ratio=window.devicePixelRatio()
        assert active.pixelColor(round(window.width()/2*ratio),round(140*ratio)).red()>240,'Camera preview is not receiving frames'
        active.save(str(out/'camera-synthetic.png'))
        bridge.conversation_service.answer='Synthetic preview — no webcam capture.';bridge.conversation_service.changed.emit()
        bridge.action('tab','{"tab":"chat"}');QTest.qWait(250)
        bridge.action('tab','{"tab":"camera"}');QTest.qWait(400)
        assert camera.latest.isValid(),'Changing pages must not discard a live frame'
        snapshot().save(str(out/'camera-answer.png'))
        camera.stop();QTest.qWait(200)
        assert not camera.latest.isValid() and not camera.requested
    if tab=='chat':
        surface=window.findChild(QObject,'islandSurface')
        assert round(surface.property('width'))==520 and round(surface.property('height'))==310
        corner_image=snapshot();ratio=window.devicePixelRatio()
        x,y,r=surface.property('x'),surface.property('y'),surface.property('radius')
        # Bottom-left arc remains continuous; both top corners are square and flush.
        for angle in range(90,181,3):
            px=round((x+r+(r-2)*math.cos(math.radians(angle)))*ratio)
            py=round((y+surface.property('height')-r+(r-2)*math.sin(math.radians(angle)))*ratio)
            assert any(corner_image.pixelColor(px+dx,py+dy).red()>10 for dx in (-1,0,1) for dy in (-1,0,1)),f'Clipped corner at {angle} degrees'
    if tab=='music':
        music=next(item for item in window.findChildren(QObject) if item.property('section')=='library')
        for section in ('radio','favorites','spotify'):
            music.setProperty('section',section);QTest.qWait(300);snapshot().save(str(out/('music-'+section+'.png')))
    if tab=='agents':
        form=next(item for item in window.findChildren(QObject) if item.property('adding') is not None)
        form.setProperty('adding',True);QTest.qWait(650)
        snapshot().save(str(out/'agents-add.png'))
        form.setProperty('adding',False)
    if tab=='mail':
        bridge.config.mail_enabled=True
        bridge.mail_rows=[dict(id='preview',sender='Example <hello@example.com>',subject='Local test message',date='29 Oct 2026',unread=True)]
        bridge.mail_unread=1;bridge.changed.emit();QTest.qWait(650)
        snapshot().save(str(out/'mail-connected.png'))
        bridge.config.mail_enabled=False
for source in ('claude','codex'):
    bridge.plan_source=source;bridge.page='plan';bridge.level=3;bridge.changed.emit();QTest.qWait(650)
    snapshot().save(str(out/('plan-'+source+'.png')))
for page in ('catalog','settings','permissions','volume','hooks','onboarding','notetaker','voice_review','addons'):
    bridge.page=page;bridge.level=3;bridge.changed.emit();QTest.qWait(650)
    snapshot().save(str(out/(page+'.png')))
    if page=='settings':
        settings=next(item for item in window.findChildren(QObject) if item.property('section')=='general')
        for section in ('voice','ai','advanced'):
            settings.setProperty('section',section);QTest.qWait(350)
            snapshot().save(str(out/('settings-'+section+'.png')))
        settings.setProperty('section','general')
for skin in ('orbit','seed','ribbon','cat','ghost','moth','nova'):
    bridge.config.mascot_skin=skin;bridge.page='';bridge.tab='home';bridge.changed.emit();QTest.qWait(300)
    snapshot().save(str(out/('skin-'+skin+'.png')))
window.setProperty('languageOpen',True);QTest.qWait(350)
snapshot().save(str(out/'languages.png'));window.setProperty('languageOpen',False)
for language in ('kk','en','ru'):
    bridge.action('set_language','{"language":"'+language+'"}')
    bridge.action('tab','{"tab":"chat"}');QTest.qWait(650)
    snapshot().save(str(out/('chat-'+language+'.png')))
# Drafts survive page transitions, and the real Enter handler sends once.
window.setProperty('draftText','Draft survives navigation')
bridge.page='settings';bridge.changed.emit();QTest.qWait(350)
bridge.action('tab','{"tab":"chat"}');QTest.qWait(350)
editor=window.findChild(QObject,'chatComposer')
assert editor.property('text')=='Draft survives navigation'
original_send=bridge.send;sent=[];bridge.send=lambda text:sent.append(text)
window.requestActivate();bridge.focusInput.emit();QTest.qWait(150)
assert editor.property('activeFocus'),'Chat composer did not receive keyboard focus'
QTest.keyClick(window,Qt.Key_Return)
QTest.qWait(100)
assert sent==['Draft survives navigation'],sent
assert window.property('draftText')==''
bridge.send=original_send
# Switching the voice from settings must terminate an ongoing conversation;
# the chat microphone must finish that conversation's own recording event.
from PySide6.QtQml import QQmlExpression
from unittest.mock import Mock
original_stop=bridge.stop_speech;bridge.stop_speech=Mock()
call=bridge.conversation_service
call.active=True;call.owns_turn=True;call.phase='call_speaking';bridge.busy=True
expression=QQmlExpression(engine.rootContext(),window,"act('voice_reset', {})");expression.evaluate()
assert not expression.hasError() and not call.active and not bridge.busy
call.active=True;call.owns_turn=True;call.pending=True;call.phase='call_listening'
call.finish_phrase.clear()
expression=QQmlExpression(engine.rootContext(),window,"act('voice', {})");expression.evaluate()
assert not expression.hasError() and call.finish_phrase.is_set()
call.pending=False;call.stop();bridge.stop_speech=original_stop
bridge.voice_only=True;bridge.level=1;bridge.page='';bridge.mood='listening';bridge.changed.emit();QTest.qWait(400)
assert window.property('voiceSurface') is True
assert window.findChild(QObject,'voiceMascot').property('visible')
assert not window.findChild(QObject,'islandHeader').property('visible')
snapshot().save(str(out/'voice-skin.png'))
bridge.confirm('Open Notepad?\nnotepad.exe',lambda:None,True);QTest.qWait(650);snapshot().save(str(out/'approval.png'))
assert window.property('voiceSurface') is False,'Critical approval must remain visible'
bridge.approval['questions']=[dict(question='Choose the layout',header='Layout',options=[dict(label='Compact',description='Small island'),dict(label='Expanded',description='Dashboard')],multiSelect=False)]
bridge.changed.emit();QTest.qWait(650);snapshot().save(str(out/'question.png'))
bridge.action('collapse');bridge.config.island_theme='light';bridge.action('tab','{"tab":"home"}');QTest.qWait(650);snapshot().save(str(out/'light.png'))
bridge.config.mascot_skin='orbit';bridge.config.island_theme='dark';bridge.action('hide');QTest.qWait(400);snapshot().save(str(out/'mini.png'))
bridge.clock.stop();bridge.cancelled.set();bridge.pool.waitForDone(5000);app.processEvents()
window.hide()
# Destroy QML while its Python context object is still alive.
from shiboken6 import delete
delete(engine)
assert not warnings,'\n'.join(warnings)
print('QML pages and approval states clean',flush=True)
