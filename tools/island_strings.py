"""Maintain the island's en/kk/ru UI catalog additions."""
import json
from pathlib import Path

ROWS = '''
action_set_timer|Start {mode} timer for {seconds} seconds|{seconds} секундқа {mode} таймерін бастау|Запустить {mode} на {seconds} секунд
action_media_control|Media: {action}|Медиа: {action}|Медиа: {action}
action_set_volume|Set volume to {value}%|Дыбысты {value}% ету|Установить громкость {value}%
action_read_clipboard|Read the current text clipboard and send it to the selected AI|Ағымдағы буфер мәтінін оқып, таңдалған AI-ға жіберу|Прочитать текущий текст буфера и передать выбранному AI
island_ask|Ask anything…|Сұрағыңызды жазыңыз…|Напишите вопрос…
tab_home|Home|Басты|Главная
tab_claude|Claude|Claude|Claude
tab_music|Music|Музыка|Музыка
tab_chat|Chat|Чат|Чат
tab_timer|Timer|Таймер|Таймер
tab_inbox|Inbox|Кіріс|Входящие
tab_clipboard|Clipboard|Буфер|Буфер
tab_notes|Notes|Жазбалар|Заметки
hide|Hide island|Аралды жасыру|Скрыть остров
always_pill|Always show pill|Жолақты әрқашан көрсету|Всегда показывать строку
reduce_motion|Reduce motion|Қозғалысты азайту|Уменьшить анимацию
send|Send|Жіберу|Отправить
new_note|New note|Жаңа жазба|Новая заметка
search|Search|Іздеу|Поиск
start|Start|Бастау|Начать
stop|Stop|Тоқтату|Остановить
pause|Pause|Үзіліс|Пауза
resume|Resume|Жалғастыру|Продолжить
stopwatch|Stopwatch|Секундомер|Секундомер
countdown|Countdown|Кері санау|Обратный отсчёт
pomodoro|Pomodoro|Помодоро|Помодоро
work|Focus|Жұмыс|Работа
break_time|Break|Демалыс|Перерыв
no_sessions|No agent sessions yet. Install hooks in Settings.|Әзірге агент сессиясы жоқ. Баптаулардан hook орнатыңыз.|Сессий пока нет. Установите хуки в настройках.
read_step|Read|Оқу|Чтение
edit_step|Edit|Өзгерту|Правка
test_step|Test|Тексеру|Тесты
done_step|Done|Аяқталды|Готово
open_folder|Open folder|Папканы ашу|Открыть папку
jump_terminal|Jump to terminal|Терминалға өту|Перейти в терминал
weekly_recap|Last week|Өткен апта|Прошлая неделя
sessions|Sessions|Сессиялар|Сессии
commands|Commands|Командалар|Команды
files|Files|Файлдар|Файлы
lines|Lines|Жолдар|Строки
elapsed|Elapsed|Өткен уақыт|Прошло
no_media|No media session is playing.|Ойналып тұрған медиа жоқ.|Нет активного медиаплеера.
enable_music|Enable Windows media integration|Windows медиа басқаруын қосу|Включить управление медиа Windows
enable_clipboard|Enable local clipboard history|Жергілікті буфер тарихын қосу|Включить локальную историю буфера
clipboard_hint|Opt-in. Last 50 items stay on this computer. Excluded/password-manager items are skipped.|Өз еркіңізбен. Соңғы 50 жазба осы компьютерде сақталады. Қорғалған жазбалар өткізіледі.|По желанию. Последние 50 записей остаются на компьютере. Защищённые записи пропускаются.
pin|Pin|Бекіту|Закрепить
copy|Copy|Көшіру|Копировать
summarize|Summarize|Қорытындылау|Суммировать
translate|Translate|Аудару|Перевести
fix_text|Fix text|Мәтінді түзету|Исправить текст
clear_all|Clear all|Барлығын тазалау|Очистить всё
attach_confirm|Ask about this file? It will be sent only with your next message.|Осы файл туралы сұрайсыз ба? Келесі сұрағыңызбен ғана жіберіледі.|Спросить об этом файле? Он отправится только со следующим сообщением.
attached_files|Attached files|Тіркелген файлдар|Прикреплённые файлы
permission_timeout|No answer: the request returns to the terminal.|Жауап болмаса, сұрау терминалда қалады.|Без ответа запрос вернётся в терминал.
always_confirm|Confirm the exact persistent rule below.|Төмендегі тұрақты ережені растаңыз.|Подтвердите точное постоянное правило ниже.
hooks|Claude Code hooks|Claude Code hook|Хуки Claude Code
install_hooks|Preview hook installation|Hook орнатуды қарау|Предпросмотр установки хуков
uninstall_hooks|Preview hook removal|Hook жоюды қарау|Предпросмотр удаления хуков
apply_diff|Confirm and apply this diff|Өзгерісті растап қолдану|Подтвердить и применить изменения
hooks_applied|Hooks updated. Start a new Claude Code session.|Hook жаңартылды. Жаңа Claude Code сессиясын бастаңыз.|Хуки обновлены. Начните новую сессию Claude Code.
hooks_conflict|Settings changed since preview. Preview the diff again.|Баптаулар өзгерді. Айырманы қайта қараңыз.|Настройки изменились. Обновите предпросмотр.
demo_hint|Demo mode. Choose local AI or add your API key in Settings.|Демо режим. Жергілікті AI таңдаңыз немесе баптауларға API кілтін қосыңыз.|Демо. Выберите локальный AI или добавьте API-ключ в настройках.
api_endpoint|API endpoint|API мекенжайы|Адрес API
enable_voice|Enable microphone features (off by default)|Микрофонды қосу (әдепкіде өшірулі)|Включить микрофон (по умолчанию выключен)
dictation|Flow dictation|Дауыспен теру|Голосовой ввод
dictation_hint|Hold Right Ctrl to dictate. Review before inserting into the selected window.|Оң Ctrl пернесін ұстап сөйлеңіз. Таңдалған терезеге енгізер алдында тексеріңіз.|Удерживайте правый Ctrl. Проверьте текст перед вставкой в выбранное окно.
notetaker|Meeting notes|Жиналыс жазбасы|Заметки встречи
recording_notice|Tell participants before recording. Audio stays local; transcript goes to your selected AI only when you request a summary.|Жазбас бұрын қатысушыларға ескертіңіз. Дыбыс жергілікті қалады; мәтін AI-ға өзіңіз қорытынды сұрағанда беріледі.|Предупредите участников. Аудио остаётся локально; текст передаётся выбранному AI только по запросу на резюме.
record|Record microphone|Микрофонды жазу|Записать микрофон
record_system|Record mic + system audio|Микрофон мен жүйе дыбысын жазу|Записать микрофон и звук системы
recording|Recording|Жазылып жатыр|Идёт запись
review_insert|Insert reviewed text|Тексерілген мәтінді енгізу|Вставить проверенный текст
unavailable|Unavailable on this device or dependency missing.|Бұл құрылғыда қолжетімсіз немесе тәуелділік орнатылмаған.|Недоступно на устройстве или не установлена зависимость.
check_updates|Check signed updates|Қолтаңбалы жаңартуды тексеру|Проверить подписанные обновления
updates_unconfigured|No signed release source is configured for this development build.|Бұл әзірлеу нұсқасына қолтаңбалы жаңарту көзі берілмеген.|Для этой сборки не настроен источник подписанных обновлений.
open_data|Open data folder|Деректер папкасын ашу|Открыть папку данных
agent_monitor|Agent monitor|Агент мониторы|Монитор агента
volume|Volume|Дыбыс|Громкость
mute|Mute|Дыбысты өшіру|Выключить звук
question|Question|Сұрақ|Вопрос
answer|Answer|Жауап|Ответ
no_history|No activity yet.|Әзірге әрекет жоқ.|Пока нет активности.
permission_expired|Request expired; answer in the terminal.|Уақыт аяқталды; терминалда жауап беріңіз.|Время истекло; ответьте в терминале.
clipboard_shared|This selected item will be included in your next AI message.|Таңдалған жазба келесі AI сұрауына қосылады.|Выбранная запись добавится в следующий запрос AI.
model_download|Download the offline voice model|Жергілікті дауыс моделін жүктеу|Загрузить офлайн-модель речи
download_progress|Downloading voice model…|Дауыс моделі жүктелуде…|Загрузка модели речи…
download_ready|Voice model is ready.|Дауыс моделі дайын.|Модель речи готова.
about_island|Do AI Island 0.8.0 · original QML interface · no telemetry. Licenses: THIRD_PARTY_NOTICES.md beside DoAI.exe.|Do AI Island 0.8.0 · төл QML интерфейсі · телеметрия жоқ. Лицензиялар: DoAI.exe жанындағы THIRD_PARTY_NOTICES.md.|Do AI Island 0.8.0 · оригинальный QML интерфейс · без телеметрии. Лицензии: THIRD_PARTY_NOTICES.md рядом с DoAI.exe.
hook_status|Relay status|Relay күйі|Состояние ретранслятора
safe_mode|Unavailable critical actions stay disabled in the island.|Қауіпті файл және жүйе әрекеттері аралда өшірулі.|Критические файловые и системные действия в острове отключены.
stop_recording|Stop and transcribe|Тоқтатып, мәтінге айналдыру|Остановить и распознать
summary_save|Summarize and save|Қорытындылап сақтау|Суммировать и сохранить
back|Back|Артқа|Назад
action_web_search|Search the web for {query}|Интернеттен іздеу: {query}|Поиск в интернете: {query}
local_model|Local chat model|Жергілікті чат моделі|Локальная модель чата
island_onboarding_hint|Choose a name and language. Demo works without a key; select Ollama in Settings for free local AI.|Аты мен тілін таңдаңыз. Demo кілтсіз жұмыс істейді; тегін жергілікті AI үшін баптаулардан Ollama таңдаңыз.|Выберите имя и язык. Demo работает без ключа; для бесплатного локального AI выберите Ollama в настройках.
mascot_color|Mascot color (#RRGGBB)|Кейіпкер түсі (#RRGGBB)|Цвет персонажа (#RRGGBB)
auto_peek|Show approvals automatically|Рұқсат сұрауларын автоматты көрсету|Автоматически показывать запросы
hook_timeout|Timeout (seconds)|Күту уақыты (секунд)|Тайм-аут (секунды)
open_data|Open data folder|Деректер папкасы|Папка данных
check_updates|Check updates|Жаңартуды тексеру|Проверить обновления
updates_unconfigured|No verified release source is configured. Use the locally built version.|Расталған жаңарту көзі орнатылмаған. Жергілікті нұсқаны қолданыңыз.|Источник проверенных обновлений не настроен. Используйте локальную сборку.
vision_model|Local vision model|Жергілікті vision моделі|Локальная vision-модель
'''
root = Path(__file__).resolve().parents[1] / 'doai' / 'i18n'
for index, language in enumerate(('en', 'kk', 'ru'), 1):
    path = root / (language + '.json')
    catalog = json.loads(path.read_text(encoding='utf-8'))
    for row in ROWS.strip().splitlines():
        parts = row.split('|')
        catalog[parts[0]] = parts[index]
    path.write_text(json.dumps(catalog, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
