from pathlib import Path
import base64, json, copy, html, os, sys, re
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

ROOT=Path(__file__).resolve().parent
ASSETS=ROOT/'assets'; ASSETS.mkdir(exist_ok=True)
PROJECT=ROOT.parents[1]
for p in ASSETS.glob('*.b64'):
    p.with_suffix('').write_bytes(base64.b64decode(p.read_text().strip()))

# Render only the locally authored Figma-source SVGs. No desktop is captured.
sys.path.insert(0,str(PROJECT/'.deps'))
os.environ['QT_QPA_PLATFORM']='windows'
from PySide6.QtWidgets import QApplication
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtGui import QImage,QPainter,QColor
from PySide6.QtCore import QByteArray
app=QApplication.instance() or QApplication([])
screens=PROJECT/'design/figma/DoAI-Figma/screens'

def render_svg(value,name):
    renderer=QSvgRenderer(QByteArray(value.encode('utf-8')))
    image=QImage(1280,1280,QImage.Format.Format_ARGB32);image.fill(QColor('#F1F3F6'))
    painter=QPainter(image);renderer.render(painter);painter.end();image.save(str(ASSETS/(name+'.png')))

edit=(screens/'task-edit.svg').read_text(encoding='utf-8')
render_svg(edit,'task-edit')
add=edit.replace('Істің егжей-тегжейі','Жаңа іс қосу').replace('ЖОСПАР · ӨҢДЕУ','ЖОСПАР · ЖАҢА ІС').replace('Дизайнды қарап шығу','Іс атауын енгізіңіз').replace('Орындалуда','Жаңа').replace('Жою','Бас тарту')
add=re.sub(r'<path data-name="Icon / trash"[^>]*/>', '', add)
render_svg(add,'task-add')

# Search is an explicitly labelled proposal, not a claim of an existing app feature.
data=json.loads((PROJECT/'design/figma/DoAI-Figma/design.json').read_text(encoding='utf-8'))
base=(screens/'planner.svg').read_text(encoding='utf-8')
start=base.find('<g data-name="Row / Жобаға назар бөлу"')
# Build a clean search supplement with the original visual source as backdrop.
from xml.etree import ElementTree as ET
ns={'s':'http://www.w3.org/2000/svg'}
tree=ET.fromstring(base)
main=tree.find('s:g',ns)
for node in list(main):
    name=node.attrib.get('data-name','')
    if name.startswith(('Row /','Badge /')) or name in ['Сейсенбі, 27 қазан','Button / Жаңа іс']:
        main.remove(node)
for node in main.findall('s:text',ns):
    if node.attrib.get('data-name')=='Бүгінгі ритм':
        for child in node: child.text='Істерді қарау және іздеу'
fragment='''<g xmlns="http://www.w3.org/2000/svg"><rect x="72" y="276" width="496" height="48" rx="14" fill="white"/><text x="90" y="306" font-family="Segoe UI" font-size="16" fill="#364255">Іздеу: дизайн</text><text x="72" y="352" font-family="Segoe UI" font-size="13" fill="#718096">Табылды: 2 іс · Күйі: барлығы</text><rect x="72" y="374" width="496" height="70" rx="16" fill="white"/><text x="90" y="402" font-family="Segoe UI" font-size="17" fill="#364255">Дизайнды қарау</text><text x="90" y="428" font-family="Segoe UI" font-size="13" fill="#718096">27.10.2026 · Қалыпты · Орындалуда</text><rect x="72" y="454" width="496" height="70" rx="16" fill="white"/><text x="90" y="482" font-family="Segoe UI" font-size="17" fill="#364255">Дизайнды бекіту</text><text x="90" y="508" font-family="Segoe UI" font-size="13" fill="#718096">28.10.2026 · Жоғары · Жаңа</text><text x="72" y="563" font-family="Segoe UI" font-size="13" fill="#718096">Жергілікті жобалық толықтыру</text></g>'''
main.append(ET.fromstring(fragment));main.attrib['transform']='translate(0 0) scale(1)'
render_svg(ET.tostring(tree,encoding='unicode'),'search-proposal')
(ASSETS/'search-proposal.svg').write_text(ET.tostring(tree,encoding='unicode'),encoding='utf-8')

doc=Document();sec=doc.sections[0]
sec.page_width=Inches(8.5);sec.page_height=Inches(11)
sec.top_margin=sec.bottom_margin=Inches(.75)
sec.left_margin=sec.right_margin=Inches(.8)
sec.header_distance=sec.footer_distance=Inches(.3)
sec.different_first_page_header_footer=True
for name in ['Normal','Title','Subtitle','Heading 1','Heading 2','Caption']:
    st=doc.styles[name];st.font.name='Times New Roman';st.font.size=Pt(14);st.font.color.rgb=RGBColor(0,0,0)
    st.element.rPr.rFonts.set(qn('w:eastAsia'),'Times New Roman')
    fmt=st.paragraph_format;fmt.line_spacing=1.5;fmt.space_after=Pt(4);fmt.space_before=Pt(0)
    fmt.widow_control=True
doc.styles['Normal'].paragraph_format.alignment=WD_ALIGN_PARAGRAPH.JUSTIFY
doc.styles['Normal'].paragraph_format.first_line_indent=Inches(.35)
for n in ['Title','Heading 1','Heading 2']:
    doc.styles[n].font.bold=True;doc.styles[n].paragraph_format.keep_with_next=True
    doc.styles[n].paragraph_format.first_line_indent=Inches(0)
    doc.styles[n].paragraph_format.space_after=Pt(10)

header=sec.header.paragraphs[0];header.text='Do AI жобасы   |   Практикалық жұмыс 6'
header.style=doc.styles['Normal'];header.paragraph_format.first_line_indent=Inches(0)
header.paragraph_format.line_spacing=1;header.paragraph_format.space_after=Pt(0)
for r in header.runs:r.font.size=Pt(10)
foot=sec.footer.paragraphs[0];foot.alignment=WD_ALIGN_PARAGRAPH.CENTER
field=OxmlElement('w:fldSimple');field.set(qn('w:instr'),'PAGE');foot._p.append(field)

def p(text='',bold=False,align=None):
    x=doc.add_paragraph();r=x.add_run(text);r.bold=bold
    if align is not None:x.alignment=align;x.paragraph_format.first_line_indent=Inches(0)
    return x
def h(text):return doc.add_paragraph(text,'Heading 1')
def sub(text):return doc.add_paragraph(text,'Heading 2')
def page(title):
    q=h(title);q.paragraph_format.page_break_before=True
def bullet(label,text):
    x=doc.add_paragraph();x.paragraph_format.first_line_indent=Inches(0)
    x.add_run(label+' ').bold=True;x.add_run(text);return x
def table(headers,rows,widths):
    t=doc.add_table(rows=1,cols=len(headers));t.alignment=WD_TABLE_ALIGNMENT.CENTER;t.autofit=False
    for col,w in zip(t.columns,widths):col.width=Inches(w)
    for i,v in enumerate(headers):t.rows[0].cells[i].text=v
    for row in rows:
        cells=t.add_row().cells
        for i,v in enumerate(row):cells[i].text=str(v)
    for ri,row in enumerate(t.rows):
        trpr=row._tr.get_or_add_trPr();cant=OxmlElement('w:cantSplit');trpr.append(cant)
        if ri==0:
            repeat=OxmlElement('w:tblHeader');trpr.append(repeat)
        for ci,cell in enumerate(row.cells):
            cell.width=Inches(widths[ci]);cell.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
            pr=cell._tc.get_or_add_tcPr();borders=OxmlElement('w:tcBorders')
            for edge in ['top','left','bottom','right']:
                item=OxmlElement('w:'+edge);item.set(qn('w:val'),'single');item.set(qn('w:sz'),'4');item.set(qn('w:color'),'D9D9D9');borders.append(item)
            pr.append(borders)
            marg=OxmlElement('w:tcMar')
            for edge,value in [('top','20'),('bottom','20'),('left','70'),('right','70')]:
                node=OxmlElement('w:'+edge);node.set(qn('w:w'),value);node.set(qn('w:type'),'dxa');marg.append(node)
            pr.append(marg)
            if ri==0:
                shade=OxmlElement('w:shd');shade.set(qn('w:fill'),'E8EBF0');pr.append(shade)
            for q in cell.paragraphs:
                q.paragraph_format.first_line_indent=Inches(0);q.paragraph_format.space_after=Pt(0)
                q.paragraph_format.line_spacing=1.5;q.alignment=WD_ALIGN_PARAGRAPH.LEFT
                for r in q.runs:r.font.name='Times New Roman';r.font.size=Pt(14);r.bold=(ri==0)
    return t
def figure(name,caption,width=4.65):
    q=doc.add_paragraph();q.alignment=WD_ALIGN_PARAGRAPH.CENTER;q.paragraph_format.first_line_indent=Inches(0)
    q.paragraph_format.line_spacing=1;q.paragraph_format.space_after=Pt(4);q.paragraph_format.keep_with_next=True
    q.add_run().add_picture(str(ASSETS/(name+'.png')),width=Inches(width))
    q=p(caption,align=WD_ALIGN_PARAGRAPH.CENTER);q.paragraph_format.space_after=Pt(8)

# 1 Title page
p('Оқу орны ____________________________________',align=WD_ALIGN_PARAGRAPH.CENTER)
p('Кафедра _____________________________________',align=WD_ALIGN_PARAGRAPH.CENTER)
for _ in range(3):p()
q=doc.add_paragraph('ПРАКТИКАЛЫҚ ЖҰМЫС 6','Title');q.alignment=WD_ALIGN_PARAGRAPH.CENTER
p('Do AI десктоптық AI көмекшісін\nFigma платформасында жобалау туралы есеп',True,WD_ALIGN_PARAGRAPH.CENTER)
p('Пәні  САиТПР',align=WD_ALIGN_PARAGRAPH.CENTER)
for _ in range(3):p()
p('Орындағандар  Қалдарбек Берік\n                         Қалмен Ермек',align=WD_ALIGN_PARAGRAPH.RIGHT)
p('Тобы  __________________________',align=WD_ALIGN_PARAGRAPH.RIGHT)
p('Тексерген  ______________________',align=WD_ALIGN_PARAGRAPH.RIGHT)
for _ in range(3):p()
p('2026 жыл',align=WD_ALIGN_PARAGRAPH.CENTER)

# 2
page('1 Жоба тақырыбы мен мақсаты')
p('Do AI — Windows жүйесіне арналған қалқымалы жасанды интеллект көмекшісі. Бұл есепте оның мақсаты, негізгі функциялары, терезелер құрылымы, деректер моделі және Figma макеттері сипатталады. Жоба Python және PySide6 арқылы іске асыруға бағытталған. Негізгі нәтиже — өңделетін дизайн, пайдаланушы сценарийлері және әзірлеудің техникалық жоспары.')
sub('Жобаның мақсаты')
p('Пайдаланушыға күнделікті тапсырмаларын ұйымдастыруға, сұрақтарға жауап алуға және экрандағы ақпаратты түсінуге көмектесетін ықшам интерфейс әзірлеу. Көмекші ноутбук камерасының астындағы шағын капсула түрінде орналасып, қажет кезде толық панельге ашылады.')
sub('Өзектілігі мен қолданылу саласы')
p('Студенттер мен компьютерде жұмыс істейтін пайдаланушылар жоспар, жазба, чат және еске салуды әртүрлі терезелерден іздеуге уақыт жұмсайды. Do AI осы әрекеттерді бір интерфейсте біріктіреді. Жергілікті модельдерді қолдану API төлемінсіз жұмыс істеуге мүмкіндік береді; жауап жылдамдығы компьютердің ресурстарына байланысты.')
sub('Мақсатты пайдаланушылар')
p('Негізгі аудитория — студенттер, жобамен жұмыс істейтін адамдар және Windows пайдаланушылары. Интерфейс қазақ, орыс және ағылшын тілдерін қолдауға бейімделген. Негізгі визуалдық бағыт — ашық сұр түс, жұмсақ көлеңке, дөңгелек бұрыштар және жымиған кейіпкер.')
p('Есептегі негізгі Figma жобасында 44 экран және 223 өту байланысы бар. Тапсырма бойынша қажетті қосу, қарау, іздеу және өңдеу әрекеттері жеке сипатталған. Іздеу панелі қосымша жобалық ұсыныс ретінде белгіленді.')

# 3
page('2 Функционалдық мүмкіндіктер')
p('Жоба төмендегі функцияларды қамтиды. Деректермен жұмыс істеудің негізгі нысаны — жоспардағы тапсырма.')
functions=[
('1 Тапсырма қосу','Атауын, мерзімін, басымдығын және басқа өрістерін енгізіп, жаңа жазба сақтау.'),
('2 Деректерді қарау','Жоспар, жеке жад, еске салу және чат тарихын тізім түрінде көрсету.'),
('3 Деректерді іздеу','Тапсырмаларды атауы бойынша іздеу және күйі бойынша сүзу. Атаумен іздеу панелі — жоспарланған толықтыру.'),
('4 Жазбаны өңдеу','Таңдалған тапсырманың атауын, уақытын, ұзақтығын және күйін өзгерту.'),
('5 Жазбаны жою','Нақты жазбаны таңдап, пайдаланушы растағаннан кейін жою.'),
('6 AI чат','Мәтіндік сұрақты қабылдап, модель жауабын чат панелінде көрсету.'),
('7 Дауыспен енгізу','Микрофоннан айтылған сұрауды мәтінге айналдырып, жіберер алдында тексерту.'),
('8 Экранды талдау','Расталған түсірілімге қатысты сұрақты vision моделіне беру.'),
('9 Жеке жад','Пайдаланушы маңызды деп белгілеген ақпаратты жергілікті сақтау.'),
('10 Еске салу','Белгіленген уақытта қолданба жұмыс істеп тұрса, хабарлама көрсету.'),
('11 Баптаулар','Тілді, көріністі, AI моделін және дауыстық жауапты таңдау.'),
('12 Қауіпсіз басқару','Файл және компьютер әрекеттерін жеке растау, нәтижесін журналға тіркеу.')]
for a,b in functions:bullet(a,b)

# 4 Navigation diagram generated below
page('3 Құрылым және навигация')
p('Бастапқы элемент — камера астындағы капсула. Оны басқанда чат немесе мәзір ашылады. Негізгі бөлімдер бірдей стильдегі панельдерде көрсетіледі; жабу батырмасы пайдаланушыны ықшам күйге қайтарады.')
from PIL import Image,ImageDraw,ImageFont
im=Image.new('RGB',(1400,650),'white');draw=ImageDraw.Draw(im)
ff=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',27)
fb=ImageFont.truetype('C:/Windows/Fonts/segoeuib.ttf',29)
def box(x,y,w,hh,text):
    draw.rounded_rectangle((x,y,x+w,y+hh),radius=22,fill='#E8EBF0',outline='#98A5B5',width=2)
    bb=draw.multiline_textbbox((0,0),text,font=fb,align='center');tw=bb[2]-bb[0];th=bb[3]-bb[1]
    draw.multiline_text((x+(w-tw)/2,y+(hh-th)/2-5),text,font=fb,fill='#364255',align='center')
box(510,20,380,80,'Камера капсуласы');box(510,145,380,80,'Негізгі мәзір')
draw.line((700,100,700,145),fill='#718096',width=4)
items=[(20,'Чат пен\nдауыс'),(370,'Экранды\nталдау'),(720,'Жоспар\nмен жад'),(1070,'Баптаулар')]
draw.line((175,270,1225,270),fill='#718096',width=4);draw.line((700,225,700,270),fill='#718096',width=4)
for x,label in items:draw.line((x+155,270,x+155,315),fill='#718096',width=4);box(x,315,310,110,label)
box(600,495,550,105,'Қосу  Қарау  Іздеу\nӨңдеу  Жою');draw.line((875,425,875,495),fill='#718096',width=4)
draw.text((20,535),'Жабу немесе Esc → капсула',font=ff,fill='#364255')
im.save(ASSETS/'navigation.png')
q=doc.add_paragraph();q.alignment=WD_ALIGN_PARAGRAPH.CENTER;q.paragraph_format.first_line_indent=Inches(0);q.paragraph_format.keep_with_next=True
q.add_run().add_picture(str(ASSETS/'navigation.png'),width=Inches(6.8))
p('1 сурет  Do AI бөлімдері арасындағы навигация',align=WD_ALIGN_PARAGRAPH.CENTER)
bullet('Чат пен дауыс','Сұрауды енгізу, жауапты қарау, дауыстық мәтінді растау және жауапты тыңдау.')
bullet('Экранды талдау','Рұқсат беру → түсірілімді тексеру → сұрақ енгізу → талдау нәтижесін қарау.')
bullet('Жоспар мен жад','Жоспар, жад, еске салу және тарих қойындылары арқылы ауысу.')
bullet('Баптаулар','Жергілікті AI, көрініс, тіл, дауыс және рұқсаттарды басқару.')

# 5 data model and 10 examples
page('4 Деректер құрылымы және мысалдар')
p('Тапсырма жазбасының бес негізгі өрісі төменде берілген. Қосымша өрістер: сипаттама, ұзақтық, санат және құрылу уақыты. Python нұсқасында деректер SQLite базасында сақталады.')
table(['Өріс','Түрі','Мазмұны'],[
('id','TEXT','Бірегей идентификатор'),('title','TEXT','Тапсырманың атауы'),('deadline','TEXT','Мерзім немесе бос мән'),('priority','TEXT','low, normal немесе high'),('status','TEXT','todo, doing немесе done')],[1.2,1.0,4.5])
p('Төменде 2026 жылға арналған 10 оқу мысалы келтірілген. Қысқа нөмірлер базадағы UUID мәндерінің орнына көрсетілді.')
table(['ID','Атауы','Мерзім','Басымдық','Күйі'],[
('01','Жобаны таңдау','27.10','Қалыпты','Дайын'),('02','Талапты оқу','27.10','Жоғары','Дайын'),('03','Макет сызу','27.10','Жоғары','Жұмыста'),('04','Дизайнды қарау','27.10','Қалыпты','Жұмыста'),('05','Дизайнды бекіту','28.10','Жоғары','Жаңа'),('06','Дерек енгізу','28.10','Қалыпты','Жаңа'),('07','Дауысты тексеру','28.10','Қалыпты','Жаңа'),('08','Экранды талдау','29.10','Жоғары','Жаңа'),('09','Есепті жазу','29.10','Жоғары','Жаңа'),('10','Жобаны тапсыру','30.10','Жоғары','Жаңа')],[.45,2.2,.95,1.55,1.1])
p('Күй сәйкестігі: Жаңа — todo; Жұмыста — doing; Дайын — done. Бос атауы бар тапсырма сақталмайды.')

# 6
page('5 Негізгі терезе макеті')
figure('chat','2 сурет  Figma жобасындағы чат және камера капсуласы')
p('Негізгі терезеде пайдаланушы сұрағы, AI жауабы және жаңа хабарлама енгізу өрісі орналасқан. Жоғарғы капсула көмекшіні жылдам ашуға арналған. Микрофон белгішесі дауыстық енгізуді бастайды, дыбыс белгішесі жауапты оқуға мүмкіндік береді.')
p('«Жоспарға сақтау» батырмасы тапсырма жасау сценарийіне өткізеді. Жабу батырмасы панельді ықшамдайды. Жауап мәтіні жеке өңделетін Figma қабаты ретінде жасалған. Суреттегі жоспар — интерфейсті көрсетуге арналған мысал.')

# 7
page('6 Деректерді қосу терезесі')
figure('task-add','3 сурет  Қосу формасының жергілікті жобалық көрсетілімі')
p('Пайдаланушы «Жаңа іс» батырмасын басып, атауды, мерзімді, ұзақтықты, басымдықты және санатты енгізеді. Жаңа тапсырманың бастапқы күйі — «Жаңа». «Сақтау» деректерді тексеріп, жазбаны базаға қосады; «Бас тарту» жоспарға қайтарады.')
p('Python логикасында create_task функциясы қолданылады. Атау міндетті; ұзақтық теріс сан болмауы тиіс. Бұл сурет Figma өңдеу формасының SVG негізінде қосу сценарийіне бейімделді. Ол жеке Figma экранының скриншоты ретінде ұсынылмайды.')

# 8
page('7 Деректерді қарау және іздеу')
figure('search-proposal','4 сурет  Іздеу панелінің қосымша жобалық макеті')
p('Жоспар тапсырмаларды тізіммен көрсетеді. Іздеу өрісіне «дизайн» енгізілгенде атауында осы сөз кездесетін жазбалар ғана шығуы ұсынылады. Күй сүзгісі барлық, жаңа, орындалып жатқан немесе аяқталған тапсырмаларды таңдауға мүмкіндік береді.')
p('Қазіргі деректер қабатында list_tasks функциясы күй бойынша сүзуді қолдайды. Атау бойынша іздеу өрісі осы есеп үшін жобаланды және негізгі Figma файлына әлі қосылған жоқ. Келесі кезеңде search_tasks функциясын қосып, нәтижені енгізілген мәтін өзгерген сайын жаңарту жоспарланған.')

# 9
page('8 Деректерді өңдеу терезесі')
figure('task-edit','5 сурет  Figma өңдеу макетінің SVG негізіндегі көрсетілімі')
p('Тапсырманы таңдағанда формада бұрынғы мәндер көрсетіледі. Пайдаланушы тек қажетті өрістерді өзгертеді. «Сақтау» батырмасы update_task функциясын шақырып, өзгерістерді сол идентификатордағы жазбаға қолданады.')
p('Мерзім немесе күй өзгерсе, тапсырмаға байланысты еске салу қайта есептеледі. «Жою» батырмасы бірден өшірмей, растау терезесіне өткізеді. Растау қабылданса, delete_task функциясы жазба мен оған қатысты еске салуды жояды.')

# 10
page('9 Экранды талдау терезесі')
figure('vision','6 сурет  Figma жобасындағы түсірілімді тексеру панелі')
p('Қосымша терезе ретінде экранды талдау сценарийі таңдалды. Алдымен пайдаланушы түсірілімге рұқсат береді. Одан кейін суретті қарап, сұрағын жазады. «Талдау» батырмасы суретті жергілікті Qwen3.5 2B моделіне береді; «Бас тарту» талдауды тоқтатады.')
p('Сурет автоматты түрде түсірілмейді. Суреттегі терезе — жеке деректері жоқ демонстрациялық мысал. Талдау кезінде күту күйі, соңында нәтиже панелі көрсетіледі. Модель қолжетімсіз болса, қате хабарламасы мен қайта әрекет ету батырмасы ұсынылады.')

# 11
page('10 Элементтер логикасы және сценарийлер')
table(['Элемент','Әрекет','Python логикасы'],[
('Сақтау','Жазбаны қосу не өзгерту','create_task немесе update_task'),('Тізім','Жоспарды жаңарту','list_tasks'),('Жою','Растаудан кейін өшіру','delete_task'),('Іздеу өрісі','Атауы бойынша сүзу','search_tasks ұсынылады')],[1.3,2.6,2.85])
sub('Пайдаланушы әрекеттерінің реті')
bullet('1 Жаңа тапсырма','Капсуланы ашу → «Жоспар» → «Жаңа іс» → өрістерді толтыру → «Сақтау» → тізімде жаңа жазбаны көру.')
bullet('2 Іздеу','«Жоспар» → іздеу өрісіне сөз енгізу → күйді таңдау → сәйкес жазбаны ашу. Бұл — келесі итерацияға арналған сценарий.')
bullet('3 Өңдеу','Тізімнен тапсырманы таңдау → уақытын немесе басымдығын өзгерту → «Сақтау» → жаңартылған мәнді тексеру.')
bullet('4 Жою','Тапсырманы ашу → «Жою» → растау терезесінде келісу → жазбаның тізімнен алынғанын тексеру.')
bullet('5 Экранды талдау','Мәзір → «Экранды талдау» → түсірілімге келісу → суретті тексеру → сұрақ жазу → «Талдау» → жауапты оқу.')
bullet('6 Дауыстық сұрау','Микрофонды басу → сұрақ айту → танылған мәтінді тексеру → «Жіберу» → жауапты алу.')

# 12
page('11 Іске асыру жоспары және нәтиже')
bullet('1 Талаптарды нақтылау','Функцияларды, міндетті өрістерді, рұқсаттарды және навигацияны бекіту. Тапсырмаларды іздеу талабын жеке қабылдау шарты ретінде белгілеу.')
bullet('2 Интерфейсті жинау','PySide6 арқылы капсула, панельдер және формалар жасау. QLineEdit, QComboBox, QDateTimeEdit және QPushButton элементтерін сигналдармен байланыстыру.')
bullet('3 Деректер қабатын қосу','SQLite кестелерін дайындап, қосу, қарау, өңдеу және жою әрекеттерін тексеру. Іздеу үшін атау мен күй сүзгісін бір сұрауда біріктіру.')
bullet('4 AI және дауыс','Ollama арқылы мәтін мен vision модельдерін қосу. Дауыстық тануды және жауапты оқуды интерфейстің негізгі ағынын бұғаттамай орындау.')
bullet('5 Рұқсат пен тексеру','Бос өріс, қате мерзім, модельдің өшуі, пайдаланушының бас тартуы және қайталанған батырма басу жағдайларын тексеру.')
bullet('6 Жинақтау','Windows іске қосылатын файлын дайындау. Макеттерді, есепті және жобаға қолжетімді сілтемені тапсыруға жинау.')
sub('Күтілетін нәтиже және қорытынды')
p('Do AI үшін бірізді интерфейс және техникалық жоспар дайындалды. Figma жобасы негізгі экрандар мен ауысуларды қамтиды. Көз жыпылықтау прототипі қосылған; ауыздың сөйлеу анимациясын аяқтау және іздеу макетін Figma-ға енгізу келесі итерацияда орындалады. Нақты іске асыруда деректердің сақталуы мен әр әрекеттің нәтижесі бөлек тексеріледі.')
p('Негізгі материалдар: «САиТПР 6 каз.docx» тапсырмасы; Do AI жобасының Python және PySide6 коды; Figma дизайн-жобасы.')
q=p('Figma жобасы  ');q.paragraph_format.first_line_indent=Inches(0)
link=OxmlElement('w:hyperlink');rid=doc.part.relate_to('https://www.figma.com/design/Zs7TYo2kwz6WHUtYUii31L', 'http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink',is_external=True);link.set(qn('r:id'),rid)
r=OxmlElement('w:r');rp=OxmlElement('w:rPr');fonts=OxmlElement('w:rFonts');fonts.set(qn('w:ascii'),'Times New Roman');fonts.set(qn('w:hAnsi'),'Times New Roman');rp.append(fonts);size=OxmlElement('w:sz');size.set(qn('w:val'),'28');rp.append(size);r.append(rp);t=OxmlElement('w:t');t.text='Do AI толық интерфейсін ашу';r.append(t);link.append(r);q._p.append(link)

doc.core_properties.title='Do AI жобасы бойынша практикалық жұмыс 6 есебі'
doc.core_properties.author='Қалдарбек Берік; Қалмен Ермек'
doc.core_properties.subject='Figma платформасында Python және PySide6 десктоптық қосымшасын жобалау'
out=ROOT/'DoAI_Практикалық_жұмыс_6_Есеп.docx'
# Word theme fonts can override explicit family names, especially in headings.
# Remove template title borders and force the required academic typeface.
for root in [doc._element, doc.styles._element]:
    for border in list(root.iter(qn('w:pBdr'))):
        border.getparent().remove(border)
    for fonts in root.iter(qn('w:rFonts')):
        for key in list(fonts.attrib):
            if key.endswith('Theme'): del fonts.attrib[key]
        for key in ['ascii','hAnsi','eastAsia','cs']:
            fonts.set(qn('w:'+key),'Times New Roman')
doc.save(out)
print(out)
print('Planned pages: 12; report figures: 6; sample task records: 10')
