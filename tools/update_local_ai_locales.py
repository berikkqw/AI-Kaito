import json
from pathlib import Path
values = {
'en': {
'provider':'AI engine', 'provider_ollama':'Local AI · free (Ollama)', 'provider_anthropic':'Claude API · paid', 'provider_demo':'Demo',
'local_hint':'Runs on this computer. No API key or paid requests. Ollama starts automatically. The selected Qwen3 model supports text and tools; images need a vision model.',
'local_check':'Check local AI', 'local_checking':'Checking Ollama and the model…', 'local_ready':'Ready: {model}. Local mode, no API charges.',
'local_not_installed':'Install Ollama from ollama.com, then run: ollama pull qwen3:4b. No API key is needed.',
'local_unavailable':'Ollama could not start. Open Ollama and try again.',
'local_model_missing':'This model is not installed. Choose qwen3:4b-local in Settings, or download your chosen local model in Ollama.',
'local_cloud_blocked':'Free mode only accepts local models. Choose qwen3:4b-local; cloud models are not used.',
'local_error':'Local AI could not complete the request. Check Ollama, available memory, and the selected model. No paid service was used.',
'local_no_vision':'This local model does not read images. Send text, or select an installed Ollama model with vision support. No cloud service was used.',
'local_no_document':'Local mode accepts text files and supported images. Export PDF content to a text file first.',
'local_destination':'the local AI on this computer',
'screen_consent_local':'Capture this display for local AI analysis? Review your question and press Enter to send the image to Ollama on this computer. A vision model is required. Nothing is saved to disk.',
'onboarding_hint':'Choose a name. Free local AI is selected by default; no API key is required.',
'local_data_hint':'Stored on this computer. AI context access is controlled in Settings. Local mode keeps it on this computer.',
'share_personal_context':'Allow the selected AI to use tasks and personal memory',
'offline_help':'Local commands: /task Buy groceries · /plan · /open notepad. For free AI chat, choose Local AI (Ollama) in Settings.'},
'kk': {
'provider':'AI қозғалтқышы', 'provider_ollama':'Жергілікті AI · тегін (Ollama)', 'provider_anthropic':'Claude API · ақылы', 'provider_demo':'Демо',
'local_hint':'Осы компьютерде жұмыс істейді. API кілті де, сұрауға төлем де қажет емес. Ollama автоматты іске қосылады. Qwen3 мәтін мен құралдарды қолдайды; суретке vision моделі керек.',
'local_check':'Жергілікті AI-ды тексеру', 'local_checking':'Ollama мен модель тексерілуде…', 'local_ready':'Дайын: {model}. Жергілікті режим, API төлемі жоқ.',
'local_not_installed':'ollama.com сайтынан Ollama орнатып, ollama pull qwen3:4b командасын орындаңыз. API кілті қажет емес.',
'local_unavailable':'Ollama іске қосылмады. Ollama қолданбасын ашып, қайта көріңіз.',
'local_model_missing':'Бұл модель орнатылмаған. Баптаулардан qwen3:4b-local таңдаңыз немесе таңдаған жергілікті модельді Ollama арқылы жүктеңіз.',
'local_cloud_blocked':'Тегін режим тек жергілікті модельдерді қабылдайды. qwen3:4b-local таңдаңыз; бұлт модельдері қолданылмайды.',
'local_error':'Жергілікті AI сұрауды аяқтай алмады. Ollama, бос жад және таңдалған модельді тексеріңіз. Ақылы сервис қолданылған жоқ.',
'local_no_vision':'Бұл жергілікті модель суретті оқымайды. Мәтін жіберіңіз немесе Ollama-да орнатылған vision моделін таңдаңыз. Бұлт сервисі қолданылған жоқ.',
'local_no_document':'Жергілікті режим мәтін файлдарын және қолдау бар суреттерді қабылдайды. PDF мәтінін алдымен TXT файлына сақтаңыз.',
'local_destination':'осы компьютердегі жергілікті AI',
'screen_consent_local':'Экранды жергілікті AI үшін түсіру керек пе? Сұрағыңызды қарап, Enter басқанда сурет осы компьютердегі Ollama-ға беріледі. Vision моделі қажет. Дискіге сақталмайды.',
'onboarding_hint':'Ат таңдаңыз. Әдепкі режим — тегін жергілікті AI. API кілті қажет емес.',
'local_data_hint':'Осы компьютерде сақталады. AI-ға жоспар мен жадты қолдану рұқсаты баптауларда басқарылады. Жергілікті режимде деректер компьютерде қалады.',
'share_personal_context':'Таңдалған AI-ға жоспар мен жеке жадты қолдануға рұқсат',
'offline_help':'Жергілікті командалар: /task Азық-түлік алу · /plan · /open notepad. Тегін AI чат үшін баптаулардан Жергілікті AI (Ollama) таңдаңыз.'},
'ru': {
'provider':'Движок AI', 'provider_ollama':'Локальный AI · бесплатно (Ollama)', 'provider_anthropic':'Claude API · платно', 'provider_demo':'Демо',
'local_hint':'Работает на этом компьютере. API-ключ и оплата запросов не нужны. Ollama запускается автоматически. Qwen3 поддерживает текст и инструменты; для изображений нужна vision-модель.',
'local_check':'Проверить локальный AI', 'local_checking':'Проверяем Ollama и модель…', 'local_ready':'Готово: {model}. Локальный режим, без оплаты API.',
'local_not_installed':'Установите Ollama с ollama.com, затем выполните: ollama pull qwen3:4b. API-ключ не нужен.',
'local_unavailable':'Не удалось запустить Ollama. Откройте приложение Ollama и повторите.',
'local_model_missing':'Эта модель не установлена. Выберите qwen3:4b-local в настройках или загрузите выбранную локальную модель через Ollama.',
'local_cloud_blocked':'Бесплатный режим принимает только локальные модели. Выберите qwen3:4b-local; облачные модели не используются.',
'local_error':'Локальный AI не смог завершить запрос. Проверьте Ollama, свободную память и выбранную модель. Платный сервис не использовался.',
'local_no_vision':'Эта локальная модель не читает изображения. Отправьте текст или выберите установленную vision-модель Ollama. Облачный сервис не использовался.',
'local_no_document':'Локальный режим принимает текстовые файлы и поддерживаемые изображения. Сначала экспортируйте текст PDF в TXT.',
'local_destination':'локальным AI на этом компьютере',
'screen_consent_local':'Сделать снимок экрана для локального анализа? Проверьте вопрос и нажмите Enter, чтобы передать изображение Ollama на этом компьютере. Нужна vision-модель. На диск ничего не сохраняется.',
'onboarding_hint':'Выберите имя. Бесплатный локальный AI выбран по умолчанию, API-ключ не нужен.',
'local_data_hint':'Хранится на этом компьютере. Доступ AI к задачам и памяти управляется в настройках. В локальном режиме данные остаются на компьютере.',
'share_personal_context':'Разрешить выбранному AI использовать задачи и личную память',
'offline_help':'Локальные команды: /task Купить продукты · /plan · /open notepad. Для бесплатного чата выберите Локальный AI (Ollama) в настройках.'}}
for lang,patch in values.items():
 p=Path('doai/i18n')/(lang+'.json');data=json.loads(p.read_text(encoding='utf-8'));data.update(patch);data['about_body']=data['about_body'].replace('0.4.0','0.5.0');p.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
for name in ['pyproject.toml','build/version_info.txt']:
 p=Path(name);p.write_text(p.read_text().replace('0.4.0','0.5.0').replace('(0, 4, 0, 0)','(0, 5, 0, 0)'),encoding='utf-8')
p=Path('tests/test_ui.py');s=p.read_text();s=s.replace('def test_demo_roundtrip_and_panel_replacement(window):\n    configure(window)',"def test_demo_roundtrip_and_panel_replacement(window):\n    configure(window)\n    window.config.provider = 'demo'\n    window.rebuild_provider()")
s=s.replace("window.key = 'test-key'", "window.key = 'test-key'\n    window.config.provider = 'anthropic'")
p.write_text(s,encoding='utf-8')
