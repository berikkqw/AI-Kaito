"""Real-shell visual checks for 0.26 pages with synthetic data only.

The microphone, camera, accounts and phone server remain off. Phone cards use
an in-memory protocol core, never a listener or a real paired device.
"""
from datetime import datetime
import json
import os
from pathlib import Path
import sys
from uuid import uuid4

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'.deps'),str(ROOT)]
os.environ['DOAI_DATA_DIR']=str(ROOT/'.test-data'/('assistant026-pages-'+uuid4().hex[:8]))
os.environ['QT_QUICK_CONTROLS_STYLE']='Basic'
from PySide6.QtCore import QObject,QPointF,QUrl,Qt
from PySide6.QtGui import QColor,QImage,QPainter
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtQuick import QQuickItem,QQuickWindow
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication
from doai.config import Config,save_config
from doai.island import IslandController
from doai.services.phone_pairing import PhoneCore,qr_data

save_config(Config(name='Kaito',provider='demo',active_agent='demo',voice_enabled=False,
                   wake_word_enabled=False,reduce_motion=True,startup_briefing=False))
app=QApplication([]);app.setQuitOnLastWindowClosed(False)
b=IslandController(app,integration=False);b.clock.stop();b.pinned=True
b.pool.waitForDone(5000);app.processEvents()
b.dictionary_rows=[b.dictionary_store.save(dict(word='Берік',aliases=['Бәрік','Берек'])),
                   b.dictionary_store.save(dict(word='YouTube',aliases=['ютуп']))]
b.history_rows=[dict(id='synthetic-one',title='Файлды жылжыту',time='14:03',detail='C:/Example/Notes.txt → C:/Example/Study/Notes.txt',status='done',undoable=True,reason=''),
                dict(id='synthetic-two',title='Дыбыс деңгейі',time='14:04',detail='50% → 20%',status='undone',undoable=False,reason=''),
                dict(id='synthetic-three',title='Сайтты ашу',time='14:05',detail='https://example.com',status='done',undoable=False,reason='Бұл әрекет кері қайтарылмайды.')]
b.checkpoints=[b.work_store.save(dict(title='Курстық жоба',done='Қазақша сөздік пен тарих панелі дайын.',next='Сөйлеуді және интерфейсті тексеру.'))]
b.study_state=dict(name='Synthetic study.pdf',answer='Оқу материалы: электр тізбегі.\n\nТок күші зарядтың уақытқа қатынасына тең: I = Q / t.\n\nӨзіңізді тексеріңіз: 12 Кл заряд 3 секундта өтсе, ток күші қандай?',status='',loading=False,busy=False,exercise=True)
b.guide=dict(steps=[dict(text='Суреттегі іздеу өрісін таңдаңыз.',x=100,y=180,width=160,height=40),dict(text='Көрсетілген мәзір батырмасын басыңыз.',x=300,y=300,width=70,height=30)],index=0,visible=False)
out=ROOT/'artifacts'/'assistant026-pages';out.mkdir(parents=True,exist_ok=True)
image=QImage(800,450,QImage.Format_RGB32);image.fill(QColor('white'))
painter=QPainter(image);painter.setPen(QColor('black'));font=painter.font();font.setPixelSize(30);painter.setFont(font)
painter.drawText(40,70,'Synthetic screen — no capture');painter.drawRect(40,120,360,60);painter.drawText(55,160,'Search');painter.drawRect(500,260,150,70);painter.drawText(515,305,'Menu');painter.end()
preview=out/'synthetic-screen.png';image.save(str(preview));b.screen_preview=QUrl.fromLocalFile(str(preview)).toString()
engine=QQmlApplicationEngine();warnings=[]
engine.warnings.connect(lambda errors:warnings.extend(error.toString() for error in errors))
engine.rootContext().setContextProperty('B',b)
engine.load(QUrl.fromLocalFile(str(ROOT/'doai/qml/Island.qml')))
assert engine.rootObjects(),warnings
window=engine.rootObjects()[0];b.bind(window);results=[];issues=[]


def scroll_parent(item,page):
    parent=item.parentItem()
    while parent is not None and parent is not page:
        if parent.property('contentY') is not None:return True
        parent=parent.parentItem()
    return False


def inspect(label):
    QTest.qWait(250)
    loader=window.findChild(QObject,'islandPageLoader');page=loader.property('item')
    for _ in range(15):
        if page is not None:break
        QTest.qWait(100);page=loader.property('item')
    if page is None:
        issues.append([label,'page failed to load']);return None
    if not (470<=page.width()<=510 and 170<=page.height()<=240):issues.append([label,'unexpected dimensions',str(page.size())])
    origin=page.mapToItem(window.contentItem(),QPointF(0,0))
    for item in page.findChildren(QQuickItem):
        if item.property('iconOnly') is None or not item.isVisible() or not item.width():continue
        point=item.mapToItem(window.contentItem(),QPointF(0,0))
        if point.x()<origin.x()-2:issues.append([label,item.property('text'),'left overflow'])
        if point.x()+item.width()>origin.x()+page.width()+2:issues.append([label,item.property('text'),'right overflow'])
        if not scroll_parent(item,page):
            if point.y()<origin.y()-2:issues.append([label,item.property('text'),'top overflow'])
            if point.y()+item.height()>origin.y()+page.height()+2:issues.append([label,item.property('text'),'bottom overflow',point.y()+item.height(),origin.y()+page.height()])
    assert not b.camera_service.requested and not b.recording and not b.wake_active and not b.barge_monitor.active
    assert b.phone_service.server is None
    window.grabWindow().save(str(out/(label+'.png')));results.append(label)
    return page


try:
    for theme in ('dark','light'):
        b.config.island_theme=theme
        for language in ('kk','ru','en'):
            b.config.language=language
            for name in ('dictionary','action_history','study','work','phone','guidance','screen_help'):
                b.page,b.level=name,3;b.changed.emit();label=f'{name}-{theme}-{language}'
                page=inspect(label)
                if page is None:continue
                if name=='dictionary':
                    page.edit(b.dictionary_rows[0]);inspect(label+'-editor')
                    field=page.findChild(QObject,'dictionaryWord');field.setProperty('text','Draft stays')
                    page.setProperty('saving',True);page.setProperty('submittedRevision',b.dictionary_revision)
                    b.dictionary_status='Synthetic validation error';b.changed.emit();QTest.qWait(70)
                    assert page.property('editing') and not page.property('saving')
                    assert field.property('text')=='Draft stays'
                    b.dictionary_status='';b.changed.emit()
                elif name=='work':
                    page.setProperty('editing',True);inspect(label+'-editor')
                elif name=='study':
                    b.study_state['busy']=True;b.study_state['status']='Synthetic loading state';b.changed.emit();inspect(label+'-busy')
                    b.study_state['busy']=False;b.study_state['status']='';b.changed.emit()
                elif name=='phone':
                    core=PhoneCore();b.phone_service.core=core
                    b.phone_service.url='https://192.0.2.123:12345/#synthetic-preview'
                    b.phone_service.qr=qr_data(b.phone_service.url)
                    b.phone_service.fingerprint='AA:'*31+'AA';b.phone_service.changed.emit();inspect(label+'-qr-preview')
                    core.pair(core.pair_token,'Synthetic phone','192.0.2.45');b.phone_service.changed.emit();inspect(label+'-approval')
                    b.phone_service.stop()
                elif name=='guidance':
                    b.guide['visible']=True;b.changed.emit();QTest.qWait(80)
                    overlays=[obj for obj in engine.rootObjects()[0].findChildren(QQuickWindow) if obj is not window]
                    assert overlays and any(item.isVisible() and item.flags()&Qt.WindowTransparentForInput for item in overlays),'Missing click-through guide overlay'
                    b.hide_guide()
    report=dict(rendered=len(results),themes=2,languages=3,warnings=list(dict.fromkeys(warnings)),issues=issues,account_access=False,sensors=False,phone_server=False)
    (out/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),'utf-8');print(json.dumps(report));assert not warnings and not issues,'UI validation failed; see report.json'
finally:
    b.shutdown();b.pool.waitForDone(5000);app.processEvents()
