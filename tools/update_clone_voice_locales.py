import json
from pathlib import Path

TEXT={
'kk':{
'speak_answers':'Жауапты дауыстап оқу','voice_system':'Windows дауысы','voice_cloned':'Менің дауысым','voice_choose_sample':'Дауыс үлгісін таңдау','voice_test':'Сынап тыңдау','voice_reset':'Windows дауысына қайту',
'voice_clone_hint':'Бір адамның музыкасыз, анық сөйлеген 5–30 секундтық жазбасын таңдаңыз. Үлгі компьютерде сақталады.',
'voice_clone_preview':'Сәлем! Мен сіздің көмекшіңізбін. Қалай көмектесейін?',
'voice_clone_ready':'Дауыс дайын','voice_clone_preparing':'Дауыс дайындалып жатыр…','voice_clone_playing':'Сөйлеп тұрмын…',
'voice_clone_missing':'Дауыс моделі табылмады. voice-runtime папкасын DoAI.exe жанында сақтаңыз.',
'voice_clone_no_sample':'Алдымен дауыс үлгісін таңдаңыз.','voice_clone_sample_error':'Аудионы оқу мүмкін болмады. WAV немесе MP3 файлын таңдаңыз (64 МБ дейін).',
'voice_clone_sample_length':'Кемінде 3 секундтық дауыс жазбасы қажет.','voice_clone_sample_silent':'Жазба тым тыныш. Дауысы анық естілетін файлды таңдаңыз.',
'voice_clone_error':'Дауыс жасалмады. Қайта сынаңыз немесе Windows дауысын таңдаңыз.','voice_clone_timeout':'Дауыс дайындау тым ұзаққа созылды. Қайта сынаңыз.',
'voice_clone_language':'Бұл тілге дауыс моделі жоқ.','voice_clone_text':'Оқылатын мәтін табылмады.'},
'ru':{
'speak_answers':'Читать ответы вслух','voice_system':'Голос Windows','voice_cloned':'Мой голос','voice_choose_sample':'Выбрать образец голоса','voice_test':'Прослушать пример','voice_reset':'Вернуть голос Windows',
'voice_clone_hint':'Выберите 5–30 секунд чёткой речи одного человека без музыки. Образец хранится на компьютере.',
'voice_clone_preview':'Привет! Я ваш помощник. Чем могу помочь?',
'voice_clone_ready':'Голос готов','voice_clone_preparing':'Подготавливаю голос…','voice_clone_playing':'Говорю…',
'voice_clone_missing':'Модель голоса не найдена. Сохраните папку voice-runtime рядом с DoAI.exe.',
'voice_clone_no_sample':'Сначала выберите образец голоса.','voice_clone_sample_error':'Не удалось прочитать аудио. Выберите WAV или MP3 (до 64 МБ).',
'voice_clone_sample_length':'Нужна запись голоса длиной не менее 3 секунд.','voice_clone_sample_silent':'Запись слишком тихая. Выберите файл с чётко слышимой речью.',
'voice_clone_error':'Не удалось создать голос. Повторите или выберите голос Windows.','voice_clone_timeout':'Подготовка голоса заняла слишком много времени. Повторите попытку.',
'voice_clone_language':'Для этого языка нет модели голоса.','voice_clone_text':'Нет текста для чтения.'},
'en':{
'speak_answers':'Read answers aloud','voice_system':'Windows voice','voice_cloned':'My voice','voice_choose_sample':'Choose a voice sample','voice_test':'Listen to a preview','voice_reset':'Restore Windows voice',
'voice_clone_hint':'Choose 5–30 seconds of one person speaking clearly without music. The sample stays on this computer.',
'voice_clone_preview':'Hello! I am your assistant. How can I help?',
'voice_clone_ready':'Voice ready','voice_clone_preparing':'Preparing speech…','voice_clone_playing':'Speaking…',
'voice_clone_missing':'Voice model missing. Keep the voice-runtime folder beside DoAI.exe.',
'voice_clone_no_sample':'Choose a voice sample first.','voice_clone_sample_error':'Could not read the audio. Choose a WAV or MP3 file (up to 64 MB).',
'voice_clone_sample_length':'The voice recording must be at least 3 seconds long.','voice_clone_sample_silent':'The recording is too quiet. Choose clearly audible speech.',
'voice_clone_error':'Could not generate speech. Try again or select the Windows voice.','voice_clone_timeout':'Preparing speech took too long. Please try again.',
'voice_clone_language':'No voice model for this language.','voice_clone_text':'No readable text found.'}
}
for language,strings in TEXT.items():
    path=Path(__file__).resolve().parents[1]/'doai/i18n'/f'{language}.json'
    data=json.loads(path.read_text(encoding='utf-8'));data.update(strings)
    path.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
