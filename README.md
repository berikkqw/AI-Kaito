## Do AI 0.33 — living companion

Run `dist/companion-033/DoAI/DoAI.exe`. Fourteen characters have gentle hair/fringe motion, distinct gesture timing and conversational personalities. A first poke surprises, repeated pokes annoy, and petting resets the reaction (reserved characters blush). Idle companions sleep after five minutes; wake-name activation restores listening. Character controls include a shield for Focus, a moon for automatic sleep, and a personal-memory shortcut. Memory supports search, explicit edits and deletion.

Focus suppresses unsolicited startup speech and completion celebrations. Timers, reminders, errors and newly unread messages from chats explicitly marked with the heart show a small amber indicator. Existing consent and tool approval prompts remain intact. Explicit conversations and wake commands still work.

Natural speech uses provider word timestamps and approximate KK/RU/EN grapheme visemes aligned to playback position, gated by decoded audio energy. It is **not phoneme-level forced alignment**. Clone voices and missing timing use an acoustic fallback; system voices retain word-triggered amplitude. Metadata is transient inside the speech job and deleted with its audio. No new voice consent is enabled by this update.

Validation: full regression suite, 14-character mood/theme gallery, localized controls, synthetic audio/pointer motion, and muted three-language online speech with timed mouth shapes.

## Do AI 0.32 — continuous facial animation

Speech amplitude now controls a continuous mouth deformation. The eyes follow the pointer with easing and blink without replacing the entire portrait. Petting eases into a soft expression and head tilt. Kakashi keeps his mask. Reduced-motion mode remains supported. Run `dist/companion-032/DoAI/DoAI.exe`. Shader source is `doai/qml/face.frag`; rebuild its portable Qt shader with `python tools/build_face_shader.py`. Validation: `tools/check_live_face.py`, `tools/check_mascot_gallery.py`, and `tools/check_appearance.py`.

# Do AI 0.31 — жұмсақ chibi бастар және жеке мінез

`dist/companion-031/DoAI/DoAI.exe` — негізгі нұсқа; толық папканы сақтаңыз.

**+ → Кейіпкерлер**: 14 кейіпкер, соның ішінде Эрен. Бірінші берілген суреттегідей жұмсақ chibi стиль, тек бас, мөлдір фон. Әр кейіпкерде сегіз бөлек сурет кадры бар: қалыпты, қуаныш, ренжу, ойлану, ұйқы, жыпылықтау, сөйлеу, ерекше күй. Мәзірдегі белгішелер эмоцияларды алдын ала көрсетеді.

Түрту — ренжу және қысқа ерекше реакция; сипау/басып ұстау — қуану. Наруто қуанып клон бейнелерін шығарады; Эрен ренжігенде қысқа титан-бас күйіне ауысады. Годжо, Леви, L және басқаларының қимыл қарқыны, бас бұруы, жыпылықтау уақыты әртүрлі. Сөйлеу кадры нақты дыбыс деңгейімен ауысады. Қозғалысты азайту қосулы болса автоматты анимациялар тоқтайды; эмоцияны қолмен таңдауға болады.

Әр кейіпкердің анимеден шабыттанған сөйлесу мінезі бар. Жұмыс пен оқу жауабы пайдалы әрі нақты қалады; рұқсаттар, таңдалған тіл және әрекеттердің нәтижесін шынайы көрсету ережелері өзгермейді. Бұл бейнелік стиль, нақты кейіпкердің дауысы не ресми анимациясы емес.

---

# Do AI 0.30 — аниме кейіпкерлері және iPhone байланысы

`dist/companion-030/DoAI/DoAI.exe` — негізгі нұсқа; толық папкасымен бірге қолданыңыз.

- **+ → Кейіпкерлер / Персонажи**: пайдаланушы таңдаған 13 аниме кейіпкері. Сыртқы фонсыз PNG портреттер; Наруто, Какаши, Саске, Итачи, Микаса, Сакура, Годжо, Леви, Юдзи, Нобара, L, Мэгуми және Лайт. Ескі скиндер таңдауда жоқ; бұрынғы сақталған таңдаулар Годжоға көрсетіледі.
- Түрту — ренжу, курсормен сипау немесе басып ұстау — қуану. Жыпылықтау, бас қимылы, сөйлегендегі ауыз қимылы бар. Какашидің маскасы сақталады. Кейіпкер түстерін ауыстыру мәзірі алынды; бастапқы сурет түстері сақталады.
- **Телефон** енді Safari орнына Apple құрылғы байланысын қолданады. iPhone құлпын ашып, компьютермен бір Wi-Fi/хотспотқа қосыңыз, жаңартыңыз және құрылғыны таңдаңыз. Бұрынғы «Доверять этому компьютеру» жұбы қайта пайдаланылады. Wi-Fi байланысы бұрын қосылмаса, USB арқылы бір рет жалғап, панельдегі Wi-Fi батырмасын қолданыңыз. Apple құрылғы драйвері/сервисі қажет.
- Қосылған телефонның құрылғы, сақтау орны және қолданба атауы/нұсқасы көрсетіледі. DCIM/медиа папкасын өзіңіз ашып, таңдаған файлды компьютерге жүктей аласыз (256 МБ дейін). Бұл телефон экранын көрсету немесе барлық iOS файлдарына кіру емес. Файлдар автоматты оқылмайды. Ескі HTTPS файл алмасу бөлек қосымша тәсіл ретінде сақталған.

Жаңарту аккаунттарды, жеке жадты, чаттарды, дауыс үлгісін және экранға берілген рұқсатты сақтайды. Дауыс тілі бұрынғыдай қолмен таңдалады. Құрастыру: жергілікті iPhone SDK нұсқалары мен орнату қадамдары [third_party/iphone-runtime](third_party/iphone-runtime/README.md) ішінде.

---

# Do AI 0.29 — түсті интерфейс, жеке чаттар және экран контексті (тарих)

`dist/companion-029/DoAI/DoAI.exe` — негізгі нұсқа; жанындағы барлық файлдар қажет.

- Қара/ақ негіз, жұмсақ қозғалыс, фирмалық түсті вектор логотиптер. Агент тізімінде атаулар tooltip ішінде, лимит агент карточкасында көрсетіледі. Белгісіз лимит пайызға айналдырылмайды; сайтты аша алу аккаунтқа кіргенді білдірмейді. Жасыл — тексерілген қолжетімділік, сары — белгісіз, қызыл — қате/лимит.
- 10 жаңа жалпы скин, 8 бренд скині және агентке сай автоматты таңдау. Көзқарас, жыпылықтау, сөйлеу мен түрту реакциялары сақталған. Логотип тізімдегі агентті, скин негізгі кейіпкерді көрсетеді.
- Жеке чаттар: әңгіме, оқу, жұмыс. Жаңа чат, жабу, архивтен қайта ашу және әр чаттың жеке мәтін жобасы. Тарихты сақтау қосулы болса, соңғы 50 чат сақталады (әр чатта 100 хабарлама/65 536 таңбаға дейін); өшік болса тек осы іске қосылғанда бар. Экран контексті мен жеке жергілікті жауаптар дискке сақталмайды. Бір чаттың мәтіні басқа чатқа қосылмайды. Қайта ашылған чаттың соңғы 12 қалыпты хабары сол чатқа жауап беретін агент контекстіне кіреді.
- Дауыс тілі **Баптау → Дауыс** ішінде қолмен таңдалады: қазақша, орысша, English. Автоматты тіл ауыстыру жоқ. Алғашқы таңдау — қазақша. Өзгерткен соң сақтаңыз. Есім расталғанда қысқа жауап беріледі; сөйлемдегі терістеу мен күмәнді команда орындалмайды.
- **Баптау → Жалпы → Экран контексті**: бастапқыда өшірулі. Рұқсаттан кейін соңғы сурет әр 3 секундта тек RAM ішінде жаңарады; «Экранда не болып жатыр?» дегенде орнатылған жергілікті vision моделі талдайды. Бұлтқа жіберілмейді, фондық AI талдауы немесе өздігінен әрекет ету жоқ. Бақылау кішкентай панельде де түсті нүктемен көрінеді, тоқтатылғанда сурет жойылады. Қосылған баптау келесі іске қосылуға сақталады. Қолмен экран түсіру бұрынғыдай бөлек растауды қолданады.
- WhatsApp сақталған контакт аттарын алады; Instagram кіру қателерін ажыратып, 2FA кодын және қайта тексеруді ұсынады. Жеке Instagram байланысы бейресми: сервис растауын пайдаланушы өзі аяқтауы керек, нақты аккаунтқа кіру кепілденбейді.
- **iPhone**: бір Wi-Fi желісінде телефон бөліміндегі HTTPS мекенжайын Safari-де ашып, 5 минуттық бір реттік кодты енгізіңіз; компьютерде жұптауды растаңыз. Safari беті ашық тұрғанда онлайн белгі көрінеді. Өзіңіз таңдаған фото/файлды ғана жібереді және компьютерде алдын ала қарайды. Телефонның барлық ішкі мазмұны ашылмайды. QR міндетті емес. Жергілікті сертификаттың SHA-256 ізін панельмен салыстырыңыз; firewall автоматты өзгертілмейді.

Жаңарту аккаунттарды, жеке жадты және дауыс үлгісін сақтайды. Бұрынғы шығарылымдар туралы жазбалар төменде.

---

# Do AI 0.28 — шақыруға жауап және кідіріссіз команда кезегі

`dist/companion-028/DoAI/DoAI.exe` — негізгі нұсқа.

«Кайто» есімі танылғанда «Тыңдап тұрмын» бір рет айтылады. «Кайто, ютуб аш» сияқты толық команданың орындалуы осы қысқа жауаптың аяқталуын күтпейді. Нәтиже туралы жауап содан кейін айтылады. Тек есім айтылса, келесі сөзіңізді тыңдайды; мәтінді тексеру не Enter басу қажет емес.

Шақыру жауабындағы сервис қосқан ұзақ соңғы тыныштық алынып, сөзден кейін 200 мс табиғи үзіліс сақталады. Тек осы бекітілген қысқа жауаптар өңделеді; әңгімедегі қалыпты жауаптар қиылмайды.

Табиғи Microsoft дауысына бұрын рұқсат берілгенде, бекітілген қысқа шақыру жауабы алдын ала дыбыссыз дайындалып, компьютерде сақталады. Жеке хабарлама немесе чат бұл дайындыққа жіберілмейді. Дауыс/шақыру өшірілсе, фондық дайындық тоқтайды. Есім тексерілгеннен кейін жауап беріледі; үзіліссіз айтылған толық сөйлем алдымен аяқталуы керек. «Ашпа» және басқа тыйымдар командаға айналдырылмайды.

---

# Do AI 0.27 — жылдам дауыс және фондық шу сүзгісі

`dist/companion-027/DoAI/DoAI.exe` — негізгі нұсқа.

- Микрофон агент тексерілуімен қатар қосылады; тыңдау қайта басталғанда бір секундтық үзіліс жоқ. Агенттің қолжетімділігі 30 секундқа кэштеледі; нақты сұрауда лимит не қате шықса басқа қолжетімді агентке ауысу сақталған.
- Сөйлеуден кейінгі тыныштық шегі — 360 мс (100 мс аудио блоктарымен шамамен 400 мс). Қысқа үзілістер және сөздің басы сақталады. Шуыл, төмен жиілікті гуіл және жеке шертулердің әсері азайтылды; басқа адамның даусын толық бөліп тастау мүмкін емес.
- Қазақша сөйлемге қажетсіз ағылшынша/орысша тану қайталанбайды. «Ашпа», «не открывай», «don't open» сияқты тыйымдар мен жеке сөздік тексерістері сақталған.
- Дауыс қосулы және жергілікті агент таңдалғанда мәтіндік модель фондық тапсырмада алдын ала жүктеледі. Жүктеуге чат/жад/файл жіберілмейді. Модель 10 минут жадта ұсталады; бұл RAM/VRAM пайдаланады. Сурет моделінің босатылуы өзгермеген.
- Ауызша жауап қысқа әрі тікелей сұратылады; толық түсіндіруді сұрауға болады. Табиғи дауыстың алғашқы бөлігі 140 таңбадан аспайды, кейінгі бөліктер біріктіріліп дайындалады.

Нақты жылдамдық микрофонға, компьютер жүктемесіне және онлайн дауыстың желісіне байланысты. Аудио тану жергілікті қалады; экран/файл/компьютер әрекеттерінің рұқсаттары өзгермейді.

---

# Do AI 0.26 — сөздік, әрекеттер тарихы және оқу

`dist/companion-026/DoAI/DoAI.exe` — негізгі нұсқа. Жаңа бөлімдер **+** мәзірінде; қалағанын төменгі панельге бекітуге болады.

- **Сөздік**: атау мен оның айтылу нұсқаларын қосыңыз. Мысалы, `YouTube` → `ютуб, ютюб`. Тануға қысқа сөздік беріледі, дайын мәтіндегі нақты нұсқалар түзетіледі. Терістеу мен ояту есімі бұрмаланбайды. Бұл жеке сөздік, дауысты қайта үйрету емес.
- **Әрекеттер**: Do AI арқылы жасалған компьютер әрекеттері. Өзгермеген файлды жылжыту/көшіру, құрылған бос папка және дыбыс деңгейі кері қайтарылады. «Кері қайтар» — соңғы әрекетке қатысты; нақты жол мен әрекет қайта расталады. Файл өзгерсе, орны толса немесе әрекет қолдау таппаса, кері қайтару бұғатталады. Өшірілген файлдар, жіберілген хабарламалар және басқа қолданбалардың әрекеттерін автоматты қайтармайды.
- **Оқу**: мәтіні бар PDF, DOCX, TXT, MD (20 МБ дейін). Конспект, түсіндіру, шағын тест және жауапты тексеру. Үлкен құжаттан белгіленген үзінділер алынады; скандар үшін OCR мәтіні қажет. Құжат жергілікті оқылады, сыртқы агентке жіберу әр сұрауда расталады. AI орнатылған/қосылған болуы керек, нәтижеге құжат бөлімдерінің сілтемесі сұратылады.
- **Жұмыс**: жоба атауы, аяқталған іс және келесі қадамды өзіңіз сақтайсыз. «Кеше қайда тоқтадық?» — соңғы сақталған нүктені жергілікті түрде айтады. Жұмыс барысы автоматты бақыланбайды.
- **Экран → Көрсет**: қолмен түсірілген суреттегі батырмаларды AI белгілейді. Ұсынылған қадамды қарап, «8 секунд көрсету» басыңыз. Ақ-қара контур басуды бөгемейді, өзі баспайды; терезе ауысса жаңа түсірілім керек. Координаттарды AI ұсынатындықтан нақты экранға сәйкестігін тексеріңіз.
- **Телефон**: компьютер мен телефон бір Wi-Fi желісінде болуы керек. Бөлімдегі қосқыш серверді уақытша қосады; QR 5 минут жарамды. Жергілікті HTTPS сертификаты телефонда ескерту беруі мүмкін: панельдегі SHA-256 ізімен салыстырыңыз. Жұптау мен әр мәтін/бұйрық/файл компьютерде расталады. Мәтін чат жобасына түседі; файл (5 МБ дейін) `phone-inbox` ішінде кездейсоқ атаумен сақталады, орындалмайды. Қауіпті файл түрі `.upload` болып сақталады. Өшіру/жұпты ажырату сессияны жояды. Қорғаныс қабырғасы автоматты өзгертілмейді; нақты телефондағы Wi-Fi байланысын пайдаланушы тексеруі керек.

Дауыс үлгісі, аккаунттар, жеке жад және 0.25 мүмкіндіктері сақталады.

---

# Do AI 0.25 — жеке жад және сөйлесуді бөлу

`dist/companion-025/DoAI/DoAI.exe` — негізгі нұсқа.

Кайто сөйлегенде өзіңіз сөйлей бастасаңыз, жауап тоқтап, айтқаныңыз қабылданады. Алғашқы 600 мс дыбыс жедел жадта сақталады; тану компьютерде орындалады. Жүйе шығыс дыбысты тек жаңғырықты ажырату үшін пайдаланады, оны жазбайды және тануға жібермейді. Бөлме жаңғырығы мен микрофон сапасы әсер етеді; құлаққаппен сенімдірек. Нақты құрылғыда сезімталдықты тексеру керек. Дыбыс құрылғысы қолдамаса, микрофон түймесімен тыңдауға болады. Дауыс баптауында автоматты бөлуді өшіруге болады.

**+ → Жад және жоспар**: жеке мәліметтерді қосу/өзгерту/өшіру, күндік тапсырмалар мен еске салғыштар. «Есте сақта: менің атым Берік», «Жадымды көрсет», «Бүгінгі жоспар», «Тапсырма қос: жобаны аяқтау» — агентсіз де жұмыс істейді. Жад тек нақты сұрауыңыз бойынша сақталады. Еске салғыштар үшін Do AI іске қосылып тұруы керек. AI жауабында жадты пайдалану жеке қосқышпен басқарылады; қосымша қашықтағы агентке жіберу сол агенттің стилінде бөлек қосылады.

**+ → Сценарийлер**: сайт, дыбыс деңгейі және таймерден өз ретіңізді құрыңыз. Сақталған атауын/дауыс тіркесін айту немесе ▶ басу — іске қосу. Әр қадам нақты көрсетіліп, жеке расталады; бас тартсаңыз қалған қадамдар орындалмайды.

**+ → Экран**: түсірілімді растаңыз, керек аймақты белгілеңіз, «Түсіндір», «Аудар» не «Көмектес» таңдаңыз. Тек таңдалған аймақ талдауға жіберіледі. Тек мәтіндік агент таңдалса, сурет жергілікті Ollama vision моделіне бағытталады; ол орнатылып, іске қосулы болуы керек. Автоматты түсірілім жоқ.

**Агенттер → баптау белгішесі**: жеке мінез, жеті скин, жүйелік/табиғи/клондалған дауыс және табиғи дауыстың әйел/ер нұсқасы. Агент ауысқанда оның стилі қолданылады. Бұрынғы аккаунттар мен дауыс үлгісі сақталады.

---

# Do AI 0.24 — тірі персонаж

`dist/companion-024/DoAI/DoAI.exe` — негізгі нұсқа. Скин курсорға қарайды, жыпылықтайды, дем алғандай қимылдайды. Түрту — ренжу; басып ұстау — қуану. Сөйлегендегі ауыз қимылы ойнатылып жатқан дыбыс деңгейіне байланысты. Күлкі қимылы жауаптағы айқын күлкі белгісінен қосылады.

«Кайто, әңгімелесейік» — қысқа әңгіме бастайды. Жауаптан кейін қайта атын атамай жалғастыруға болады; 8 секунд үнсіздіктен кейін жабылады. «Болды», «Пока», «Stop listening» немесе скин жанындағы × — тоқтату. Қысқа компьютер бұйрықтары бір рет орындалады. Тек есім жеке айтылғанда «Тыңдап тұрмын» дейді.

Settings → Voice → Табиғи · Microsoft: қазақша Aigul, орысша Svetlana, ағылшынша Aria. API кілті қажет емес, интернет керек. Пайдаланушы рұқсатымен айтылатын мәтін Microsoft-ке жіберіледі; тану аудиосы жергілікті қалады. Edge сервисіне арналған бейресми клиент, сондықтан қолжетімділігі мен мінсіз акцентіне кепіл жоқ. Қосылу сәтсіз болса, жергілікті дауысқа ауысады. Клондалған дауыс сақталған, таңдауға болады.

«Кімнен хабарлама келді?» — тек қосылған аккаунттардың нақты чат атаулары бойынша жергілікті шолу. Хабар мәтіндері AI-ға жіберілмейді; WhatsApp оқылмағаны осы қолданба байқаған белсенділікпен шектеледі. Іске қосылғандағы шолу баптаулардан өшіріледі. Қосылмаған Instagram/Telegram мәліметін білмейді. Камера мен экран өздігінен қосылмайды.

---

# Do AI 0.23 — дауыс пен белгішелер

`dist/voice-icons-023/DoAI/DoAI.exe` — жаңа негізгі нұсқа. Тек «Кайто» деп атын жеке айтқанда «Тыңдап тұрмын» дейді. Атымен бірге бұйрық айтылса, бірден орындап, нәтижесін ғана сөйлейді. Микрофонды қолмен ашу қосымша сәлемдесу тудырмайды.

WhatsApp белгішесінің контуры мен телефон тұтқасы бөлек векторлармен салынады. Telegram белгішесі таза толтырылған ұшақ пішініне ауысты. Төменгі панельдегі аралық пен басу аймағы үлкейтілді, белгішелер ортаға тураланды.

---

# Do AI 0.22 — ықшам жеке чаттар

`dist/native-022/DoAI/DoAI.exe` — жаңа негізгі нұсқа. Төменгі панельде WhatsApp, Telegram және Instagram жеке белгішемен тұрады. Скин, чат тізімі, хабар көпіршіктері және Enter арқылы жауап жіберу — браузерсіз Qt интерфейсі.

WhatsApp: Қосу → QR → телефондағы «Байланысқан құрылғылар». Telegram: my.telegram.org сайтындағы жеке API ID/hash, телефон және растау коды. Instagram: логин/құпиясөз, қажет болса 2FA; жеке аккаунтқа арналған бейресми эксперименттік клиент. Қосылу үшін деректерді қолданбаның өзіне енгізіңіз, чатқа жібермеңіз.

Нақты аккаунтпен кіру/жеткізу тексерілмеді. Толық шектеулер мен сессия туралы ақпарат: MESSENGERS.md. Бұрынғы 0.21 веб-интерфейсі бұл нұсқада қолданылмайды.

---

# Do AI 0.21 — панель ішіндегі хабарламалар

`dist/messengers-021/DoAI/DoAI.exe` іске қосыңыз. Ескі нұсқадан толық шығыңыз.

+ → Хабарламалар → WhatsApp / Telegram / Instagram. Аккаунтқа өзіңіз кіріп, чатты таңдаңыз. Жауапты панель ішіндегі сервистің өз жазу жолында жазып жібересіз. Бөлек терезе ашылмайды. Панельді жасырсаңыз, сессия мен жазылып жатқан мәтін сақталады.

Веб-хабарламалар сол бөлімде көрінеді. Нақты жеткізу сервис баптауы мен аккаунтқа байланысты; аккаунтқа кіріп сынау қажет. Суреттегідей жеке ықшам чаттың орнына сервистің нақты веб-чаты қолданылады. Толық мәлімет: MESSENGERS.md.

---

# Do AI 0.20 — жылдам қазақша пәрмендер

Жаңа нұсқа: `dist/voice-020/DoAI/DoAI.exe`. Ескі нұсқадан толық шығып ашыңыз; папканы толық сақтаңыз.

«Кайто, Ютуб аш» үшін таныған сөзді агентке жіберіп жорамалдау қажет емес. Орысша танушы жалғауды шатастырса, сол дыбыс қазақша қайта тексеріледі. «Ютубаш», «Ютубты аш» және үтірмен бөлінген айтылым қабылданады; «ашпа» терістеуі сақталады. Түсініксіз пәрмен орындалмайды, қайта тыңдау ашылады.

NVIDIA қолжетімді болса, Whisper-small GPU-да INT8 режимінде жұмыс істейді. Қолданыстағы жергілікті CUDA кітапханалары пайдаланылады; жүйелік драйвер өзгермейді. GPU іске қосылмаса не жады жетпесе, CPU-дағы Whisper-base режиміне ауысады. Модель тыңдаудан бұрын қыздырылады. Тану офлайн, аудио бұлтқа жіберілмейді.

Атымен шақыру, тек скин көрсету, Enter-сіз орындау және қолжетімді агентке ауысу сақталған. Тану жылдамдығы сөйлеуге және компьютерге байланысты; қысқа атаулар әлі қате танылуы мүмкін.

---

# Do AI 0.19 — автоматты дауыстық режим

Ескі қолданбадан ⋯ → Шығу арқылы толық шығып, `dist/voice-019/DoAI/DoAI.exe` ашыңыз. Папканы толық сақтаңыз.

Аты танылғанда тек агенттің скині көрініп, «Тыңдап тұрмын» дейді. Толық бұйрық жауапты күтпей орындала бастайды; тек атын айтсаңыз, одан кейін бұйрықты тыңдайды. Микрофон батырмасы да сөйлеу аяқталғанда сұрауды автоматты жібереді. Enter мен мәтінді тексеру терезесі қажет емес. Скинді басу немесе Escape — тоқтату. Маңызды компьютер әрекеттерінің жеке растауы сақталған.

Баптаулар → Дауыс → Сөйлеу тілі → Автоматты: қазақша, орысша, ағылшынша. Жауап тілі интерфейстен бөлек анықталады. Дұрыс танылған YouTube бұйрығы қазақша сөздікпен қайта алмастырылмайды; түсініксіз атау жорамалданбайды. Жергілікті шағын модельдер кейде қысқа сөзді немесе санды қате таниды; мінсіз тануға кепіл жоқ.

Белгілі лимиті таусылған агент өткізіледі. Қате немесе лимит кезінде басқа бапталған агентке автоматты ауысады; орындалған әрекетті қайталамайды. Сервис көрсетпеген токен қалдығы анықталмайды. Агент жоқ болса, оны дауыспен хабарлайды; YouTube ашу секілді нақты жергілікті пәрмендер AI токенін қажет етпейді.

---

# Do AI 0.18 — қазақша дауыс

Ескі қолданбадан ⋯ → Шығу арқылы толық шығып, `dist/kazakh-018/DoAI/DoAI.exe` ашыңыз. Бүкіл папканы бірге сақтаңыз.

Баптаулар → Дауыс → Сөйлеу тілі → Қазақша → Сақтау. Интерфейс орысша немесе ағылшынша қала алады. Атымен шақыруды микрофон белгісі қосады.

Қазақша сөйлемдер енді жергілікті Vosk Kazakh 0.42 моделімен танылады; атымен шақыру үшін Whisper қалады. Интернет пен ақылы API қажет емес. Сөйлеу детекторы тұрақты шуды сөйлеу деп есептемеуге көмектеседі. Модельдер тыңдауға дейін дайындалады.

«Кайто, музыка қой» сияқты толық бұйрық артық дауыстық растауды күтпей жіберіледі. Тек «Кайто» десеңіз, «Тыңдап тұрмын» деп бұйрықты күтеді. Сөйлеуден кейін 0,6 секунд үзіліс сұрауды аяқтайды. «Бес минутқа таймер қой», «дыбысты елу пайызға қой» қолданылады. Қауіпті әрекеттерге жеке растау сақталған.

Тану мінсіз емес: қысқа сөздер мен аралас тілдегі атаулар қате танылуы мүмкін. Сынақ жасанды дыбыспен жүргізілді, пайдаланушының микрофонымен тексерілген жоқ. Алғашқы дайындық пен компьютер жылдамдығы кідіріске әсер етеді.

---

# Do AI 0.17 — жылдам атымен шақыру және агент ауыстыру

Ескі қолданбадан толық шығып, `dist/fast-voice-017/DoAI/DoAI.exe` ашыңыз. Чаттағы жоғарғы микрофон арқылы атымен шақыруды қосыңыз.

Атау алдында жиналған ұзақ үнсіздік алынып тасталады. Kaito атауы үшін жылдам декодтау және 0,35 секундтық үзіліс қолданылады; толық бұйрық бөлек өңделеді. Тынық дауысқа сезімталдық көтерілді, дыбыс деңгейі қалыпқа келтіріледі. «Тыңдап тұрмын» қысқа жауабы жылдам Windows даусымен айтылады; негізгі жауаптар таңдаған дауысыңызда қалады. Атау танылғанда панель ашылады. Қазақша интерфейсте нақты орысша бұйрықтар да қолданылады. Күмәнді/қайталанған мәтін автоматты бұйрыққа айналдырылмайды.

Автоауысу қосулы болса, агентке кіру, байланыс, модель немесе лимит қатесінде басқа бапталған агент тексеріледі. Ollama алдымен, одан кейін бар кілті/бағдарламасы бар агенттер қолданылады. Орындала бастаған әрекет басқа агентке қайталанбайды. Қолжетімді агент жоқ болса, бағдарлама оны ашық хабарлайды.

Жаңа үлкен ASR моделі жүктелмеді; осы жинақ жергілікті Whisper-base қолданады. Қазақша тану мінсіз емес, микрофон мен айтылымға байланысты. Толық мәлімет README_ISLAND.md ішінде.

---

# Do AI Island 0.16 — автоматты дауыс терезесі және Grok

Ескі қолданбадан толық шығып, `dist/voice-grok-016/DoAI/DoAI.exe` ашыңыз. Чаттың жоғарғы микрофоны атымен шақыруды қосады. Аты танылғанда дауыс терезесі бірден ашылып, «Тыңдап тұрмын» дейді; содан кейін тыңдайды. Сөйлеу аяқталып, шамамен 0,8 секунд үнсіздік болса, сұрау автоматты жіберіледі. «Kaito, YouTube аш» сияқты бір сөйлем де қабылданады. Микрофонды әр сұрақта басу қажет емес. Escape тыңдауды тоқтатады. Нақты тану жылдамдығы мен сапасы компьютерге және тілге байланысты.

Негізгі бетте агенттердің векторлық логотиптері бар. Жеке скин таңдаулары сақталған. Grok батырмасы `grok.com` сайтын ашады. Do AI ішіндегі Grok чаты үшін Агенттер → Grok API арқылы жеке xAI кілтін енгізу керек; бұл API ақылы, тегін веб-аккаунтпен бірдей емес. Ақылы сұрау сынақ кезінде жіберілген жоқ.

Толық мәлімет: [README_ISLAND.md](README_ISLAND.md).

---

# Do AI Island 0.15 — Kaito бұйрықтары және автожасыру

Жаңа қолданба: **`dist/commands-015/DoAI/DoAI.exe`**. Ашық тұрған ескі нұсқадан ⋯ → шығу белгісі арқылы толық шығыңыз. Жаңа EXE-ні `models`, `voice-runtime`, `_internal` папкаларымен бірге сақтаңыз.

Меңзерді панельден алып кетсеңіз, **0,8 секундтан соң автоматты жасырылады**. Камера астындағы шағын кейіпкерге қайта жақындатқанда шығады; басқанда ашылады. Бекіту, әрекетті растау және файл таңдау терезелері панельді ашық ұстайды. Бұрынғы «әрдайым көрсету» баптауы автожасыруға кедергі болмайды.

Баптаулар → Дауыс бөлімінде көмекшінің атын **Kaito** деп қойыңыз. Чаттың жоғарғы микрофон белгісі атымен шақыруды қосады. «Kaito» десеңіз, «Тыңдап тұрмын» деп жауап беріп, бұйрықты күтеді. Бір сөйлеммен «Kaito, YouTube аш» деуге де болады. Дауыс сұрақтарының жауабы таңдалған Windows немесе жергілікті клон даусымен оқылады. Escape тыңдауды тоқтатады; микрофон белгісімен қайта қосасыз.

- «YouTube аш», «Открой Google», «Open calculator» — сайт пен орнатылған бағдарламаны ашу.
- «Музыка қой», «Пауза», «Келесі ән», «Дыбыс 50» — музыка мен дыбысты басқару.
- «Таймер 5 минут» — кері санақ.
- Қалған сұрақтар чаттағы таңдалған агентке беріледі. Файл өзгерту, терезе басқару, мәтін теру және тышқан әрекеттері әр жолы бөлек растауды талап етеді.

«Музыка қой» ағымдағы тректі, сақталған файлды немесе радионы ойнатады. Сұралған ән жергілікті кітапханада болмаса, YouTube Music іздеуін ашады; әнді сол жерден таңдайсыз. Бұл Spotify Free шектеулерін айналып өтпейді.

Мәтіндік бұйрықтар қазақша, орысша және ағылшынша өңделеді. Микрофондағы тану сапасы тілге, айтылымға және шуға байланысты; қазақша Whisper-base тануы қателесуі мүмкін. Камераның жергілікті режимі мен бұрынғы растаулар сақталған. Толық тексеру деректері: [README_ISLAND.md](README_ISLAND.md).

---

# Do AI Island 0.14 — камера және дауыстық сөйлесу

Жаңа нұсқа: **`dist/clear-014/DoAI/DoAI.exe`**. Алдыңғы Do AI нұсқасынан шығып ашыңыз; бүкіл папканы бірге сақтаңыз.

Мәтін енді қисықтар арқылы салынады, вектор иконкалар үлкейтілді. Меңзерді панельден алып кетсеңіз, 1,2 секундтан соң кішірейеді. Бекіту белгісі немесе «әрдайым көрсету» баптауы оны ашық ұстайды.

Чаттағы **камера** белгісін басыңыз. Сол бетте камераны қосып, сұрақ жазыңыз немесе **телефон** белгісімен сөйлесуді бастаңыз. Дауыс режимі тыңдау → AI жауабы → дауыстап оқу → қайта тыңдау ретімен жұмыс істейді. Жауаптар осы бетте және чатта көрінеді. Тоқтату немесе Escape камера мен микрофонды өшіреді. Панель жасырылса да, қосылған камера/микрофонның ақ индикаторы көрінеді; панельді қайта ашып тоқтата аласыз.

Камера кадры сұрақ жіберген кезде ғана жергілікті Ollama vision моделіне беріледі. Жазба файлға сақталмайды және бұлтқа жіберілмейді. Камерасыз да дауыспен сөйлесуге болады. Бастапқы модельдер: `qwen3:4b-local` және `qwen3.5:2b`; API төлемі қажет емес. Жауап жылдамдығы ноутбукке байланысты. Дауыс үшін таңдалған Windows дауысы немесе бұрын қосылған жергілікті клон қолданылады.

---

# Do AI Island 0.13 — өз даусыңызбен сөйлейтін көмекші

Жаңа қолданба: **`dist/voice-013/DoAI/DoAI.exe`**. Ескі нұсқалардан шығып, осы файлды ашыңыз. `voice-runtime` қоса, бүкіл папканы бірге сақтаңыз.

Баптаулар → **Дауыс** → папка белгісі арқылы 5–30 секундтық таза дауыс жазбасын таңдаңыз. **«Менің дауысым»** қосылады; ▶ арқылы сынап тыңдаңыз. Жауаптарды оқу және атымен шақырғандағы жауап осы дауысқа ұқсатып айтылады. × Windows дауысына қайтарады.

Клондау қазақша, орысша және ағылшынша компьютерде орындалады. API кілті немесе ақылы сервис қажет емес. Дауыс үлгісі сыртқа жіберілмейді. Алғашқы дыбыс дайындалуы ұзағырақ; панель сол кезде жұмысын жалғастырады. Ұқсастық жазбаның сапасына байланысты.

Алдыңғы панель, музыка, радио және жеті скин сақталған. Толық нұсқаулық пен модель лицензиялары: [README_ISLAND.md](README_ISLAND.md).

---

# Do AI Island 0.12 — камера астындағы панель және музыка

Жаңа қолданба: **`dist/docked-012/DoAI/DoAI.exe`**. Ескі Do AI нұсқаларынан «Шығу» басып, осы файлды ашыңыз. Папканы толық сақтаңыз.

- Панель экранның жоғарғы жиегіне жапсырылады; тек төменгі екі бұрышы дөңгелек.
- Мәзір мен төменгі панель — иконкалар. Атаулары меңзермен көрінеді.
- Артық жаңартулар азайтылды, мәтін ағыны топталып жаңарады, қайталап іске қосу екінші көшірме жасамайды.
- Cat, Ghost, Moth, Nova — төрт жаңа векторлық скин.
- Музыка: өз файлдарыңыз, интернет-радио, іздеу, «Ұнағандар», кезек, қайталау және дыбыс деңгейі.

Spotify Free әндері ресми веб-плеерде ойнатылады. Do AI ішіндегі толық Spotify ойнатуына Premium қажет. Бұл нұсқадағы «Ұнағандар» — Do AI-дың жергілікті тізімі.

Толық нұсқаулық: [README_ISLAND.md](README_ISLAND.md).

---

# Do AI Island 0.11 — интерфейс, агенттер және лимиттер

Дайын қолданба: **`dist/island-011/DoAI/DoAI.exe`**. Бүкіл `DoAI` папкасын бірге сақтаңыз. Алдыңғы нұсқа ашық болса, оның мәзірінен «Шығу» басыңыз.

- Coucou архивіндегі құрылымға ұқсас ықшам панель, дөңгелек карточкалар, чаттың төменгі енгізу жолағы және Do AI-дың өз векторлық кейіпкері.
- Агенттер каталогы: орнатылған бағдарламаларды ашу және панельге қосу. Чатта Claude Code, жергілікті Ollama немесе өз API агентіңіз таңдалады.
- Codex белгісі → «Codex лимиттерін көрсету»: кірген CLI аккаунтының нақты лимиті оқылады. Claude деректері StatusLine hook арқылы келеді. Белгісіз лимит «—» болып көрсетіледі.
- Панельді бекіту, меңзермен ашу, үш тіл және атымен дауыстап шақыру сақталған. Ашық негізгі панель 520 × 190, жасырылған кейіпкер 46 × 30.

Толық нұсқаулық: [README_ISLAND.md](README_ISLAND.md).

Төменде бұрынғы нұсқалардың тарихы берілген.

---

# Do AI 0.7 — жаңартылған Silver интерфейсі

Жаңа қолданба: **`dist/silver-07/DoAI.exe`**. Бұрынғы нұсқаның tray мәзірінен «Шығу» басып, жаңа exe-ні ашыңыз. Дауыспен енгізуге арналған `models` папкасы exe жанында тұруы керек.

- Жолақтағы алтыбұрыш негізгі әрекеттер мәзірін ашады: дауыс, экранды талдау, жоспар, жад, тарих және баптаулар.
- Ашық сұр панельдер, жұмсақ көлеңкелер, бөлек жабу батырмасы және жаңа тапсырма карточкалары.
- Камера астындағы капсула **64 × 30**: жолақты жоғары ортаға сүйреңіз; меңзерді сол жерге апарсаңыз шығады, бассаңыз ашылады.
- Дауыс терезесінде тыныстағандай қозғалыс, смайликте көз қимылы мен жұмсақ сөйлеу анимациясы. Ауыз Windows дауысының сөз оқиғаларына ілеседі; сөз оқиғалары жоқ дауыста ырғақты анимация қолданылады. Бұл фонемаға дәл lip-sync емес.
- Жергілікті тегін чат пен vision модельдері, сақталған деректер және әрекет растаулары бұрынғыдай қолданылады.

Көрініс: `artifacts/silver-07/DoAI-Silver-07.png`; қозғалыс: `artifacts/silver-07/DoAI-Motion.gif`.

---

# Do AI 0.6 — тегін экран талдауы

Дайын қолданба: **`dist/local-vision/DoAI.exe`**. Ескі Do AI мәзірінен «Шығу» басып, осы нұсқаны ашыңыз. Модельдер осы ноутбуктегі Ollama ішінде орнатылды.

- Мәтіндік чат: `qwen3:4b-local`.
- Экран / сурет: `qwen3.5:2b` (жүктелген көлемі шамамен 2.7 ГБ).
- API кілті, карта және сұрауға төлем қажет емес. Жергілікті режим ақылы API-ға ауыспайды.

## Экранды талдау

1. Do AI мәзірінен «Экранды талдау» таңдаңыз.
2. Экран түсіруге рұқсат беріңіз. Рұқсатсыз түсірілім болмайды.
3. Алдын ала көрсетілген суретті қарап, жолақтағы сұрақты өзгертіңіз.
4. «Экранды талдау» немесе Enter басыңыз. Бас тарту / Escape суретті алып тастайды.
5. Жауапты күтіңіз. Алғашқы талдауда модельді жүктеу және суретті өңдеу уақыт алады. Осы ноутбуктегі жасанды тест суретін талдау 26–45 секунд алды; уақыт сурет пен жүктемеге байланысты.

Сурет тек `127.0.0.1:11434` мекенжайындағы жергілікті Ollama-ға беріледі. Бұлт моделі анықталса, сұрау тоқтатылады. Скриншот дискіге жазылмайды. Келесі сұрақтарда соңғы сурет қысқа сессиялық контексте пайдаланылады; жаңа сурет ескісінің пиксельдерін ауыстырады. «Чатты тазарту» контексті өшіреді. Суреттегі мәтін командалар ретінде орындалмайды: vision режимі тек талдайды, компьютер құралдарын іске қоспайды.

Кіші қаріп не бұлыңғыр сурет қате танылуы мүмкін. Қажетті терезені үлкейтіп, қайта түсіріңіз. PDF қолдауы өзгермеді: мәтінді TXT ретінде жіберіңіз. Дауыс үшін `models/whisper-base` папкасын exe жанында сақтаңыз.

Тексерілді: 71 автоматты тест, Windows-та растау/алдын ала қарау/бас тарту, жасанды суретпен нақты жергілікті vision жауабы. Нақты жеке жұмыс үстелі тест үшін түсірілген жоқ.

Модель: https://ollama.com/library/qwen3.5:2b
Ollama vision: https://docs.ollama.com/capabilities/vision

---


# Do AI · 0.5

Windows 10/11 үшін қалқымалы AI көмекші. Атауы мен `kaito.jpg` үлгісіндегі сұр жолақ дизайны сақталды. Көмекшінің жеке атын өзіңіз таңдайсыз.

## Іске қосу

Дайын қолданба: **`dist/local-vision/DoAI.exe`**. Дауыспен енгізу үшін жанындағы **`models` папкасын бірге сақтаңыз**. Python орнату қажет емес.

1. DoAI.exe ашып, көмекшінің атын таңдаңыз.
2. Толық AI сұхбаты үшін Settings ішіне Anthropic API кілтін енгізіңіз. Кілтсіз жоспар мен жергілікті командалар жұмыс істейді.
3. `Ctrl+Alt+Space` жолақты ашады. `Enter` сұрақты жібереді; `Shift+Enter` жаңа жол қосады; `Escape` сұрауды тоқтатады.
4. Үлкен панельдегі алтыбұрыш немесе жүйелік tray мәзірінен жоспарды, жадты, еске салғыштарды, экранды талдауды және баптауларды ашыңыз.

Мысалдар:

- `тапсырма қос Таныстырылымды дайындау` — интернетсіз тапсырма қосады.
- `бүгінгі жоспарымды көрсет` немесе `/plan` — аяқталмаған тапсырмаларды көрсетеді.
- `/open notepad` — растағаннан кейін Notepad ашады.
- AI кілтімен: «Ертең сағат 10:00-ге таныстырылым дайындау тапсырмасын қос, маңыздылығы жоғары болсын».
- AI кілтімен: «Менің негізгі жобам Do AI екенін есте сақта».
- AI кілтімен: «Жүктеулерден PDF тауып бер» немесе «Chrome ашып, YouTube-қа кір».

## What is implemented

- **Chat and bounded agent loop:** official Anthropic SDK, session context, tools, multi-step requests (maximum five tool rounds), result/error reporting and cancellation. The model is editable; the brief's default is `claude-sonnet-5-5`. Availability depends on the account.
- **Planner:** title, details, priority, deadline, estimated minutes, status and project/category. Create, edit, complete, reopen and delete from the panel or AI tools. Tasks survive restarts in SQLite.
- **Personal memory:** explicit facts that can be added and removed. Task/memory sharing with Anthropic is enabled following the project owner's explicit choice and can be disabled in Settings. Opting out clears the active provider context and removes personal-data tools from its tool list.
- **Reminders:** standalone reminders and task-deadline notifications one hour before the deadline. The app checks every 30 seconds. It must be running, including in the tray; missed reminders are offered at the next launch. Windows notification settings may suppress the toast. Delivered status means handed to Windows, not proof the user read it.
- **Local chat history:** optional, off by default. Version 0.29 keeps independent bounded chat workspaces; see the current release notes above. Attachments/private screen turns are not persisted. Clearing the selected chat clears its saved turns. Reopening a chat restores its recent public text as context for that chat's selected agent.
- **Voice input:** bundled multilingual Whisper Base on the CPU, with Kazakh, Russian and English language selection following the UI. Audio is held in memory and processed locally. It records up to 12 seconds and stops after a pause. Review the transcript and press Enter yourself. Recognition accuracy depends on language, microphone and background noise.
- **Wake name:** optional local listening, disabled by default. Say the chosen assistant name at the start of a phrase. It opens the bar and puts the command in the input for review; it never executes a spoken command automatically. A microphone icon and tray tooltip indicate listening. Escape in the active app pauses listening; activating the bar resumes an enabled listener. CPU transcription introduces latency.
- **Read aloud:** optional Windows text-to-speech. Available voices/languages depend on Windows. Kazakh speech synthesis is not guaranteed if no matching voice is installed.
- **Screen vision:** choose Analyze screen, approve the capture, edit the question, then press Enter to send the image to Anthropic. Only the display containing the assistant is captured. The assistant hides during capture; the image is resized to fit 1600×1000 and is not saved to disk. Escape discards it. No background screenshots.
- **File tools:** search/open, create one folder, copy a file, move/rename on the same drive, request deletion through Windows with Recycle Bin support, read a selected UTF-8 text file up to 100 KB. Copy/move never overwrite. System/app/hidden/reparse paths and recursive folder mutations are excluded. Windows may ask an additional deletion question; Recycle Bin availability depends on the volume.
- **Window and input tools:** read visible window titles after approval; focus, minimize, request close; type a single line; supported keyboard shortcuts; move/click/double-click/scroll within a selected window. Each input is bound to a window handle, process ID and exact title. If the window changes or Windows refuses focus, input fails safely. Closing requests normal app shutdown, without forcing a process to exit.
- **Settings:** English/Russian/Kazakh, light/dark/system theme, avatar, chosen name, personality, hotkey, autostart, always-on-top, API credentials, privacy switches and permission controls.

The document also describes later development stages. Fully autonomous visual navigation, arbitrary coordinate inference, automatic recovery across applications, software installation, account management and system configuration are **not implemented**. Mouse tools require exact client-area coordinates; the model is told not to guess them from a resized screenshot. Suggestions are based on the requested plan and authorized context; there is no silent monitoring of browsing, file use or active apps. The reference bar is retained instead of a walking character.

## Permissions and privacy

All model calls go through `ToolDispatcher` and `PermissionManager`.

| Tier | Behavior |
| --- | --- |
| SAFE | Internal notes, tasks and reminders; read authorized personal context |
| CONFIRM | Ask unless a revocable tool-wide permission was remembered |
| CRITICAL | Ask on **every call**; cannot be remembered or bypassed by the allowlist |

File mutation/read tools and every window/input control are CRITICAL. Confirmations show the exact paths, target window, text, keys or coordinates. Reading file text and window titles explicitly states the Anthropic destination. Unknown file paths require fresh confirmation even if opening files is allowlisted. Denials return to the model and are not retried. Escape and closing a permission panel cancel pending execution; an already completed OS action cannot be undone by cancellation.

Data lives in `%APPDATA%\DoAI`: config JSON, notes JSON, audit JSONL and `assistant.sqlite3`. These ordinary app data files are not encrypted. Audit logs include action arguments and results, including text the user authorized reading/typing. The API key uses Windows Credential Manager with a DPAPI-encrypted fallback restricted to the current user's SID. Raw SDK errors and API keys are not shown in the UI. Reset removes settings, permissions and the API key while retaining local records.

API chat requests and explicitly approved attachments use Anthropic. Task/memory sharing is controlled separately. Whisper audio stays local; downloading the public model contacts Hugging Face but does not send microphone audio or personal data.

## Development

Python 3.10+:

```powershell
python -m pip install -r requirements.txt
python tools/download_voice_model.py
python main.py
```

The voice model is about 150 MB and stays in `models/whisper-base`. Without it, the app attempts an installed Windows SAPI recognizer, if the chosen language is supported. Building:

```powershell
.\build.ps1
```

This downloads the model, creates `dist/DoAI.exe`, and copies `models` alongside it. The prepared scenario build is in `dist/local-vision/`. Keep the entire folder together. This is a portable app; there is no installer or code signing. Single-file extraction can take several seconds.

The PyInstaller spec collects Whisper's VAD assets, PortAudio, CTranslate2, Qt and translations. It excludes unrelated ICU/UCRT DLLs found on the build machine's PATH in favor of Windows system libraries. `DOAI_DATA_DIR` can isolate test data. No system-wide Python package installation is required for the prepared executable.

## Verification

```powershell
python -m pytest -q
python tools/render_assistant_preview.py
```

Tests cover persistence, task/reminder lifecycle, memory opt-out, local commands, permission denial/remember/revocation, non-rememberable critical actions, cancellation, file no-overwrite behavior, stale-window refusal, wake-name boundaries, UI editing and screen approval. Desktop actions and cloud calls are mocked in unit tests. Native Qt panels are separately rendered and visually checked.

`DoAI.exe --smoke-test` opens and closes the UI without credentials or global hotkeys. `DoAI.exe --voice-smoke-test` loads the local model, audio libraries and VAD on silence, without opening the microphone. Synthetic speech is also transcribed locally. Paid Anthropic calls and real microphone quality are not tested with user credentials or recordings. Automated native foreground-input testing was refused by Windows in the build session; refusal is reported rather than sending input elsewhere.

## Project layout

- `doai/app.py`: UI, tray, jobs, voice/screen consent, organizer and notifications.
- `doai/database.py`: SQLite tasks, memory, reminders and optional chat history.
- `doai/commands.py`: explicit local commands.
- `doai/local_voice.py`, `voice.py`: offline transcription and wake-name matching.
- `doai/ai/`: Anthropic/demo providers and context construction.
- `doai/tools/`: typed schemas and permission dispatcher.
- `doai/platform_win.py`: Windows shell, file/input controls, SAPI fallback, hotkey, startup and secret protection.
- `doai/ui/`: reference-style pill, cards, organizer, settings and icons.

Technical references: [Faster Whisper](https://github.com/SYSTRAN/faster-whisper), [SoundDevice streams](https://python-sounddevice.readthedocs.io/en/0.5.3/usage.html), [Windows speech recognition](https://learn.microsoft.com/en-us/dotnet/api/system.speech.recognition.speechrecognitionengine.recognize?view=netframework-4.8), [Windows file operations](https://learn.microsoft.com/en-us/windows/win32/api/shellapi/ns-shellapi-shfileopstructw).

## Silver Motion дизайны және камера астына жасыру

Жолақ 252×48 px: ашық сұр бет, жұмсақ көлеңке, 32 px смайлик. Үлкен панель 560 px; қысқа жауап өз мәтініне қарай ықшамдалады. Панель ашылуы 420 мс, камера астына жасыру/шығу 440 мс.

- Сол жақ смайликтен немесе бос жолақтан ұстап, экранның жоғарғы ортасына сүйреп босатыңыз: қолданба камера астына жасырылады.
- Тышқанды жоғарғы ортаға жақындатсаңыз, жолақ алдын ала көрінеді. Бір рет бассаңыз, мәтін енгізу ашылады. Алғашқы басу микрофонды іске қоспайды.
- Тышқанды алыстатсаңыз, басылмаған жолақ қайта жасырылады. Ctrl+Alt+Space арқылы да ашуға болады.
- Микрофонды басқанда шағын дауыс панелі мен сәндік толқындар пайда болады. Бұл дыбыс деңгейін өлшейтін құрал емес.
- «Жауапты дауыстап оқу» қосулы кезде смайликтің аузы сөйлеу басталғанда қимылдап, сөйлеу аяқталғанда тоқтайды. Қимыл сөздің фонемаларын дәл қайталамайды.
- Камера орны ретінде таңдалған экранның жоғарғы ортасы алынады. Бұл функция веб-камераға қосылмайды.

PNG дизайн көрінісі: `artifacts/DoAI-Silver-Motion.png`.


### Silver Motion 0.5

Камера астынан алдымен 84×36 px капсула шығады. Бір рет басқанда 420 мс ішінде 252×48 px жолаққа кеңейеді. Жоғары сүйреп жасырғанда кішірейіп, экраннан шығады; курсорды жоғарғы ортаға апарсаңыз қайта көрінеді.

Смайлик көзін жыпылықтатады, курсорға қарайды, тыныс алғандай тербеледі; тыңдау, ойлану және сөйлеу қимылдары бөлек. Windows дауыс қозғалтқышы сөз шекараларын жіберсе, ауыз сол оқиғаларға да жауап береді. Бұл фонемаға дәл ерін синхрондауы емес. Жасырылғанда анимация таймерлері тоқтайды.

Дауыс панелінде үлкен анимациялық смайлик, толқын және тоқтату батырмасы бар. Толқын — тыңдау күйінің визуалды әсері; микрофон деңгейінің өлшеуіші емес. Панельдер градиентпен, жұмсақ көлеңкемен және біртіндеп ашылу әсерімен жаңартылды.

Көріністер: `DoAI-Silver-Motion.png`, `DoAI-Motion.gif`. GIF нақты Qt компоненттерінен жасалған, дыбыссыз демо.
