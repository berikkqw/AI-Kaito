"""Report illustrations from current UI, isolated demo profile, no live services."""
import os,sys,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'.deps'),str(ROOT)]
os.environ['DOAI_DATA_DIR']=str(ROOT/'.test-data/report2026/ui-data')
os.environ['QT_QPA_PLATFORM']='offscreen'
os.environ['QT_QUICK_BACKEND']='software'
os.environ['QSG_RENDER_LOOP']='basic'
from PySide6.QtCore import QUrl,QObject
from PySide6.QtWidgets import QApplication
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtQuickControls2 import QQuickStyle
from PySide6.QtTest import QTest
from PySide6.QtGui import QFontDatabase,QFont
from doai.config import Config,save_config
save_config(Config(name='Кайто',language='kk',provider='demo',active_agent='demo',voice_enabled=False,wake_word_enabled=False,reduce_motion=True,island_theme='dark'))
app=QApplication([]);app.setQuitOnLastWindowClosed(False);QQuickStyle.setStyle('Basic')
for font in ('segoeui.ttf','segoeuib.ttf','seguisb.ttf','SegUIVar.ttf','arial.ttf'):
 QFontDatabase.addApplicationFont(str(Path(os.environ['WINDIR'])/'Fonts'/font))
app.setFont(QFont('Segoe UI',10))
from doai.services.accounts import AccountStore,activate
from doai.services.account_ui import AccountDialog,open_profile
store=AccountStore(Path(os.environ['DOAI_DATA_DIR']))
try:uid=store.register('Демонстрациялық профиль','demo@example.test','Example-pass-123','Example-pass-123')
except ValueError:uid=store.login('demo@example.test','Example-pass-123')
activate(store,uid)
from doai.island import IslandController
b=IslandController(app,integration=False);b.clock.stop();b.pool.waitForDone(5000);b.level=3;b.pinned=True
out=ROOT/'artifacts/reports2026/screens';out.mkdir(parents=True,exist_ok=True)
engine=QQmlApplicationEngine();warnings=[];engine.warnings.connect(lambda rows:warnings.extend(r.toString() for r in rows))
engine.rootContext().setContextProperty('B',b);engine.load(QUrl.fromLocalFile(str(ROOT/'doai/qml/Island.qml')))
w=engine.rootObjects()[0];b.bind(w)
rows=[]
def shot(name,title,window=w):
 b.changed.emit();QTest.qWait(450)
 img=window.grabWindow() if hasattr(window,'grabWindow') else window.grab()
 assert img.save(str(out/(name+'.png')))
 rows.append(dict(id=name,title=title,width=img.width(),height=img.height()))
pages=[('quick_panel','Жылдам құралдар'),('home_agents','Агенттер'),('appearance','Кейіпкерлер'),('addons','Бөлімдер мәзірі'),('settings','Баптаулар'),('personal','Жад және жоспар'),('routines','Сценарийлер'),('dictionary','Жеке сөздік'),('action_history','Әрекеттер тарихы'),('study','Оқу'),('work','Жұмыс сессиялары'),('screen_help','Экранды талдау'),('guidance','Экран бойынша нұсқау'),('translator','Аудармашы'),('alarms','Будильниктер'),('business','Пошта және бизнес'),('binance','Активтер'),('workspace','Жұмыс кеңістігі'),('phone','Телефон'),('permissions','Рұқсаттар'),('hooks','Claude интеграциясы'),('plan','Қолдану лимиттері')]
shot('home','Басты интерфейс')
for page,title in pages:
 b.page=page;shot(page,title)
for tab,title in [('chat','ЖИ чаты'),('notes','Жазбалар'),('mail','Пошта'),('github','GitHub'),('clipboard','Алмасу буфері'),('camera','Камера'),('whatsapp','WhatsApp'),('telegram','Telegram'),('instagram','Instagram')]:
 b.page='';b.tab=tab;shot(tab,title)
b.page='settings';shot('settings-general','Жалпы баптаулар')
settings=w.findChild(QObject,'voiceSettings')
if settings:
 for section,title in [('voice','Дауыс баптаулары'),('screen','Экран баптаулары')]:
  settings.setProperty('section','advanced' if section=='screen' else section);shot('settings-'+section,title)
b.page='';b.tab='home'
b.action('claude_window','');QTest.qWait(400)
popup=w.findChild(QObject,'claudeWindow')
if popup:shot('claude-window','Claude терминалы',popup);popup.hide()
b.action('tab',json.dumps({'tab':'music'}));QTest.qWait(500)
popup=w.findChild(QObject,'musicWindow')
if popup:shot('music-window','Яндекс Музыка терезесі',popup);popup.hide()
d=AccountDialog(store);d.show()
for i,name,title in [(0,'login','Аккаунтқа кіру'),(1,'register','Тіркелу'),(2,'reset','Құпиясөзді қалпына келтіру')]:
 d.tabs.setCurrentIndex(i);QTest.qWait(250);shot(name,title,d)
d.reject();open_profile(b);d=b.account_dialog
for i,name,title in [(0,'profile','Жеке профиль'),(1,'password','Құпиясөзді өзгерту'),(2,'smtp','SMTP баптауы')]:
 d.tabs.setCurrentIndex(i);QTest.qWait(250);shot(name,title,d)
d.reject()
(out.parent/'screens.json').write_text(json.dumps(dict(screens=rows,warnings=warnings,synthetic=True),ensure_ascii=False,indent=2),encoding='utf-8')
print('Captured',len(rows),'screens; warnings:',len(warnings))
b.cancelled.set();b.utilities.timer.stop();b.messengers.shutdown();b.spotify.close();b.pool.waitForDone(5000);w.hide()
