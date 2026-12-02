"""Build two individual Word reports from the supplied rubric and real UI evidence."""
from pathlib import Path
import sys,json,hashlib,ast
from collections import Counter
from docx import Document
from docx.shared import Cm,Pt,RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from PIL import Image
from report2026_content import BERIK,ERMEK
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'reports/2026-11-24';OUT.mkdir(parents=True,exist_ok=True)
QA=ROOT/'.test-data/report2026';QA.mkdir(parents=True,exist_ok=True)
REF=Path(r'C:\Users\ASUS\Downloads\Орындау нысаны 13.docx')
(QA/'artifact.md').write_text(f'''# Report contract
Reference: {REF}
SHA256: {hashlib.sha256(REF.read_bytes()).hexdigest()}
Reference is a requirements document, not a fillable report template. Preserve it unchanged.
Reference has 4 rendered pages and one A4 section. Required report geometry: A4, left 3 cm, right 1.5 cm, top/bottom 2 cm.
Explicit report typography: Times New Roman 14 pt, line spacing 1.5. Black headings, numbered pages, labelled figures/tables.
Main report length 9–15 pages excluding appendices. Title, contents, introduction, individual role, 17 requirements, status table, tests, issues, contribution, conclusion, appendices.
The supplied role list has 19 items: first 17 become requirements; writing and defence become individual contribution/conclusion.
Current UI images use isolated synthetic account, no live third-party account access. All 43 screens are included in each report as a reference atlas with role-specific captions.
Former comparison UI is removed from main navigation; do not present it as current functionality. No invented university, instructor, group or network test results.
Rendering: packaged render_docx.py attempted, but LibreOffice missing. Use installed Word COM to paginate/export PDF and bundled pypdfium2 to inspect all pages. Word updates TOC and page fields.
Retain DOCX deliverables and reproducible sources; render PNGs and PDFs are QA only.
''',encoding='utf-8')

SCREEN_DESCRIPTIONS={
'home':'Кейіпкер, агент таңдау және төменгі панель көрсетілген. Белгішені басу тиісті бөлімді ашады.',
'quick_panel':'Таймер, музыка және қызмет батырмалары бір панельге жиналған. Әр белгіше контроллердің жеке әрекетіне байланысты.',
'home_agents':'Провайдерлерді қосу және таңдау тізімі. Бұл рейтинг емес, агентке қолжетімділікті басқару экраны.',
'appearance':'Кейіпкерлер галереясы және көрініс параметрлері. Таңдалған бейне негізгі панельге қолданылады.',
'addons':'Қосымша бөлімдер белгішелер бойынша топтастырылған. Мәзір навигацияның бір нүктесін береді.',
'settings':'Жалпы баптаулардың ықшам интерфейсі. Сол жақтағы белгіше оң жақтағы параметрлер тобын өзгертеді.',
'personal':'Жад және жоспар бөлімі. Мәліметтер жергілікті базаға сақталады; сынақ профилінің бастапқы күйі көрсетілген.',
'routines':'Бірнеше қадамнан тұратын сценарийлер тізімі. Қадамдар кейін ретімен орындалатын командаларға түрленеді.',
'dictionary':'Жеке сөздік беті. Пайдаланушының нақты енгізген түзетулері дауыс командаларын түсіндіруге көмектеседі.',
'action_history':'Әрекеттер журналы. Жаңа профильде тарих бос; шынайы әрекеттерді ойдан толтыру қолданылған жоқ.',
'study':'Құжат, тақырып немесе сұрақпен жұмыс істеу аймағы. Түсіндіру мен мазмұндау қосылған ЖИ арқылы орындалады.',
'work':'Жұмыс сессияларын сақтау беті. Аяқталған жұмыс пен келесі қадамды жеке жазбаға біріктіреді.',
'screen_help':'Экран аймағын талдауға арналған басқару беті. Талдау сұранысы таңдалған дерек пен агентке байланысты.',
'guidance':'Экран бойынша қадамдық көмек. Нұсқау болмаған кезде бос күй көрсетіледі.',
'translator':'Аударма мен оның журналына арналған жеке бет. Бұл сурет нақты модель жауабының сапасын дәлелдемейді.',
'alarms':'Атаулы будильниктерді басқару бөлімі. Уақыт пен қайталану шарттары жергілікті сақталады.',
'business':'Кездесулер, клиенттер және ақша жазбаларына арналған жұмыс орталығы. Негізгі есептеу қызметі кіріс пен шығысты жинақтайды.',
'binance':'Активтер мен нарық деректерінің интерфейсі. Осы түсірілімде нақты биржалық аккаунт қосылмаған.',
'workspace':'Жұмыс бумасы мен оған қатысты баптаулар. Құжатқа қолжетімділік пайдаланушы таңдаған аймаққа сүйенеді.',
'phone':'Телефонды байланыстыру басқаруы. Құрылғы қосылмаған күйі көрсетілген; нақты жұптастыру осы есепте сыналмады.',
'permissions':'Рұқсаттарды басқару беті. Автоматты әрекеттің шекарасы қолданба саясатымен бірге анықталады.',
'hooks':'Claude интеграциясының баптаулары. Сыртқы CLI сеансы жергілікті Кайто аккаунтынан бөлек басқарылады.',
'plan':'Қолдану лимиттері және провайдер ақпараты. Көрсетілмеген шот балансы немесе квота есеп үшін ойдан толтырылмады.',
'chat':'ЖИ чатының мәтін енгізу және жауап оқу аймағы. Жеке хаттар орнына жаңа профильдің бос чаты берілген.',
'notes':'Жазбаларды енгізу және іздеу интерфейсі. Жазбалар пайдаланушының жергілікті жұмыс аймағына тиесілі.',
'mail':'IMAP серверіне қосылу формасы. Бұл экран хат оқу қызметіне жатады, есеп жіберу формасы емес.',
'github':'GitHub репозиторийімен жұмыс істеу бөлімі. Есеп үшін тіркелгі қосу немесе репозиторий жариялау орындалған жоқ.',
'clipboard':'Алмасу буферінің сақталған элементтеріне арналған аймақ. Жеке буфер мазмұны түсірілімге енгізілмеді.',
'camera':'Камераның басқару көрінісі. Құрылғы қосылмаған; нақты бейне алынған жоқ.',
'whatsapp':'WhatsApp қызметінің негізгі панелі. Авторизациясыз бастапқы күй көрсетілген, жеке чаттар қолданылмады.',
'telegram':'Telegram қосылу және QR арқылы кіру батырмасы. Нақты QR сеансы мен контакт деректері берілген жоқ.',
'instagram':'Instagram стиліндегі панель, жүрекше және чат белгішесі. Стористер аккаунтқа кіргеннен кейін жүктелуге тиіс.',
'settings-general':'Профиль, тіл және жалпы режимдер баптауы. Өзгерістер қолданба конфигурациясына байланысады.',
'settings-voice':'Дауыс пен микрофон параметрлері. Сурет интерфейсті көрсетеді, микрофондағы тану дәлдігін өлшемейді.',
'settings-screen':'Экранға қатысты параметрлер аймағы. Қолжетімді өрістер таңдалған бөлімнің күйіне тәуелді.',
'claude-window':'Үш түсті батырмасы бар жеке Claude терезесі. Мәтін енгізу мен жауап көрсету бір терезеге біріктірілген.',
'music-window':'Кайто жанынан ашылатын Яндекс Музыка терезесі. Аккаунт қосылмаған күйі; осы сурет дыбыс ойналғанының дәлелі емес.',
'login':'Кіру формасы. Жарамды сеанс жоқ кезде осы қақпа негізгі қызметтердің іске қосылуынан бұрын көрсетіледі.',
'register':'Аты, email, құпиясөз және қайталау өрістері. Мәлімет AccountStore тексеруінен кейін сақталады.',
'reset':'Бір реттік код арқылы құпиясөзді қалпына келтіру. Нақты хат жеткізу үшін SMTP баптауы қажет.',
'profile':'Аты, email, сипаттама және фото басқаруы. Сақтау мен аккаунттан шығу негізгі әрекеттер ретінде көрсетілген.',
'password':'Ескі және жаңа құпиясөзді енгізу беті. Сәтті өзгеріс бұрынғы сақталған сеансты жарамсыз етеді.',
'smtp':'SMTP сервері мен жіберуші параметрлері. Пошта құпиясөзі аккаунтқа қатысты қорғалған сақтау арқылы алынады.'}

def p(doc,text='',bold=False,align=None,indent=True):
 para=doc.add_paragraph();para.paragraph_format.first_line_indent=Cm(1.25 if indent else 0)
 para.alignment=align if align is not None else WD_ALIGN_PARAGRAPH.JUSTIFY
 run=para.add_run(text);run.bold=bold
 return para
def h(doc,text,level=1):
 x=doc.add_heading(text,level);x.paragraph_format.first_line_indent=Cm(0);return x
def page(doc):doc.add_page_break()
def field(para,instr):
 r=OxmlElement('w:r');f=OxmlElement('w:fldSimple');f.set(qn('w:instr'),instr)
 t=OxmlElement('w:t');t.text='';r.append(t);f.append(r);para._p.append(f)
def table(doc,heads,rows,widths):
 t=doc.add_table(rows=1,cols=len(heads));t.autofit=False
 for i,(c,text) in enumerate(zip(t.rows[0].cells,heads)):
  c.text=text;c.width=Cm(widths[i]);shade=OxmlElement('w:shd');shade.set(qn('w:fill'),'E7E6E6');c._tc.get_or_add_tcPr().append(shade)
  for r in c.paragraphs[0].runs:r.bold=True
 rep=OxmlElement('w:tblHeader');t.rows[0]._tr.get_or_add_trPr().append(rep)
 for vals in rows:
  cells=t.add_row().cells
  for i,(c,text) in enumerate(zip(cells,vals)):c.text=str(text);c.width=Cm(widths[i])
 for row in t.rows:
  cant=OxmlElement('w:cantSplit');row._tr.get_or_add_trPr().append(cant)
  for c in row.cells:
   pr=c._tc.get_or_add_tcPr();b=OxmlElement('w:tcBorders')
   for side in ['top','left','bottom','right']:
    e=OxmlElement('w:'+side);e.set(qn('w:val'),'single');e.set(qn('w:sz'),'4');e.set(qn('w:color'),'D9D9D9');b.append(e)
   pr.append(b)
   for para in c.paragraphs:
    para.paragraph_format.first_line_indent=Cm(0);para.paragraph_format.space_after=Pt(0);para.paragraph_format.space_before=Pt(0)
 return t

def base():
 d=Document();s=d.sections[0];s.page_width=Cm(21);s.page_height=Cm(29.7)
 s.left_margin=Cm(3);s.right_margin=Cm(1.5);s.top_margin=s.bottom_margin=Cm(2)
 s.header_distance=s.footer_distance=Cm(1)
 for name in ['Normal','Title','Heading 1','Heading 2','Heading 3','Caption','TOC Heading']:
  try:style=d.styles[name]
  except KeyError:continue
  style.font.name='Times New Roman';style.font.size=Pt(14);style.font.color.rgb=RGBColor(0,0,0)
  style.paragraph_format.line_spacing=1.5;style.paragraph_format.space_after=Pt(0);style.paragraph_format.space_before=Pt(0)
  style._element.get_or_add_rPr().rFonts.set(qn('w:eastAsia'),'Times New Roman')
 d.styles['Normal'].paragraph_format.widow_control=True
 for style in d.styles:
  for border in list(style.element.iter(qn('w:pBdr'))):border.getparent().remove(border)
 for name in ['Heading 1','Heading 2','Heading 3']:
  d.styles[name].font.bold=True;d.styles[name].paragraph_format.space_after=Pt(6);d.styles[name].paragraph_format.space_before=Pt(6)
 footer=s.footer.paragraphs[0];footer.alignment=WD_ALIGN_PARAGRAPH.CENTER;field(footer,'PAGE')
 return d

def tests_for(role):
 if role=='berik':return [
 ('Профильді сақтау','Атын «Берік» деп өзгерту; бөтен аккаунттың email адресін енгізіп көру.','Жаңа ат сақталады; қайталанатын email қабылданбайды.','Екі шарт та орындалды.','tests/test_accounts.py — test_profile_password_and_unique_email'),
 ('Профиль фотосы','800×600 сынақ кескінін, кейін мәтіннен жасалған жалған PNG файлды таңдау.','Жарамды фото ықшамдалады; қате файл бұрынғы фотосын бұзбайды.','Сақталған сурет ені 384 пиксельден аспады; қате файл қабылданбады.','tests/test_accounts.py — test_photo_validated_and_persistent'),
 ('Жоспарды өңдеу','Жад жазбасын өзгерту және бұрыннан бар атауды қайталау.','Идентификатор сақталады; қайталанған атау бастапқы деректі өзгертпейді.','Өзгеріс атомарлы орындалды, қайталанатын түзету тоқтатылды.','tests/test_personal.py — test_memory_edit_keeps_identity_and_duplicate_edit_is_atomic'),
 ('Қаржылық көрсеткіш','Кіріс 10.15, шығыс 3.10 және екі қосымша жазба енгізу.','Баланс 7.05, жазба саны 4.','Екі мән де күтілгендей шықты.','tests/test_business_hub.py — test_records_and_exact_totals'),
 ('Навигация экрандары','Оқшауланған профильде 43 бөлім мен терезені ашып, суретін сақтау.','Экрандар жүктеліп, PNG файлдар жасалады.','43 сурет алынды; күй байланысына қатысты бір ескерту қалды.','tools/report2026_capture.py; artifacts/reports2026/screens.json'),
 ('Аккаунттан шығу','Сеансты сақтау, жаңа AccountStore ашу, кейін forget орындау.','Қайта ашқанда сеанс бар; шыққаннан кейін жоқ.','Екі шарт та тестте расталды.','tests/test_accounts.py — test_remembered_session_survives_restart_and_logout')]
 return [
 ('Қайта кіру және оқшаулау','Бірінші және екінші аккаунт жасау; қойманы қайта ашып логин жасау.','Бірінші аккаунт ескі дерегін сақтайды; екіншісі жеке каталог алады.','Бұрынғы чат сақталды, екінші каталогқа көшірілмеді, логин өтті.','tests/test_accounts.py — test_first_account_preserves_legacy_next_is_isolated'),
 ('Сеанстың жарамдылығы','Құпиясөзді өзгерту және токен файлын бүлдіру.','Екі жағдайда да автоматты кіру қабылданбайды.','remembered әдісі None қайтарды.','tests/test_accounts.py — test_changed_password_and_corrupt_token_require_login'),
 ('Қалпына келтіру коды','SMTP жіберушісін алмастырып код алу; жаңа құпиясөз орнату; кодты қайталау.','Жаңа құпиясөз жұмыс істейді; код бір рет қана өтеді.','Кіру сәтті, қайталанған код қабылданбады; нақты хат жіберілмеді.','tests/test_accounts.py — test_password_reset_activates_after_delivery_only'),
 ('Құжат оқу','Қазақша DOCX, мәтіні бар PDF және көлемі шектелген TXT файлдарын өңдеу.','Мәтін мен дерек орны алынады; артық көлем белгіленеді.','DOCX абзацтары, PDF бет белгісі және TXT шегі тексерілді.','tests/test_learning_tools.py — DOCX, PDF, file_and_text_limits тесттері'),
 ('Чат тарихы','Жазу кезінде уақытша файл бұғатталуын және соңғы жазу қатесін имитациялау.','Қайта жазу қауіпсіз; тұрақты қате болса бұрынғы файл қалады.','Екі қорғаныс сценарийі өтті.','tests/test_chat_sessions.py — background_write_retries және permanent_write_error тесттері'),
 ('Күндік жоспар','Мерзімі өткен, бүгінгі және мерзімсіз тапсырмаларды біріктіру.','Тапсырмалар тиісті ретпен, қайталанбай көрінеді.','Күндік жоспардың біріктіру шарты орындалды.','tests/test_personal.py — test_daily_agenda_combines_overdue_today_and_unscheduled_without_duplicates')]

def append_screens(d,role):
 page(d);h(d,'А қосымшасы Бағдарлама экрандарының толық шолуы')
 p(d,'Суреттер 2026 жылғы 24 қарашада бағдарламаның қазіргі бастапқы кодынан алынды. Олар жеке аккаунттары қосылмаған демонстрациялық профильге жатады. Бос тізімдер — сол профильдің бастапқы күйі. Нақты жеке хаттар, API кілттері, биржа қалдығы және тірі QR кодтары есепке енгізілген жоқ.')
 p(d,'Төмендегі атлас бағдарламаны толық көруге арналған. Берік пен Ермекке ортақ экрандардың болуы олардың жеке міндеттерінің бірдей екенін білдірмейді: негізгі мәтінде әрқайсысының жауапкершілігі бөлек талданды.')
 p(d,'Суреттегі экранның ашылуы ғана оның барлық желілік операциясы сәтті орындалғанын дәлелдемейді. Нақты жұмыс нәтижесі тест бөліміндегі дәлелмен бірге қаралады.')
 rows=json.loads((ROOT/'artifacts/reports2026/screens.json').read_text('utf-8'))['screens']
 # One tall view or two wide views per page, keeping captions readable.
 group=[];groups=[]
 for row in rows:
  tall=row['height']/row['width']>.85
  if tall:
   if group:groups.append(group);group=[]
   groups.append([row])
  else:
   group.append(row)
   if len(group)==2:groups.append(group);group=[]
 if group:groups.append(group)
 number=0
 for group in groups:
  page(d)
  for row in group:
   number+=1
   cap=p(d,f'А.{number} сурет — {row["title"]}',bold=True,align=WD_ALIGN_PARAGRAPH.CENTER,indent=False);cap.paragraph_format.keep_with_next=True
   path=ROOT/'artifacts/reports2026/screens'/(row['id']+'.png')
   width=min(15.2,12.5*row['width']/row['height']) if len(group)==1 else min(15.2,6.8*row['width']/row['height'])
   para=p(d,align=WD_ALIGN_PARAGRAPH.CENTER,indent=False);para.add_run().add_picture(str(path),width=Cm(width));para.paragraph_format.keep_with_next=True
   desc=SCREEN_DESCRIPTIONS[row['id']]
   if role=='berik':desc+=' Менің міндеттеріммен байланысы — орналасу, навигация және нәтиже күйін түсіндіру.'
   else:desc+=' Менің міндеттеріммен байланысы — енгізілген деректің қызметке өтуі, сақталуы және қате күйін өңдеу.'
   p(d,desc)

def snippet(file,name):
 text=(ROOT/file).read_text('utf-8');tree=ast.parse(text)
 for node in ast.walk(tree):
  if isinstance(node,(ast.FunctionDef,ast.AsyncFunctionDef)) and node.name==name:return ast.get_source_segment(text,node)
 raise ValueError(name)

def append_code(d,role):
 page(d);h(d,'Ә қосымшасы Құрылым және код дәлелдері')
 if role=='berik':
  h(d,'Ә1 Интерфейстің қызметтермен байланысы',2)
  for s in ['QML немесе QWidget формасы','↓ пайдаланушы әрекеті','IslandController немесе AccountDialog','↓ тексерілген шақыру','AccountStore және басқа services модульдері','↓ сақтау және нәтиже','SQLite немесе JSON → changed сигналы → интерфейс']:
   p(d,s,align=WD_ALIGN_PARAGRAPH.CENTER,indent=False)
  p(d,'Ә.1 схема — интерфейс пен логика байланысы. Пайдаланушы әрекеті деректерді сақтау әдісіне өтеді; нәтиже контроллердің күйін жаңартады. ЖИ жауабы мен желілік сұраныс ұзақ орындалуы мүмкін болғандықтан, күту күйі бөлек көрсетіледі.')
  codes=[('doai/services/business_hub.py','snapshot','Кіріс пен шығысты есептеу','SUM мәні ең кіші ақша бірлігімен алынады. Қалдық есептелгеннен кейін мәтінге екі ондық таңбамен түрленеді.'),('doai/services/answer_export.py','export_answer','Нәтижені файлға шығару','Әдістің алғашқы жолдары файл пішімін тексеріп, бірегей атау жасайды. Қалған тармақтар әр форматтың кітапханасын қолданады.')]
 else:
  h(d,'Ә1 Деректердің логикалық құрылымы',2)
  table(d,['Қойма','Негізгі кестелер немесе мазмұн'],[
   ['accounts.sqlite3','users, workspaces, remembered_sessions, resets, preferences, history'],
   ['assistant.sqlite3','tasks, task_events, memory, reminders, conversations'],
   ['work-center.sqlite3','records'],['chats.json','Вкладкалар, хабарламалар және агент күйі']], [5.5,11])
  p(d,'Ә.1 кесте — қолданылатын сақтау орындары. workspaces және remembered_sessions пайдаланушы идентификаторымен users кестесіне байланысады. tasks пен reminders арасындағы task_id логикалық байланысты береді; оны барлық кестеде SQL сыртқы кілті бар деп түсіндіруге болмайды.')
  p(d,'Аутентификация реті: іске қосу → токенді тексеру немесе логин → жұмыс аймағын таңдау → негізгі контроллер. Шығу реті: токенді жою → қызметтерді тоқтату → қайта кіру терезесі.')
  codes=[('doai/services/academic_store.py','password_hash','Құпиясөзді қауіпсіз сақтау','Код құпиясөз ұзындығын тексеріп, кездейсоқ salt және PBKDF2 хэшін қайтарады. AccountStore осы тексерілген әдісті мұрагерлік арқылы қайта қолданады.'),('doai/database.py','create_task','Тапсырманы базаға енгізу','Мәлімет task_values арқылы тексеріледі. Параметрленген INSERT пайдаланушы мәтінін SQL командасы ретінде орындамайды.')]
 for ix,(file,name,title,explanation) in enumerate(codes,2):
  page(d);h(d,f'Ә{ix} {title}',2)
  p(d,'Дереккөз: '+file+' → '+name,indent=False)
  code=snippet(file,name)
  if name=='export_answer':code='\n'.join(code.splitlines()[:11])
  # Preserve source text exactly, Word wraps long lines naturally.
  for line in code.splitlines():
   q=p(d,line or ' ',indent=False);q.alignment=WD_ALIGN_PARAGRAPH.LEFT
  p(d,explanation)
  p(d,'Бұл үзінді есептегі түсіндірмені нақты кодпен байланыстырады. Толық іске асыру мен импорттар көрсетілген файлда сақталған; қысқартылған үзінді өздігінен жеке орындалатын бағдарлама ретінде берілмейді.')
 page(d);h(d,'Пайдаланылған жоба материалдары')
 sources=['Орындау нысаны 13.docx — жеке есептің құрылымы мен рәсімдеу талаптары.','Пайдаланушы берген міндеттер мәтіні — Қалдарбек Берік пен Қалмен Ермектің 19 тармақтан тұратын жеке міндеттері.','Кайтоның 2026 жылғы 24 қарашадағы бастапқы коды: doai/island.py, doai/qml және doai/services.','docs/ACCOUNTS.md — аккаунт, профиль, сеанс және деректерді оқшаулау сипаттамасы.','artifacts/reports2026/tests.xml — 98 сәтті тест; business-tests.xml — 8 сәтті тест.','artifacts/reports2026/screens.json — 43 экран және QML ескертуінің хаттамасы.','artifacts/accounts/ui-validation.json және session-frozen-validation.json — аккаунт интерфейсі мен EXE-ні екі рет іске қосу тексерісі.']
 for i,s in enumerate(sources,1):p(d,f'{i}. {s}',indent=False)

def build(role,name,data):
 d=base()
 for _ in range(3):p(d)
 title=d.add_paragraph('Кайто жұмыс үстелі көмекшісі',style='Title');title.alignment=WD_ALIGN_PARAGRAPH.CENTER
 p(d,'Жоба бойынша жеке есеп',bold=True,align=WD_ALIGN_PARAGRAPH.CENTER)
 p(d,'Интерфейс және қолданбалық функциялар' if role=='berik' else 'Аккаунттар және бағдарламаның ішкі логикасы',align=WD_ALIGN_PARAGRAPH.CENTER)
 for _ in range(3):p(d)
 p(d,'Орындаған: '+name,align=WD_ALIGN_PARAGRAPH.RIGHT)
 p(d,'Міндеттер бөлінісі бойынша жеке жұмыс',align=WD_ALIGN_PARAGRAPH.RIGHT)
 for _ in range(4):p(d)
 p(d,'2026 жыл',align=WD_ALIGN_PARAGRAPH.CENTER)
 page(d);d.add_paragraph('Мазмұны',style='TOC Heading')
 q=p(d,indent=False);field(q,'TOC \\o "1-1" \\h \\z \\u')
 p(d,'Есептің негізгі бөлігінде 17 талап қарастырылған. Жіберілген тізімдегі 18 және 19 міндеттер жеке нәтижелер мен қорғау дайындығы бөлімінде қамтылды. Қосымшалар негізгі бөлімнің бет көлеміне кірмейді.')
 page(d);h(d,'1 Кіріспе және жеке рөл')
 p(d,'Кайто — Windows жүйесіне арналған жұмыс үстелі көмекшісі. Жобаның мақсаты — ЖИ чатын, дауыс командаларын, жергілікті жоспарлар мен сыртқы қызметтерді ықшам интерфейсте біріктіру. Пайдаланушы аккаунтқа кіргеннен кейін өз жұмыс аймағындағы деректермен жұмыс істейді. Қолданыстағы бағдарлама Python, PySide6, Qt Quick және SQLite технологияларына сүйенеді.')
 p(d,('Мен, Қалдарбек Берік, міндеттер бөлінісі бойынша дизайн, модульдер байланысы, навигация, негізгі функциялар, профиль, пошта, нәтижелерді көрсету және интерфейсті тексеру бөліктеріне жауаптымын. Есепте осы міндеттердің бағдарламада қалай жүзеге асқанын және қайсысының әлі толық тексерілмегенін көрсетемін.' if role=='berik' else 'Мен, Қалмен Ермек, міндеттер бөлінісі бойынша тіркелу, кіру, авторизация, құпиясөз қауіпсіздігі, деректер базасы, іздеу, тарих, ЖИ интеграциясы және сеансты аяқтау бөліктеріне жауаптымын. Есепте деректердің енгізілуінен сақталуына және интерфейске қайтарылуына дейінгі логиканы түсіндіремін.'))
 p(d,'Жеке жауапкершілік пайдаланушы берген тізім бойынша бөлінді. Код ортақ жобаға тиесілі болғандықтан, бір терезе екі қабаттың жұмысын біріктіруі мүмкін. Мысалы, профильдің орналасуы мен пайдаланушыға көрінуі интерфейс міндетіне, ал құпиясөзді тексеру мен сақтау деректер қабатына жатады.')
 p(d,'Есептің дәлелдері — қазіргі бастапқы код, бағдарламадан алынған экрандар және автоматты тест хаттамалары. Сыртқы аккаунт қажет ететін мүмкіндіктер үшін тексерілген шекара нақты жазылды. ЖИ нәтижесінің сапасы, пошта жеткізілімі немесе музыка ойналуы тек бос экранның ашылуына сүйеніп расталған жоқ.')
 for start in range(0,17,3):
  if start==0:page(d);h(d,'2 Жеке міндеттер бойынша орындалған жұмыс')
  for i in range(start,min(start+3,17)):
   title,status,a,b,e=data[i];h(d,f'2.{i+1} {title}',2)
   state=p(d);state.add_run('Мәртебе: '+status+'. ').bold=True;state.add_run(a)
   p(d,b)
   p(d,'Дәлел: '+e+'.',indent=False,align=WD_ALIGN_PARAGRAPH.LEFT)
 page(d);h(d,'3 Талаптардың орындалу кестесі')
 p(d,'3.1 кесте — жеке міндеттердің мәртебесі. «Ішінара» функцияның белгілі бір бөлігі бар екенін, бірақ барлық талап не нақты сыртқы тексеріс аяқталмағанын білдіреді.')
 shortB=['Дизайн','Құрылым','Навигация','Негізгі функциялар','Профиль терезесі','Профильді сақтау','Пошта сервисі','Кестелер мен графиктер','Есептеулер','Шешім қабылдау','ЖИ интерфейсі','Хат жіберу формасы','Нұсқаларды салыстыру','Деректерді тексеру','Есеп құру','Аккаунттан шығу','Тестілеу']
 shortE=['Тіркелу формасы','Тіркеуді сақтау','Кіру формасы','Авторизация','Құпиясөзді басқару','Қауіпсіздік және код','Деректер базасы','Іздеу интерфейсі','Сұраныстар','Тарих интерфейсі','ЖИ интеграциясы','Деректер формалары','Тарихты сақтау','Қателерді өңдеу','Экспорт','Сеансты аяқтау','Тестілеу']
 table(d,['№','Талап','Мәртебе'],[(i+1,(shortB if role=='berik' else shortE)[i],row[1]) for i,row in enumerate(data)],[1.0,9.5,6.0])
 counts=Counter(r[1] for r in data);p(d,f'Жиыны: орындалды — {counts["Орындалды"]}; ішінара орындалды — {counts["Ішінара орындалды"]}; орындалмады — 0. Мәртебелер өзіндік баға ретінде берілді; оқытушының қорытынды бағасын алмастырмайды.')
 tests=tests_for(role)
 for start in [0,3]:
  page(d)
  if start==0:h(d,'4 Тестілеу нәтижелері')
  else:h(d,'4 Тестілеу нәтижелерінің жалғасы',2)
  for i in range(start,start+3):
   title,action,expected,actual,evidence=tests[i];h(d,f'Тест {i+1} {title}',2)
   p(d,'Әрекет: '+action+' Күтілетін нәтиже: '+expected)
   p(d,'Нақты нәтиже: '+actual+' Мәртебе: '+('қате — ескерту бойынша жетілдіру қажет.' if role=='berik' and i==4 else 'сәтті.'))
   p(d,'Дәлел: '+evidence+'.',indent=False,align=WD_ALIGN_PARAGRAPH.LEFT)
 page(d);h(d,'5 Мәселелер және оларды шешу жолдары')
 p(d,'Скриншот түсіру кезінде Island.qml ішіндегі s қасиетінің binding loop ескертуі қалды. Экрандар сақталғанымен, бұл ескертуді жою үшін күйді есептеу мен сигналдардың өзара шақырылуын бөлек тексеру қажет. Есеп дайындау тапсырмасы аясында бағдарлама коды өзгертілмеді.')
 p(d,'Желілік қызметтерде тіркелгі, жазылым немесе SMTP баптауы қажет болуы мүмкін. Сондықтан нақты хат жеткізу мен ЖИ жауабының сапасын кейін иесінің қосылған аккаунтында тексеру керек. Ескі салыстыру модулі негізгі мәзірден алынғандықтан, оның мүмкіндіктері ағымдағы өнімге автоматты түрде телінбейді.')
 h(d,'6 Жеке нәтижелер және қорғауға дайындық')
 p(d,('Міндеттерім бойынша интерфейстің құрылымы, профиль, навигация және нәтижені көрсету тәсілдері жүйеленді. Қорғауда басты экраннан профильге өту, атауды сақтау, құралдар панелін ашу және кіріс пен шығыс есебін түсіндіру көрсетіледі. Жұмыс логикасын QML әрекетінен контроллерге дейін және қызметтен жаңарған көрініске дейін түсіндіре аламын.' if role=='berik' else 'Міндеттерім бойынша аккаунт қақпасы, пароль хэші, токен, жұмыс аймақтары және деректерді сақтау логикасы жүйеленді. Қорғауда тіркелу, қате парольді қабылдамау, қайта іске қосқанда сеансты сақтау және аккаунттан шығу көрсетіледі. Кодтың SQLite транзакцияларын, параметрленген сұраныстарын және журналды сақтау шарттарын түсіндіру негізгі назарда болады.'))
 h(d,'7 Қорытынды')
 p(d,'Кайтоның нақты іске асқан мүмкіндіктері жеке міндеттерге сәйкестендірілді. Екі жинақта барлығы 106 автоматты тест сәтті өтті; интерфейс шолуында 43 экран алынды. Аяқталмаған талаптар жасырылмай көрсетілді. Келесі басымдық — нақты сервис сынақтарын аяқтау, ЖИ сапасын үш деректер жиынында бағалау және қалған интерфейс ескертуін түзету.')
 append_screens(d,role);append_code(d,role)
 path=OUT/f'Кайто есебі — {name}.docx';d.save(path);print(path)
 return path

if __name__=='__main__':
 build('berik','Қалдарбек Берік',BERIK)
 build('ermek','Қалмен Ермек',ERMEK)
