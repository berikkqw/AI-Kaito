"""Build Do AI's editable Figma kit, SVG screens and offline prototype.

Run with the bundled Python runtime; Pillow is the only dependency.
The scene graph is shared by SVG, PNG and the native Figma importer.
"""
from pathlib import Path
import json, math, html, textwrap, zipfile
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'DoAI-Figma'
OUT.mkdir(exist_ok=True)
(OUT / 'screens').mkdir(exist_ok=True)
FONT = Path('C:/Windows/Fonts')
C = dict(bg='#F1F3F6', surface='#E8EBF0', card='#F9FAFC', white='#FFFFFF',
         ink='#364255', muted='#718096', faint='#D5DCE6', accent='#607A99',
         blue='#E2EAF4', green='#476F61', greenbg='#E5EEE8', red='#985E63',
         redbg='#F4E7E8', dark='#202A38')
PAGES = []
SCREENS = []
COMPONENTS = {}

def font(size, bold=False):
    return ImageFont.truetype(str(FONT / ('segoeuib.ttf' if bold else 'segoeui.ttf')), size)

def lines(value, width, size, bold=False):
    f = font(size, bold)
    out = []
    for paragraph in value.split('\n'):
        current = ''
        for word in paragraph.split(' '):
            candidate = (current + ' ' + word).strip()
            if current and f.getlength(candidate) > width - 4:
                out.append(current); current = word
            else:
                current = candidate
        out.append(current)
    return '\n'.join(out)

def group(name, x, y, w, h, children=None, **kw):
    return dict(type='frame', name=name, x=x, y=y, w=w, h=h, children=children or [], **kw)
def rect(x,y,w,h,fill='white',r=16,**kw):
    return dict(type='rect',name=kw.pop('name','Surface'),x=x,y=y,w=w,h=h,fill=C.get(fill,fill),r=r,**kw)
def ellipse(x,y,w,h,fill='ink',**kw):
    return dict(type='ellipse',name=kw.pop('name','Circle'),x=x,y=y,w=w,h=h,fill=C.get(fill,fill),**kw)
def txt(value,x,y,w=480,size=16,color='ink',bold=False,**kw):
    value=lines(value,w,size,bold)
    return dict(type='text',name=kw.pop('name',value.replace('\n',' ')[:55]),x=x,y=y,w=w,
                h=len(value.split('\n'))*round(size*1.45)+3,text=value,size=size,
                fill=C.get(color,color),bold=bold,**kw)
def path(d,x,y,w,h,fill=None,stroke='ink',sw=1.8,**kw):
    return dict(type='path',name=kw.pop('name','Vector'),x=x,y=y,w=w,h=h,d=d,
                fill=C.get(fill,fill) if fill else None,stroke=C.get(stroke,stroke) if stroke else None,sw=sw,**kw)

ICONS={
 'mic':'M9 5 C9 1 15 1 15 5 L15 12 C15 16 9 16 9 12 Z M5 11 C5 21 19 21 19 11 M12 20 L12 23 M8 23 L16 23',
 'plus':'M12 5 L12 19 M5 12 L19 12',
 'close':'M6 6 L18 18 M18 6 L6 18',
 'arrow':'M12 19 L12 5 M6 11 L12 5 L18 11',
 'back':'M15 5 L8 12 L15 19',
 'chevron':'M9 6 L15 12 L9 18',
 'screen':'M4 4 L20 4 L20 17 L4 17 Z M9 21 L15 21 M12 17 L12 21',
 'check':'M5 12 L10 17 L19 7',
 'chat':'M4 4 L20 4 L20 17 L10 17 L4 21 Z M8 9 L16 9 M8 13 L13 13',
 'calendar':'M4 6 L20 6 L20 21 L4 21 Z M8 3 L8 9 M16 3 L16 9 M4 11 L20 11',
 'memory':'M7 3 L17 3 L21 7 L21 17 L17 21 L7 21 L3 17 L3 7 Z M8 8 L16 8 L16 16 L8 16 Z',
 'bell':'M5 17 L7 14 L7 8 C7 1 17 1 17 8 L17 14 L19 17 Z M10 21 L14 21',
 'history':'M4 7 C10 -1 22 4 21 13 C20 23 6 25 3 15 M3 3 L3 8 L8 8 M12 7 L12 13 L16 15',
 'settings':'M12 3 L20 7 L20 17 L12 21 L4 17 L4 7 Z M12 8 C18 8 18 16 12 16 C6 16 6 8 12 8',
 'shield':'M12 2 L21 6 L20 15 L12 22 L4 15 L3 6 Z M8 12 L11 15 L16 9',
 'paperclip':'M8 15 L15 8 C19 4 23 8 19 12 L10 21 C5 26 -1 20 4 15 L15 4',
 'folder':'M3 6 L10 6 L12 9 L21 9 L21 20 L3 20 Z',
 'pause':'M8 5 L8 19 M16 5 L16 19',
 'volume':'M4 9 L8 9 L14 4 L14 20 L8 15 L4 15 Z M18 7 C22 11 22 13 18 17',
 'moon':'M17 3 C8 4 8 16 20 15 C16 25 2 20 3 11 C3 7 7 3 11 3',
 'sun':'M12 7 C19 7 19 17 12 17 C5 17 5 7 12 7 M12 1 L12 4 M12 20 L12 23 M1 12 L4 12 M20 12 L23 12',
 'menu':'M5 6 L19 6 M5 12 L19 12 M5 18 L19 18',
 'trash':'M5 6 L19 6 M9 3 L15 3 M7 6 L8 21 L16 21 L17 6 M10 10 L10 17 M14 10 L14 17',
 'edit':'M4 16 L15 5 L20 10 L9 21 L3 22 Z M13 7 L18 12',
 'download':'M12 3 L12 16 M7 11 L12 16 L17 11 M4 18 L4 22 L20 22 L20 18',
}
def icon(kind,x,y,size=22,color='ink'):
    return path(ICONS[kind],x,y,size,size,stroke=color,name='Icon / '+kind)

def avatar(state='idle',size=40):
    # All expressions share layer names for Smart Animate matching.
    ch=[ellipse(0,0,64,64,'white',shadow=True,name='Face'),
        ellipse(8,5,48,35,'card',name='Highlight')]
    if state=='listening':
        ch += [ellipse(19,22,5,8,'ink',name='Eye / left'),ellipse(40,22,5,8,'ink',name='Eye / right')]
    elif state=='blink':
        ch += [path('M0 0 L7 0',18,27,7,2,name='Eye / left'),path('M0 0 L7 0',39,27,7,2,name='Eye / right')]
    else:
        ch += [ellipse(19,24,5,5,'ink',name='Eye / left'),ellipse(40,24,5,5,'ink',name='Eye / right')]
    mouth = 'M17 37 Q32 57 48 36 Q33 42 17 37 Z'
    if state=='thinking': mouth='M21 40 Q32 35 44 40 L44 43 Q32 39 21 43 Z'
    if state=='speaking': mouth='M19 35 Q32 33 46 35 Q47 55 32 55 Q18 55 19 35 Z'
    if state=='listening': mouth='M23 38 Q32 45 41 38 L41 42 Q32 49 23 42 Z'
    ch += [path(mouth,0,0,64,64,fill='ink',stroke=None,name='Mouth')]
    if state=='speaking': ch += [ellipse(26,47,15,5,'#D5A6A7',name='Tongue')]
    return dict(type='instance',name='Avatar / '+state,ref='avatar-'+state,x=0,y=0,w=size,h=size)

for st in ['idle','blink','listening','thinking','speaking']:
    # Recreate raw children once; avatar() references these reusable components.
    face=[ellipse(0,0,64,64,'white',shadow=True,name='Face'),ellipse(8,5,48,35,'card',name='Highlight')]
    if st=='blink':
        face += [path('M18 27 L25 27 M39 27 L46 27',0,0,64,64,name='Eyes')]
    else:
        face += [ellipse(19,22 if st=='listening' else 24,5,8 if st=='listening' else 5,'ink',name='Eye / left'),ellipse(40,22 if st=='listening' else 24,5,8 if st=='listening' else 5,'ink',name='Eye / right')]
    mouths=dict(idle='M17 37 Q32 57 48 36 Q33 42 17 37 Z',blink='M17 37 Q32 57 48 36 Q33 42 17 37 Z',thinking='M21 40 Q32 35 44 40 L44 43 Q32 39 21 43 Z',listening='M23 38 Q32 45 41 38 L41 42 Q32 49 23 42 Z',speaking='M19 35 Q32 33 46 35 Q47 55 32 55 Q18 55 19 35 Z')
    face.append(path(mouths[st],0,0,64,64,fill='ink',stroke=None,name='Mouth'))
    if st=='speaking': face.append(ellipse(26,47,15,5,'#D5A6A7',name='Tongue'))
    COMPONENTS['avatar-'+st]=group('Avatar / '+st,0,0,64,64,face,component=True)

def av(st,x,y,size=40):
    n=avatar(st,size); n.update(x=x,y=y); return n

def button(label,x,y,w=150,primary=True,target=None,kind=None):
    children=[rect(0,0,w,44,'ink' if primary else 'white',14),
              txt(label,14 if not kind else 40,10,w-28 if not kind else w-48,15,'white' if primary else 'ink',True)]
    if kind: children.append(icon(kind,13,12,20,'white' if primary else 'ink'))
    return group('Button / '+label,x,y,w,44,children,target=target,button=True)

def chip(label,x,y,w=110,color='green'):
    return group('Badge / '+label,x,y,w,26,[rect(0,0,w,26,'greenbg' if color=='green' else 'blue',13),txt(label,10,4,w-16,12,color,True)])

def field(label,value,y,w=496,x=72,multi=False):
    return [txt(label,x,y,w,12,'muted',True),rect(x,y+24,w,78 if multi else 46,'white',12),txt(value,x+14,y+36,w-28,15)]

def toggle(label,y,on=True,detail=None):
    ch=[txt(label,72,y,390,15),rect(518,y+2,46,26,'accent' if on else 'faint',13),ellipse(541 if on else 522,y+6,18,18,'white')]
    if detail: ch.append(txt(detail,72,y+25,410,12,'muted'))
    return ch

def row(title,detail,y,kind='chat',target=None,badge=None):
    children=[rect(0,0,496,68,'white',16),rect(12,14,40,40,'bg',12),icon(kind,21,23,22),txt(title,66,12,370,16,bold=True),txt(detail,66,38,370,12,'muted'),icon('chevron',463,24,18,'muted')]
    if badge: children.append(chip(badge,350,21,90))
    return group('Row / '+title,72,y,496,68,children,target=target)

def pill(state='idle',x=194,y=34,target='menu',label=None):
    mini=state=='peek'; w=84 if mini else 252; h=36 if mini else 48
    child=[rect(0,0,w,h,'surface',h/2,shadow=True,stroke='white',name='Pill surface'),av(state if state in ['thinking','speaking','listening'] else 'idle',6,4 if mini else 8,28 if mini else 32)]
    if mini:
        child.append(rect(47,16,20,3,'muted',1.5))
    else:
        child.append(txt(label or {'idle':'Сұрағыңыз бар ма?','typing':'Бүгінгі жоспарым…','thinking':'Ойланып жатырмын','speaking':'Жауап беріп жатырмын','listening':'Тыңдап тұрмын'}.get(state,'Сұрағыңыз бар ма?'),50,14,160,12,'muted'))
        child.append(group('Voice button',213,8,32,32,[icon('paperclip' if state=='typing' else 'mic',5,5,22,'muted')],target='voice-listen'))
    return group('Camera pill / '+state,x,y,w,h,child,target=target)

def screen(key,title,kicker='DO AI',desc='',category='Main',panel=True):
    ch=[ellipse(317,9,6,6,'ink',name='Laptop camera')]
    ch.append(pill(target='menu'))
    if panel:
        ch += [rect(44,112,552,480,'surface',30,shadow=True,stroke='white',name='Panel'),
               txt(kicker,72,136,450,10,'muted',True),txt(title,72,157,445,25,bold=True),
               group('Close panel',546,138,26,26,[icon('close',3,3,20,'muted')],target='dock-idle')]
        if desc: ch.append(txt(desc,72,197,490,13,'muted'))
    f=group(title,0,0,640,640,ch,fill=C['bg'],id=key,category=category)
    SCREENS.append(f); return ch

# Camera dock: true-sized pill, explanation below it.
for key,st,title,desc,target in [
 ('dock-hidden','hidden','Жақын жерде. Көзге түспейді.','Капсуланы жоғары сүйреңіз. Ол ноутбук камерасының астына жасырылады.','dock-peek'),
 ('dock-peek','peek','Бір қозғалыс жеткілікті.','Курсорды камераның астына апарыңыз. Шағын капсула көрінеді.','dock-idle'),
 ('dock-idle','idle','Көмекші әрқашан қасыңызда.','Сұрау жазыңыз, дауыспен айтыңыз немесе мәзірді ашыңыз.','chat-empty'),
 ('dock-typing','typing','Ойыңызды бірден жазыңыз.','Enter — жіберу. Esc — жабу. Тіркеме қосуға болады.','chat-reply'),
 ('dock-thinking','thinking','Ойланып жатырмын…','Жеңіл пульсация мен тыныш қозғалыс. Сұрауды кез келген сәтте тоқтатыңыз.','chat-reply'),
 ('dock-speaking','speaking','Жауаптың өз мінезі бар.','Сөйлегенде аузы қозғалады, көзқарасы өзгеріп, кейіпкер жанданады.','voice-speaking')]:
    c=screen(key,title,category='01 · Camera dock',panel=False); c.pop()
    if st=='hidden': c.append(group('Camera hover area',278,24,84,36,[rect(31,3,22,3,'faint',2)],target=target,trigger='ON_HOVER'))
    else: c.append(pill(st,278 if st=='peek' else 194,28,target))
    c += [txt('CAMERA DOCK',72,260,496,11,'muted',True),txt(title,72,294,496,31,bold=True),txt(desc,72,388,470,17,'muted'),chip('84 × 36' if st=='peek' else '252 × 48',72,514,100,'accent')]
    if st=='idle': c.append(button('Мәзірді ашу',384,508,184,False,'menu','menu'))

c=screen('welcome','Сәлем, мен Do AI.','ҚОШ КЕЛДІҢІЗ',category='02 · Start')
c += [av('idle',276,222,88),txt('Күніңізді жеңілдететін\nкішкентай көмекші.',115,338,410,27,bold=True),txt('Сөйлесіңіз, жоспар құрыңыз, экранды түсініңіз.\nТегін жергілікті AI — API кілтінсіз.',115,423,410,15,'muted'),button('Танысайық',72,518,496,True,'personalize')]
c=screen('personalize','Өзіңізге ыңғайлаңыз','БАСТАУ · 1 МИНУТ',category='02 · Start')
c += field('Көмекшінің аты','Do AI',220)+field('Сөйлесу тілі','Қазақша',304)+field('Мінезі','Жылы, қысқа әрі түсінікті жауап бер.',388)
c += [chip('Тегін · жергілікті',72,480,150),button('Дайын, бастайық',326,518,242,True,'chat-empty')]

c=screen('menu','Бүгін немен көмектесейін?','DO AI · ЖЕРГІЛІКТІ',category='03 · Conversation')
for i,(a,b,k,t) in enumerate([('Сөйлесейік','Ойды талқылау және жауап алу','chat','chat-empty'),('Экранды талдау','Таңдалған түсірілімді түсіну','screen','vision-consent'),('Жоспар мен жад','Күнделікті істеріңіз бір жерде','calendar','planner'),('Баптаулар','Көмекшіні өзіңізге бейімдеу','settings','settings-general')]): c.append(row(a,b,224+i*78,k,t))
c += [txt('Ctrl + Alt + Space',72,554,250,12,'muted'),txt('Камераға қарай сүйреп жасырыңыз',302,554,266,12,'muted')]
c=screen('chat-empty','Ойыңызда не бар?','ЧАТ',category='03 · Conversation')
c += [av('idle',290,230,60),txt('Бірге ойланайық.',170,316,320,23,bold=True),txt('Сұрақ, идея немесе бүгінгі жоспар.',162,356,370,15,'muted')]
c += [button('Күнімді жоспарла',72,418,238,False,'chat-reply','calendar'),button('Экранды түсіндір',326,418,242,False,'vision-consent','screen'),rect(72,502,496,60,'white',18),txt('Do AI-дан сұраңыз…',90,520,350,15,'muted'),group('Send message',516,514,36,36,[rect(0,0,36,36,'ink',12),icon('arrow',7,7,22,'white')],target='chat-reply')]
c=screen('chat-reply','Бүгінгі жоспарыңыз','ЧАТ · QWEN LOCAL',category='03 · Conversation')
c += [rect(218,222,350,52,'blue',17),txt('Бүгінгі істерімді реттеп берші.',236,237,314,15),av('idle',72,298,32),txt('Алдымен ең маңыздысынан бастайық.',118,301,434,16,bold=True),txt('09:30   Жобаға 45 минут назар бөлу\n11:00   Дизайнды қарап, ойларды жазу\n15:00   Серуен және қысқа үзіліс',118,348,425,16),button('Жоспарға сақтау',118,450,207,False,'planner','plus'),group('Read aloud',518,451,44,44,[icon('volume',10,10,24)],target='voice-speaking'),rect(72,512,496,48,'white',16),txt('Тағы не істейміз?',90,526,370,14,'muted'),icon('mic',527,524,22)]
c=screen('chat-attachment','Тіркемені қосу','ЧАТ',category='03 · Conversation')
c += [row('Жоба туралы.txt','Мәтін · 18 КБ · жергілікті файл',224,'paperclip'),txt('Осы файлдан не білгіңіз келеді?',72,322,490,18,bold=True),rect(72,364,496,100,'white',18),txt('Негізгі ойларын қысқаша түсіндір.',90,384,460,16),txt('Мазмұнды оқуға рұқсат берілген соң талданады.',72,482,490,13,'muted'),button('Бас тарту',72,522,164,False,'chat-empty'),button('Оқуға рұқсат',326,522,242,True,'file-approval')]
c=screen('chat-error','Модельге қосыла алмадым','ҚОСЫЛЫМ',category='03 · Conversation')
c += [rect(72,230,496,112,'white',20),icon('memory',92,250,28),txt('Ollama қолжетімсіз',137,249,400,18,bold=True),txt('Қызмет іске қосылғанын және модель\nорнатылғанын тексеріңіз.',137,280,400,15,'muted'),txt('Сұрауыңыз сақталды. Байланыс қалпына\nкелгенде қайта жіберуге болады.',72,382,496,17),button('Баптаулар',72,518,210,False,'settings-ai'),button('Қайталау',358,518,210,True,'chat-reply')]

c=screen('voice-listen','Тыңдап тұрмын','ДАУЫС',category='04 · Voice')
c += [ellipse(258,230,124,124,'blue'),av('listening',282,254,76),txt('«Бүгінгі жоспарымды көрсетші…»',119,391,440,19,bold=True)]
for i in range(25):
    hh=10+int((1+math.sin(i*1.7))*15); c.append(rect(174+i*12,366-hh/2,4,hh,'accent',2))
c += [txt('Микрофон тек осы сессияда белсенді.',141,438,430,13,'muted'),button('Бас тарту',72,518,210,False,'chat-empty'),button('Аяқтау',358,518,210,True,'voice-review')]
c=screen('voice-review','Дұрыс түсіндім бе?','ДАУЫС · ТЕКСЕРУ',category='04 · Voice')
c += [av('idle',294,231,52),rect(72,318,496,126,'white',20),txt('Бүгінгі жоспарымды көрсетші.',92,340,456,21),txt('Жібермес бұрын мәтінді түзетуге болады.',72,470,490,13,'muted'),button('Қайта айту',72,518,210,False,'voice-listen'),button('Жіберу',358,518,210,True,'chat-reply')]
c=screen('voice-speaking','Жауап беріп жатырмын','ДАУЫС',category='04 · Voice')
c += [ellipse(250,221,140,140,'blue'),av('speaking',280,250,80),txt('Бүгін үш маңызды ісіңіз бар.',110,394,450,23,bold=True),txt('Алдымен жобаға уақыт бөлейік.',143,438,420,16,'muted'),button('Тоқтату',212,516,216,True,'chat-reply','pause')]

c=screen('vision-consent','Экранды бірге қарайық','ЭКРАНДЫ ТАЛДАУ',category='05 · Vision')
c += [rect(72,228,496,148,'white',22),icon('screen',94,254,34),txt('Бір түсірілім. Сіздің бақылауыңызда.',146,251,394,18,bold=True),txt('Қазір экран суреті түсіріледі.\nОны көріп, талдауды өзіңіз бастайсыз.\nМодель ноутбукта жұмыс істейді.',146,289,394,15,'muted'),chip('Жергілікті vision',72,406,156),txt('Автоматты түсірілім болмайды.',72,452,490,15),button('Бас тарту',72,518,210,False,'menu'),button('Түсірілім жасау',326,518,242,True,'vision-preview','screen')]
c=screen('vision-preview','Суретті тексеріңіз','ЭКРАН · АЛДЫН АЛА ҚАРАУ',category='05 · Vision')
c += [rect(72,218,496,204,'white',18),rect(86,232,468,26,'bg',6),ellipse(96,241,7,7,'faint'),ellipse(109,241,7,7,'faint'),txt('Жоба жоспары — мысал экран',126,236,380,11,'muted'),txt('Апталық жоспар',108,278,360,21,bold=True),rect(108,319,180,70,'blue',10),txt('Дизайн\nБүгін · 11:00',123,331,150,14),rect(302,319,222,70,'bg',10),txt('Прототип\nЕртең · 09:30',318,331,180,14),txt('Түсірілім үлгісі · жеке деректер жоқ',90,428,450,11,'muted')]
c += field('Осы сурет туралы сұрағыңыз','Экранда қандай міндеттер бар?',453)
c += [button('Бас тарту',72,534,180,False,'menu'),button('Талдау',358,534,210,True,'vision-loading')]
c=screen('vision-loading','Экранды түсініп жатырмын','ЭКРАН · QWEN3.5 2B',category='05 · Vision')
c += [av('thinking',280,253,80),txt('Бір сәт күтіңіз…',190,374,330,24,bold=True),txt('Алғашқы жауап сәл ұзақ болуы мүмкін.\nТалдау осы ноутбукта орындалады.',121,424,420,16,'muted'),button('Тоқтату',214,518,212,False,'menu')]
SCREENS[-1]['target']='vision-result'; SCREENS[-1]['trigger']='AFTER_TIMEOUT'; SCREENS[-1]['timeout']=1.6
c=screen('vision-result','Экрандағы негізгі ой','ЭКРАН · ТАЛДАУ ДАЙЫН',category='05 · Vision')
c += [chip('Талдау аяқталды',72,222,158),txt('Бұл — апталық жоба жоспары.',72,275,490,22,bold=True),txt('• Дизайнды қарау — бүгін, 11:00\n• Прототип дайындау — ертең, 09:30\n\nБүгінгі дизайн жұмысын бірінші орынға\nқойған ыңғайлы.',72,328,486,17),button('Жаңа түсірілім',72,518,220,False,'vision-consent','screen'),button('Чатта жалғастыру',310,518,258,True,'chat-reply')]

def tabs(active,y=214):
    out=[rect(72,y,496,42,'bg',13)]
    for i,(lab,key) in enumerate([('Жоспар','planner'),('Жад','memory'),('Еске салу','reminders'),('Тарих','history')]):
        ch=[]
        if key==active: ch.append(rect(0,0,120,34,'white',10,shadow=False))
        ch.append(txt(lab,12,7,100,13,'ink' if key==active else 'muted',key==active))
        out.append(group('Tab / '+lab,76+122*i,y+4,120,34,ch,target=key))
    return out

c=screen('planner','Бүгінгі ритм','ЖОСПАР МЕН ЖАД',category='06 · Organizer'); c+=tabs('planner')
c += [txt('Сейсенбі, 27 қазан',72,278,350,15,'muted'),chip('1 / 3 дайын',451,273,117)]
for i,(a,b,k) in enumerate([('Жобаға назар бөлу','09:30 · 45 минут · Маңызды','calendar'),('Дизайнды қарап шығу','11:00 · 30 минут · Қалыпты','edit'),('Серуенге шығу','15:00 · 20 минут · Аяқталды','check')]): c.append(row(a,b,314+i*70,k,'task-edit'))
c += [button('Жаңа іс',366,536,202,True,'task-edit','plus')]
c=screen('task-edit','Істің егжей-тегжейі','ЖОСПАР · ӨҢДЕУ',category='06 · Organizer')
c += field('Іс атауы','Дизайнды қарап шығу',216)+field('Уақыты','27 қазан 2026, 11:00',298,w=238)+field('Ұзақтығы','30 минут',298,w=242,x=326)+field('Маңыздылығы','Қалыпты',382,w=238)+field('Күйі','Орындалуда',382,w=242,x=326)
c += [chip('Санат: Жоба',72,477,140),button('Жою',72,532,135,False,'delete-confirm','trash'),button('Сақтау',358,532,210,True,'planner')]
c=screen('organizer-empty','Бос орын — жаңа мүмкіндік','ЖОСПАР МЕН ЖАД',category='06 · Organizer'); c+=tabs('planner')
c += [icon('calendar',291,301,58,'muted'),txt('Алғашқы ісіңізді қосыңыз.',138,399,410,22,bold=True),txt('Кішкентай қадамнан бастаңыз.',172,443,360,15,'muted'),button('Іс қосу',214,518,212,True,'task-edit','plus')]
c=screen('memory','Маңыздысын есте сақтаймын','ЖЕКЕ ЖАД',category='06 · Organizer'); c+=tabs('memory')
c += [row('Жұмыс стилім','Қысқа жауап пен нақты қадамдарды ұнатамын.',280,'memory','memory-edit'),row('Қазіргі жоба','Do AI — Windows үшін шағын көмекші.',358,'folder','memory-edit'),txt('Жазбалар компьютеріңізде сақталады.',72,461,496,14,'muted'),button('Жад қосу',358,518,210,True,'memory-edit','plus')]
c=screen('memory-edit','Есте сақтайтын нәрсе','ЖАД · ЖАЗБА',category='06 · Organizer')
c += field('Тақырып','Жұмыс стилім',218)+field('Мәтін','Қысқа, нақты жауаптар ұнайды.\nМаған қазақша жауап бер.',306,multi=True)
c += [txt('Бұл жазбаны кейін өзгертуге немесе\nтолық жоюға болады.',72,452,490,15,'muted'),button('Бас тарту',72,518,210,False,'memory'),button('Сақтау',358,518,210,True,'memory')]
c=screen('reminders','Дер кезінде еске саламын','ЕСКЕ САЛУ',category='06 · Organizer'); c+=tabs('reminders')
c += [row('Қысқа үзіліс','Бүгін · 14:30 · Күтілуде',280,'bell','reminder-edit'),row('Жобаны тексеру','Ертең · 09:30 · Күтілуде',358,'calendar','reminder-edit'),txt('Ескертулер қолданба жұмыс істегенде келеді.',72,461,496,14,'muted'),button('Еске салу қосу',326,518,242,True,'reminder-edit','plus')]
c=screen('reminder-edit','Қашан еске салайын?','ЕСКЕ САЛУ · ЖАҢА',category='06 · Organizer')
c += field('Не туралы?','Қысқа үзіліс жаса',220)+field('Күні','27 қазан 2026',308,w=238)+field('Уақыты','14:30',308,w=242,x=326)
c += [rect(72,420,496,64,'white',16),icon('bell',90,439,24),txt('Уақыты келгенде хабарлама көрсетіледі.',131,441,416,14),button('Бас тарту',72,518,210,False,'reminders'),button('Сақтау',358,518,210,True,'reminders')]
c=screen('reminder-toast','Үзіліс уақыты келді','ЕСКЕ САЛУ',category='06 · Organizer')
c += [av('idle',284,245,72),txt('Өзіңізге бес минут беріңіз.',105,371,460,25,bold=True),txt('Көзді демалдырып, аздап қозғалыңыз.',130,421,430,16,'muted'),button('Түсінікті',214,518,212,True,'dock-idle')]
c=screen('history','Алдыңғы әңгімелер','ЧАТ ТАРИХЫ',category='06 · Organizer'); c+=tabs('history')
c += [row('Бүгінгі жоспар','Бүгін · 09:14 · 4 хабарлама',280,'chat','chat-reply'),row('Экрандағы тапсырмалар','Кеше · 18:32 · 2 хабарлама',358,'screen','vision-result'),txt('Тарихты сақтау баптауларда басқарылады.',72,459,496,14,'muted'),button('Тарихты тазалау',72,518,234,False,'delete-confirm','trash')]

c=screen('settings-general','Өзіңізге ыңғайлы болсын','БАПТАУЛАР',category='07 · Settings')
for i,(a,b,k,t) in enumerate([('AI және модельдер','Тегін жергілікті режим · Ollama','memory','settings-ai'),('Көрініс пен кейіпкер','Ашық сұр · Жымию','sun','settings-appearance'),('Дауыс пен тіл','Қазақша · Дауыстық жауап','mic','settings-voice'),('Құпиялық және рұқсат','Деректер мен әрекеттер бақылауы','shield','permissions')]): c.append(row(a,b,219+i*74,k,t))
c += [button('Қосымша',72,527,190,False,'settings-extra'),button('Дайын',378,527,190,True,'menu')]
c=screen('settings-ai','Тегін AI, өз ноутбугыңызда','БАПТАУЛАР · AI',category='07 · Settings')
c += [chip('Ollama қосылған',72,219,162),button('Claude',420,212,148,False,'settings-claude')]
c += field('Мәтін моделі','qwen3:4b-local',274)+field('Экранды талдау моделі','qwen3.5:2b',357)
c += [txt('API кілті қажет емес. Жылдамдық\nноутбук қуатына байланысты.',72,448,490,14,'muted'),button('Байланысты тексеру',72,518,258,False,'model-ready'),button('Сақтау',358,518,210,True,'settings-general')]
c=screen('settings-claude','Claude арқылы сөйлесу','БАПТАУЛАР · AI',category='07 · Settings')
c += [chip('Ақылы API',72,219,118,'accent'),button('Тегін Ollama',380,212,188,False,'settings-ai')]
c += field('API кілті','Кілтті енгізіңіз',278)+field('Claude моделі','Қолжетімді модель идентификаторы',362)
c += [txt('Сұраулар Anthropic сервисіне жіберіледі.\nТөлем провайдердің тарифіне байланысты.',72,455,496,14,'muted'),button('Артқа',72,518,150,False,'settings-general'),button('Сақтау',358,518,210,True,'settings-general')]
c=screen('model-ready','Модельдер дайын','ҚОСЫЛЫМДЫ ТЕКСЕРУ',category='07 · Settings')
c += [row('Мәтін · qwen3:4b-local','Қосылым бар · жергілікті',232,'check'),row('Vision · qwen3.5:2b','Суретті талдау қолжетімді',310,'check'),txt('Сөйлесуге және экранды талдауға болады.',72,428,496,17),button('Түсінікті',358,518,210,True,'settings-ai')]
c=screen('settings-appearance','Жұмсақ. Тыныш. Өзіңіздікі.','БАПТАУЛАР · КӨРІНІС',category='07 · Settings')
for i,(lab,col,k) in enumerate([('Ашық','white','sun'),('Қараңғы','dark','moon'),('Жүйелік','blue','screen')]):
    x=72+i*169;c += [rect(x,222,158,100,col,18,stroke='accent' if i==0 else None),icon(k,x+64,239,28,'white' if i==1 else 'ink'),txt(lab,x+38,282,116,14,'white' if i==1 else 'ink',True)]
c += [txt('Кейіпкердің мінезі',72,348,400,14,'muted',True),av('idle',88,387,55),av('listening',185,387,55),av('speaking',282,387,55),txt('Жымию · ақшыл күміс',382,397,176,15)]
c += toggle('Қозғалысты азайту',468,False)+[button('Сақтау',358,530,210,True,'settings-general')]
c=screen('settings-voice','Дауысыңызға жақын','БАПТАУЛАР · ДАУЫС',category='07 · Settings')
c += field('Тіл','Қазақша',219)
c += toggle('Жауапты дауыстап оқу',315,True)+toggle('Ояту сөзін тыңдау',370,False,'Қосылғанда микрофон фондық режимде тыңдайды.')
c += [txt('Тану — жергілікті Whisper.\nДауыс — Windows жүйесіндегі қолжетімді дауыс.',72,454,496,14,'muted'),button('Дауысты тыңдау',72,518,242,False,'voice-speaking'),button('Сақтау',358,518,210,True,'settings-general')]
c=screen('settings-extra','Күнделікті ыңғайлылық','БАПТАУЛАР · ҚОСЫМША',category='07 · Settings')
c += field('Жылдам ашу','Ctrl + Alt + Space',219)
c += toggle('Windows-пен бірге іске қосу',313,True)+toggle('Басқа терезелердің үстінде тұру',361,True)+toggle('Хабарламаларды көрсету',409,True)
c += [button('Қолданба туралы',72,470,242,False,'about'),button('Қалпына келтіру',326,470,242,False,'reset'),button('Сақтау',358,530,210,True,'settings-general')]

c=screen('permissions','Бәрі сіздің бақылауыңызда','ҚҰПИЯЛЫҚ ЖӘНЕ РҰҚСАТ',category='08 · Trust')
c += toggle('Чат тарихын сақтау',224,True)+toggle('Жоспар мен жадты жауапта қолдану',276,True)
c += [row('Экран түсірілімі','Әр түсірілімді өзіңіз растайсыз',340,'screen','vision-consent'),row('Файл және компьютер әрекеттері','Нақты әрекетке әр жолы жеке рұқсат',416,'shield','file-approval'),button('Әрекеттер журналы',72,518,258,False,'audit'),button('Дайын',358,518,210,True,'settings-general')]
c=screen('file-approval','Осы әрекетке рұқсат па?','ӘРЕКЕТТІ РАСТАУ',category='08 · Trust')
c += [chip('Файлды оқу',72,219,130,'accent'),txt('Жоба туралы.txt файлын талдау',72,269,490,20,bold=True),rect(72,321,496,94,'white',16),txt('C:\\Users\\ASUS\\Documents\\Жоба туралы.txt',88,339,463,14),txt('Мазмұн жергілікті модельге беріледі.',88,379,463,13,'muted'),txt('Бұл рұқсат тек осы әрекет үшін жарамды.',72,455,490,15),button('Рұқсат бермеу',72,518,238,False,'action-denied'),button('Рұқсат беру',326,518,242,True,'chat-reply')]
c=screen('computer-approval','Мәтінді енгізуге рұқсат па?','КОМПЬЮТЕР ӘРЕКЕТІ',category='08 · Trust')
c += [chip('Мәтін теру',72,219,122,'accent'),txt('Терезе: Блокнот — Жоба',72,267,496,20,bold=True),rect(72,316,496,116,'white',16),txt('Енгізілетін мәтін',90,333,460,12,'muted',True),txt('Бүгін дизайнды аяқтап,\nпрототипті тексеру керек.',90,362,460,17),txt('Растамайынша ештеңе терілмейді.',72,460,490,15),button('Рұқсат бермеу',72,518,238,False,'action-denied'),button('Рұқсат беру',326,518,242,True,'audit')]
c=screen('action-denied','Әрекет тоқтатылды','РҰҚСАТ БЕРІЛМЕДІ',category='08 · Trust')
c += [icon('shield',286,255,68,'muted'),txt('Ешқандай өзгеріс жасалмады.',108,388,470,23,bold=True),txt('Чатты жалғастыра аласыз.',172,437,380,16,'muted'),button('Чатқа оралу',214,518,212,True,'chat-empty')]
c=screen('audit','Не орындалғанын қараңыз','ӘРЕКЕТТЕР ЖУРНАЛЫ',category='08 · Trust')
c += [row('Файлды оқу','10:42 · Расталды · Орындалды',223,'check'),row('Экранды талдау','10:38 · Расталды · Орындалды',299,'screen'),row('Мәтін енгізу','10:31 · Рұқсат берілмеді',375,'shield'),txt('Журнал компьютеріңізде сақталады.',72,477,496,14,'muted'),button('Артқа',358,518,210,True,'permissions')]
c=screen('delete-confirm','Жоюды растайсыз ба?','ДЕРЕКТЕРДІ ЖОЮ',category='08 · Trust')
c += [icon('trash',290,254,60,'red'),txt('Таңдалған дерек жойылады.',113,376,464,23,bold=True),txt('Бұл әрекетті кейін қайтару мүмкін емес.',112,425,466,16,'muted'),button('Бас тарту',72,518,238,False,'planner'),button('Иә, жою',326,518,242,True,'organizer-empty')]
c=screen('about','Кішкентай көмекші. Үлкен қолдау.','DO AI ТУРАЛЫ',category='09 · System')
c += [av('idle',284,237,72),txt('Do AI',255,341,180,32,bold=True),txt('Windows үшін жеке AI көмекші.\nЖергілікті мәтін, дауыс және vision.',137,405,420,17,'muted'),chip('Silver · UI concept',72,478,172,'accent'),button('Жабу',358,518,210,True,'settings-extra')]
c=screen('reset','Баптауларды қалпына келтіру','РАСТАУ',category='09 · System')
c += [txt('Жеке таңдаулар әдепкі мәндерге оралады.',72,252,490,23,bold=True),txt('Өзгеретін параметрлер:\n• тіл мен көмекші мінезі\n• көрініс пен дауыс таңдаулары\n• модель мен іске қосылу баптаулары',72,339,490,17),button('Бас тарту',72,518,238,False,'settings-extra'),button('Қалпына келтіру',326,518,242,True,'welcome')]

# Design system: reusable assets and explicit design/motion handoff.
foundation=group('Do AI / Silver / Design system',0,0,1440,1440,[rect(0,0,1440,1440,'bg',0),txt('DO AI / SILVER',72,64,1000,14,'muted',True),txt('A little presence.\nA clearer day.',72,112,900,66,bold=True),txt('Windows AI assistant · Қазақша · Design concept',76,315,1100,21,'muted'),av('idle',1160,134,144)])
fc=foundation['children']
fc += [txt('01 / Colour & material',72,410,800,24,bold=True)]
for i,key in enumerate(['bg','surface','white','ink','muted','accent','blue','green']):
    x=72+i*164;fc += [rect(x,463,148,92,key,18),txt(key.title(),x,572,148,15,bold=True),txt(C[key],x,599,148,13,'muted')]
fc += [txt('02 / Typography & spacing',72,674,900,24,bold=True),txt('Сәлем, мен Do AI.',72,729,650,38,bold=True),txt('Segoe UI · 32 / 25 / 18 / 16 / 13 / 11',72,792,750,18,'muted'),txt('Grid 8 px · Panel radius 30 · Button 14 · Input 12\nSurface #E8EBF0 · White edge · Slate shadow 12%',72,839,1000,18,'muted'),txt('03 / Reusable expressions',72,941,900,24,bold=True)]
for i,st in enumerate(['idle','blink','listening','thinking','speaking']): fc += [av(st,82+i*256,1010,80),txt(st.title(),78+i*256,1112,220,16,bold=True)]
fc += [button('Негізгі әрекет',72,1204,240),button('Екінші әрекет',334,1204,240,False),chip('Жергілікті',598,1213,130),txt('Focus 2 px · Hover 160 ms · Press 100 ms\nReduced motion: fade only, no idle loops.',72,1300,1200,17,'muted')]
motion=group('Motion / Interaction specification',0,0,1440,1200,[rect(0,0,1440,1200,'bg',0),txt('DO AI / MOTION',72,65,1100,14,'muted',True),txt('Тірі кейіпкер.\nТыныш қозғалыс.',72,116,1200,56,bold=True),txt('Микроанимациялар интерфейсті жеңіл сезіндіреді.',76,279,1100,22,'muted')])
mc=motion['children']
motion_items=[('01','Камераға жасыру','440 ms · InOutCubic','Drag ↑ → hidden → hover → peek → click → open'),('02','Панельдің ашылуы','420 ms · OutQuint','Opacity 0 → 1 · Y −22 → 0 · Scale 0.98 → 1'),('03','Тыңдау','Loop 1.6 s · EaseInOut','Soft ring 1 → 1.08 · Gaze toward cursor'),('04','Сөйлеу','120–220 ms · Smooth','Mouth rest → open → narrow · Blink 3–6 s'),('05','Батырма және фокус','100–160 ms · EaseOut','Hover fill · Focus outline · Press 0.98'),('06','Қозғалысты азайту','120 ms · Dissolve','No drift, squash, wave or idle motion')]
for i,(num,head,timing,detail) in enumerate(motion_items):
    x=72+(i%2)*660;y=374+(i//2)*236
    mc += [rect(x,y,624,204,'white',24),txt(num,x+24,y+22,80,15,'muted',True),txt(head,x+24,y+57,578,25,bold=True),txt(timing,x+24,y+103,578,16,'accent',True),txt(detail,x+24,y+145,570,14,'muted')]
mc += [txt('Figma prototype: click navigation + timed vision result.\nLive cursor gaze, lip sync and drag-to-camera require application code.',72,1102,1300,17,'muted')]

def resolve(n):
    if n['type']!='instance': return n
    src=COMPONENTS[n['ref']]
    return dict(n,type='frame',children=src['children'],scale=n['w']/src['w'])

def svg_node(n):
    n=resolve(n);typ=n['type'];x=n.get('x',0);y=n.get('y',0);w=n['w'];h=n['h'];name=html.escape(n['name'],quote=True)
    attr=f'data-name="{name}"'
    if n.get('target'): attr+=f' data-target="{n["target"]}" style="cursor:pointer"'
    if typ=='frame':
        bg=f'<rect width="{w}" height="{h}" fill="{n["fill"]}"/>' if n.get('fill') else ''
        return f'<g {attr} transform="translate({x} {y}) scale({n.get("scale",1)})">{bg}'+''.join(svg_node(ch) for ch in n['children'])+'</g>'
    if typ=='text':
        weight=600 if n.get('bold') else 400
        content=''.join(f'<tspan x="{x}" dy="{0 if i==0 else round(n["size"]*1.45)}">{html.escape(line)}</tspan>' for i,line in enumerate(n['text'].split('\n')))
        return f'<text {attr} x="{x}" y="{y+n["size"]}" fill="{n["fill"]}" font-family="Segoe UI, Inter, sans-serif" font-size="{n["size"]}" font-weight="{weight}">{content}</text>'
    stroke=f' stroke="{C.get(n["stroke"],n["stroke"])}" stroke-width="1"' if n.get('stroke') and typ!='path' else ''
    effect=' filter="url(#shadow)"' if n.get('shadow') else ''
    if typ=='rect': return f'<rect {attr} x="{x}" y="{y}" width="{w}" height="{h}" rx="{n.get("r",0)}" fill="{n["fill"]}"{stroke}{effect}/>'
    if typ=='ellipse': return f'<ellipse {attr} cx="{x+w/2}" cy="{y+h/2}" rx="{w/2}" ry="{h/2}" fill="{n["fill"]}"{effect}/>'
    # Icons use 24-unit coordinates. Avatar paths use 64-unit coordinates.
    base=24 if n['name'].startswith('Icon') else 64
    if n['name']=='Eyes': base=64
    return f'<path {attr} transform="translate({x} {y}) scale({w/base} {h/base})" d="{n["d"]}" fill="{n.get("fill") or "none"}" stroke="{n.get("stroke") or "none"}" stroke-width="{n.get("sw",1.8)}" stroke-linecap="round" stroke-linejoin="round"/>'

def svg(frame):
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{frame["w"]}" height="{frame["h"]}" viewBox="0 0 {frame["w"]} {frame["h"]}"><defs><filter id="shadow" x="-60%" y="-80%" width="220%" height="280%"><feDropShadow dx="0" dy="6" stdDeviation="9" flood-color="#536278" flood-opacity="0.14"/></filter></defs>{svg_node(frame)}</svg>'

allframes=[foundation]+SCREENS+[motion]
for i,f in enumerate(SCREENS): f['x']=(i%6)*720;f['y']=(i//6)*740
data=dict(title='Do AI · Silver · Complete interface',tokens=C,components=COMPONENTS,
          pages=[dict(name='01 · Design system',frames=[foundation]),dict(name='02 · Product screens',frames=SCREENS),dict(name='03 · Motion',frames=[motion])])
(OUT/'design.json').write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
for f in allframes:
    copy=dict(f,x=0,y=0)
    (OUT/'screens'/((f.get('id') or ('motion' if f is motion else 'design-system'))+'.svg')).write_text(svg(copy),encoding='utf-8')

# A browser prototype mirrors all native Figma navigation without a server.
cards=[]
for f in SCREENS:
    key=f['id'];cards.append(f'<article data-category="{html.escape(f["category"])}"><button class="preview" onclick="show(\'{key}\')"><img loading="lazy" src="screens/{key}.svg" alt="{html.escape(f["name"])}"></button><p><small>{f["category"]}</small><br>{html.escape(f["name"])}</p></article>')
inline={f['id']:svg(dict(f,x=0,y=0)) for f in SCREENS}
template='''<!doctype html><html lang="kk"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Do AI — Silver UI</title><style>
*{box-sizing:border-box}body{margin:0;background:#F1F3F6;color:#364255;font:16px 'Segoe UI',sans-serif}header{max-width:1440px;margin:auto;padding:70px 48px 36px}h1{font-size:64px;letter-spacing:-2px;margin:22px 0}header p{color:#718096;font-size:20px;max-width:800px;line-height:1.6}.eyebrow{letter-spacing:3px;font-size:12px;font-weight:600}button,a{font:inherit}button{cursor:pointer;border:0}.start{padding:16px 24px;border-radius:16px;background:#364255;color:white;margin:8px 12px 8px 0}.secondary{background:white;color:#364255}nav{display:flex;gap:8px;flex-wrap:wrap;margin-top:28px}nav button{border-radius:30px;padding:10px 18px;background:white;color:#526077}nav button.active{background:#364255;color:white}main{max-width:1440px;margin:auto;padding:0 32px 60px;display:grid;grid-template-columns:repeat(3,1fr);gap:28px}article{min-width:0}article p{margin:10px 12px 22px;font-size:17px;line-height:1.8}small{font-size:11px;color:#718096;text-transform:uppercase;letter-spacing:1px}.preview{padding:0;display:block;width:100%;background:transparent;border:1px solid white;border-radius:24px;overflow:hidden;box-shadow:0 12px 34px #53627812;transition:transform .2s}.preview:hover{transform:translateY(-4px)}.preview img{display:block;width:100%}dialog{border:1px solid white;padding:0;border-radius:30px;background:#F1F3F6;max-width:calc(100vw - 24px);max-height:96vh;box-shadow:0 20px 100px #17233655}dialog::backdrop{background:#27384c80;backdrop-filter:blur(12px)}.toolbar{height:54px;padding:10px 18px;display:flex;justify-content:space-between;align-items:center;gap:20px}.toolbar button{background:white;color:#364255;border-radius:12px;padding:8px 16px}.toolbar span{color:#718096;font-size:12px}#stage{width:min(640px,calc(100vw - 30px),calc(96vh - 58px))}#stage svg{display:block;width:100%;height:auto}footer{padding:40px 48px;color:#718096}a{color:#526b89}.motion #stage svg{animation:enter .42s cubic-bezier(.22,1,.36,1)}@keyframes enter{from{opacity:0;transform:translateY(-15px) scale(.985)}to{opacity:1;transform:none}}@media(max-width:900px){main{grid-template-columns:repeat(2,1fr)}h1{font-size:46px}}@media(max-width:600px){main{grid-template-columns:1fr}header{padding:38px 28px}h1{font-size:36px}}@media(prefers-reduced-motion:reduce){*{animation:none!important;transition:none!important}}
</style><header><div class="eyebrow">DO AI / SILVER / COMPLETE INTERFACE</div><h1>Жақын жерде.<br>Көзге түспейді.</h1><p>Ашық күміс түсті, жұмсақ пішінді жеке AI көмекші. Камера астындағы шағын капсуладан толық жұмыс кеңістігіне дейін.</p><button class="start" onclick="show('welcome')">Прототипті ашу ↗</button><button class="start secondary" onclick="show('menu')">Мәзірден бастау</button><a href="screens/design-system.svg" target="_blank">Дизайн жүйесі</a> · <a href="screens/motion.svg" target="_blank">Анимация</a><nav id="filters"></nav></header><main>CARDS</main><footer>COUNT screens · Native Figma layers + SVG · Fictional sample data · UI design concept, not a live AI service.</footer><dialog id="viewer"><div class="toolbar"><button onclick="back()">← Артқа</button><span id="screenName"></span><button onclick="closeViewer()">Жабу ×</button></div><div id="stage"></div></dialog><script>
const screens=SCENE,meta=META,viewer=document.getElementById('viewer'),stage=document.getElementById('stage');let history=[],timer;
function show(id,push=true){if(!screens[id])return;clearTimeout(timer);if(push)history.push(id);stage.innerHTML=screens[id];document.getElementById('screenName').textContent=meta[id].name;viewer.classList.remove('motion');void viewer.offsetWidth;viewer.classList.add('motion');if(!viewer.open)viewer.showModal();if(meta[id].target&&meta[id].trigger==='AFTER_TIMEOUT')timer=setTimeout(()=>show(meta[id].target),meta[id].timeout*1000)}
function closeViewer(){clearTimeout(timer);viewer.close()}function back(){history.pop();show(history[history.length-1]||'menu',false)}
stage.addEventListener('click',e=>{let n=e.target.closest('[data-target]');if(n)show(n.dataset.target)});stage.addEventListener('pointerover',e=>{let n=e.target.closest('[data-target]');if(n&&history.at(-1)==='dock-hidden')show('dock-peek')});viewer.addEventListener('cancel',()=>clearTimeout(timer));
const cats=['Барлығы',...new Set(Object.values(meta).map(x=>x.category))];document.getElementById('filters').innerHTML=cats.map((x,i)=>`<button class="${i===0?'active':''}" onclick="filter(this,'${x}')">${x}</button>`).join('');function filter(el,v){document.querySelectorAll('nav button').forEach(b=>b.classList.remove('active'));el.classList.add('active');document.querySelectorAll('article').forEach(a=>a.hidden=v!=='Барлығы'&&a.dataset.category!==v)}
</script></html>'''
meta={f['id']:{k:f[k] for k in ['name','category','target','trigger','timeout'] if k in f} for f in SCREENS}
template=template.replace('CARDS',''.join(cards)).replace('COUNT',str(len(SCREENS))).replace('SCENE',json.dumps(inline,ensure_ascii=False)).replace('META',json.dumps(meta,ensure_ascii=False))
(OUT/'index.html').write_text(template,encoding='utf-8')
print(f'Generated {len(SCREENS)} screens, {len(COMPONENTS)} avatar components and 3 Figma pages.')
