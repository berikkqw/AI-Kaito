"""Exact user commands, without an LLM or shell. Unknown phrases go to chat.

Only explicitly requested low-impact operations take this fast path. Other
computer operations use the normal tool dispatcher and its fresh approvals.
"""
import re
import time
from dataclasses import dataclass
from threading import Event
from urllib.parse import urlparse, urlencode
from PySide6.QtCore import QObject, Signal, Slot, QTimer
from .. import platform_win, storage
from ..i18n import tr


@dataclass(frozen=True)
class Command:
    kind: str
    value: str = ''


SITES = {'youtube':'https://www.youtube.com/', 'ютуб':'https://www.youtube.com/',
         'ютубты':'https://www.youtube.com/', 'ютьюб':'https://www.youtube.com/',
         'ютюб':'https://www.youtube.com/', 'you tube':'https://www.youtube.com/',
         'google':'https://www.google.com/', 'гугл':'https://www.google.com/',
         'spotify':'https://open.spotify.com/', 'спотифай':'https://open.spotify.com/',
         'гитхаб':'https://github.com/', 'гит хаб':'https://github.com/', 'гитхабты':'https://github.com/', 'джимейл':'https://mail.google.com/', 'gmail':'https://mail.google.com/', 'github':'https://github.com/',
         'браузер':'https://www.google.com/', 'browser':'https://www.google.com/'}
APPS = {'блокнот':'notepad', 'notepad':'notepad', 'калькулятор':'calculator',
        'блокнотты':'notepad', 'калькуляторды':'calculator',
        'calculator':'calculator', 'calc':'calculator', 'проводник':'explorer',
        'explorer':'explorer', 'файлдар':'explorer', 'paint':'paint', 'пейнт':'paint',
        'chrome':'chrome', 'google chrome':'chrome', 'гугл хром':'chrome', 'google хром':'chrome', 'хром':'chrome', 'edge':'edge', 'word':'word', 'ворд':'word',
        'терминал':'terminal','terminal':'terminal','майнкрафт':'minecraft','minecraft':'minecraft','excel':'excel', 'эксель':'excel', 'ви эс код':'vscode','вижуал студио код':'vscode','вс код':'vscode','вордты':'word','эксельді':'excel','хромды':'chrome','эдж':'edge','пэйнт':'paint','vscode':'vscode', 'vs code':'vscode'}

_KK_NUMBERS=dict(zip(('нөл','бір','екі','үш','төрт','бес','алты','жеті','сегіз','тоғыз','он','жиырма','отыз','қырық','елу','алпыс','жетпіс','сексен','тоқсан','жүз'),
                     (0,1,2,3,4,5,6,7,8,9,10,20,30,40,50,60,70,80,90,100)))


def spoken_numbers(text):
    # Only numbers next to a unit are rewritten, never song titles or URLs.
    def number(match):
        words=match[1].split();values=[_KK_NUMBERS[w] for w in words]
        if len(values)==1:return str(values[0])
        if len(values)==2 and 10<=values[0]<=90 and values[0]%10==0 and 1<=values[1]<=9:return str(sum(values))
        return match[1]
    words='|'.join(_KK_NUMBERS)
    return re.sub(r'\b((?:'+words+r')(?: (?:'+words+r'))*)(?= (?:минут|секунд|пайыз))',number,text)


def web_url(value):
    value=value.strip()
    if re.search(r'[\s<>"\\\x00-\x1f]',value):return None
    url=value if '://' in value else 'https://'+value
    try:
        parsed=urlparse(url);host=parsed.hostname or ''
        if parsed.scheme not in ('https','http') or parsed.username or parsed.password:return None
        if not re.fullmatch(r'[a-zA-Z0-9-]+(?:\.[a-zA-Z0-9-]+)+',host):return None
        if parsed.port is not None and not 1<=parsed.port<=65535:return None
    except ValueError:return None
    return url


def parse_sequence(text):
    """Validate the whole sequence before executing any recognized step."""
    from .voice_text import has_negation
    if has_negation(text):
        return None
    # Keep commas within a single ASR command (e.g. "Ютуб, аш").
    parts = re.split(r'\s*;\s*|(?:,?\s+)(?:и затем|and then|содан кейін|одан кейін|және|сосын|затем|потом|then|and|и)[,]?\s+', str(text), flags=re.I)
    if len(parts) > 12:
        return None
    def resolve(parts):
        steps = []
        for part in parts:
            if steps and steps[-1].kind == 'create_named_folder' and part.strip(' .!?').casefold() in (
                'оның ішіне файлдарды жина', 'ішіне файлдарды жина', 'собери туда файлы',
                'собери в неё файлы', 'собери в нее файлы', 'collect files there',
            ):
                step = Command('collect_named_folder', steps[-1].value)
            else:
                step = parse_command(part)
            if step is None:
                return None
            # A search after an explicitly opened search service belongs there.
            # Never type into an arbitrary currently focused window.
            if steps and step.kind == 'website' and step.value.startswith('https://www.google.com/search?'):
                previous = steps[-1]
                if previous.kind == 'website' and previous.value == SITES['youtube']:
                    step = Command('website', step.value.replace('https://www.google.com/search?q=', 'https://www.youtube.com/results?search_query=', 1))
            steps.append(step)
        return steps

    if len(parts) > 1:
        return resolve(parts)
    comma_parts = str(text).split(',')
    if 2 <= len(comma_parts) <= 12:
        steps = resolve(comma_parts)
        if steps:
            return steps
    single = parse_command(text)
    return [single] if single else None


def parse_command(text):
    text=re.sub(r'\s+',' ',str(text)).strip().strip(' .!?').strip()
    from .voice_text import has_negation
    if has_negation(text):return None
    from .voice_git import parse as parse_git
    git_command=parse_git(text)
    if git_command:return Command('git_'+git_command[0],git_command[1])
    from .voice_files import parse as parse_local_file
    local_file = parse_local_file(text)
    if local_file:return Command(*local_file)
    from .voice_folders import parse_folder
    folder=parse_folder(text)
    if folder:return Command(*folder)
    if text.casefold() in ('любимые треки','включи любимые треки','любимые треки қой','сүйікті әндерді қой','play liked songs'):
        return Command('spotify','@liked')
    if text.casefold() in ('спотифай аш','spotify аш','открой спотифай','открой spotify','open spotify'):return Command('panel','music')
    spotify=re.fullmatch(r'(?:спотифайдан|spotify) (.+?) (?:қой|қос)',text,re.I) or re.fullmatch(r'(?:play|включи) (.+?) (?:on|в) spotify',text,re.I)
    if spotify:return Command('spotify',spotify[1].strip())
    services={'ватсап':'whatsapp','whatsapp':'whatsapp','телеграм':'telegram','telegram':'telegram','инстаграм':'instagram','instagram':'instagram'}
    for label,service in services.items():
        if re.fullmatch(r'(?:прочитай (?:сообщения|сообщение)(?: из| в)? '+label+r'|read '+label+r' messages|'+label+r'(?:тан|тағы|нан)? (?:келген )?(?:хабарламаларды|хабарламаны|сообщенияны|сообщенияларды) (?:оқы|оқып бер))',text,re.I):return Command('messages',service)
        if text.casefold() in (label+' аш','открой '+label,'open '+label):return Command('panel',service)
    if text.casefold() in ('жұмыс үстелін жина','рабочий столды жина','рабочий столды ретте','убери рабочий стол','organize desktop'):return Command('organize')
    # ASR inserts commas between a site name and its verb. Retain all words.
    text=re.sub(r',\s*',' ',text).strip()
    text=re.sub(r'^(?:please|пожалуйста|өтінемін)[, ]+','',text,flags=re.I)
    text=re.sub(r'[, ]+(?:please|пожалуйста|өтінемін)$','',text,flags=re.I)
    text=re.sub(r'\b(youtube|you tube|ютуб)(?:-?(?:ты|та))?\s+(?:ash|аш)\b',r'YouTube аш',text,flags=re.I)
    lower=text.casefold()
    fused=re.fullmatch(r'(ютуб|youtube|гугл|google)(?:-?(?:ты|т)-?)?аш',lower)
    if fused:return Command('website',SITES[fused[1]])
    # Match the whole utterance; questions, negation and chained instructions
    # are never partially executed by this deterministic path.
    if re.search(r'\b(?:не|not|don.t|ашпа|қоспа|and|then|и|және|сосын)\b|[;\n]',lower):return None
    search = re.fullmatch(r'(?:поискқа|поиска|іздеуге|іздеу жолына|іздеуге арналған жолға) (.+?) (?:деп )?(?:жаз|тер)', text, re.I)
    if not search:
        search = re.fullmatch(r'(?:напиши в поиске|в поиске напиши|введи в поиск|найди в гугле|search for) (.+)', text, re.I)
    if search:
        return Command('website', 'https://www.google.com/search?' + urlencode({'q': search[1].strip()}))
    navigation = re.fullmatch(r'(?:перейди по ссылке|open link|сілтемені аш) (.+)', text, re.I)
    if navigation:
        url = web_url(navigation[1])
        return Command('website', url) if url else None
    opening=re.fullmatch(r'(?:open|открой|открыть|аш) (.+)',text,re.I) or re.fullmatch(r'(.+?) (?:аш|ашшы|ашып бер|ашып берші)',text,re.I)
    if opening:
        target=re.sub(r'^(?:сайт|website|site|приложение|бағдарлама)\s+','',opening[1],flags=re.I).strip()
        key=target.casefold()
        if key in SITES:return Command('website',SITES[key])
        if key in APPS:return Command('application',APPS[key])
        url=web_url(target)
        if url:return Command('website',url)
        return None
    if lower in ('музыка қой','музыка қойшы','музыка қосып бер','музыка қосып берші','музыканы қосып берші','музыка қос','музыка қосшы','ән қос','ән қой','музыканы қос','музыканы қой','включи музыку','поставь музыку','play music','resume music','жалғастыр','продолжи музыку'):
        return Command('music','play')
    if lower in ('музыканы тоқтат','музыка тоқта','музыка тоқтат','әнді тоқтат','останови музыку','выключи музыку','stop music'):
        return Command('music','stop')
    if lower in ('пауза','музыка пауза','pause music','поставь на паузу'):return Command('music','pause')
    if lower in ('ауыстыр','музыканы ауыстыр','әнді ауыстыр','переключи музыку','skip song'):return Command('music','next')
    if lower in ('даусын азайт','дауысын азайт','дыбысын азайт','дыбысты азайт','тише','убавь звук','volume down'):return Command('volume_delta','-10')
    if lower in ('даусын көтер','дыбысты көтер','громче','volume up'):return Command('volume_delta','10')
    if lower in ('келесі ән','следующая песня','следующий трек','next track','next song'):return Command('music','next')
    if lower in ('алдыңғы ән','предыдущий трек','previous track'):return Command('music','previous')
    named=re.fullmatch(r'(?:play|включи песню|поставь песню) (.+)',text,re.I) or re.fullmatch(r'(.+?) (?:әнін|әнді) (?:қой|қос)',text,re.I)
    if named:return Command('track',named[1].strip())
    numeric=spoken_numbers(lower)
    # Both are grammatical short timer requests; retain the recognized number.
    if numeric.startswith('таймер '):numeric=re.sub(r' ғой$',' қой',numeric)
    volume=re.fullmatch(r'(?:volume|set volume to|громкость|звук|дыбыс|дыбысты) (\d{1,3})(?:\s*(?:%|пайыз(?:ға)?|процент(?:ов)?))?(?: (?:қой|қыл|ет|поставь))?',numeric)
    if volume and int(volume[1])<=100:return Command('volume',volume[1])
    if lower in ('дыбысты өшір','выключи звук','mute'):return Command('mute','on')
    if lower in ('дыбысты қос','включи звук','unmute'):return Command('mute','off')
    timer=re.fullmatch(r'(?:timer|таймер)(?: на)? (\d+)\s*(min|minutes?|мин|минут[уы]?|секунд[уы]?|сек|seconds?|с|s)?(?:қа)?(?: (?:қой|қос))?',numeric) or re.fullmatch(r'(\d+)\s*(минут|секунд|min|seconds?)(?:қа)?\s*таймер(?: (?:қой|қос))?',numeric)
    if timer:
        unit=timer[2] or 'min';seconds=int(timer[1])*(1 if unit.startswith(('сек','second')) or unit in ('s','с') else 60)
        if 1<=seconds<=86400:return Command('timer',str(seconds))
    if lower in ('таймерді тоқтат','останови таймер','stop timer'):return Command('timer_stop')
    return None


class CommandService(QObject):
    requested=Signal(object)

    def __init__(self,bridge):
        super().__init__(bridge);self.bridge=bridge;self.requested.connect(self.on_request)

    def execute_sequence(self, steps, cancelled, language):
        answers = []
        for step in steps:
            if cancelled.is_set():
                raise InterruptedError()
            answer = self.execute(step, cancelled, language)
            answers.append(answer)
            if answer in {tr(key, language) for key in ('command_failed', 'command_no_music', 'cancelled')}:
                break
        return '\n'.join(answers)

    def execute(self,command,cancelled,language=None):
        if cancelled is not None and cancelled.is_set():raise InterruptedError()
        from .action_history import record_action
        language=language or self.bridge.config.language
        names={'document':'open_file','website':'open_website','application':'open_application','volume':'set_volume',
               'mute':'mute','timer':'set_timer','timer_stop':'timer_stop','music':'media_control','track':'play_music'}
        keys={'document':'path','website':'url','application':'app_name','volume':'value'}
        name=names.get(command.kind,command.kind)
        args={keys.get(command.kind,'value'):command.value}
        return record_action(name,args,lambda:self._execute(command,cancelled,language),
                             lambda answer:answer not in (tr('command_failed',language),tr('command_no_music',language),tr('cancelled',language)))

    def _execute(self,command,cancelled,language=None):
        cancelled=cancelled if cancelled is not None else Event()
        if cancelled.is_set():raise InterruptedError()
        language=language or self.bridge.config.language
        def say(key,**values):return tr(key,language,**values)
        storage.audit('direct_command',{'kind':command.kind,'value':command.value},{'status':'started'})
        try:
            if command.kind.startswith('git_'):
                from .voice_git import perform
                project=self.bridge.workbench.store.selected() or {}
                answer=perform(command.kind[4:],command.value,project.get('folder'),language,self.bridge.ask,cancelled)
            elif command.kind in ('create_named_folder','collect_named_folder'):
                from .voice_folders import execute_folder
                answer=execute_folder(command,self.bridge,cancelled,language)
            elif command.kind=='website':
                platform_win.open_website(command.value);answer=say('command_opened',target=urlparse(command.value).hostname)
            elif command.kind=='local_folder':
                from .voice_files import open_folder
                open_folder(command.value);answer=say('command_opened',target=command.value)
            elif command.kind=='document':
                from .scenarios import normalize_step
                checked=normalize_step({'kind':'document','value':command.value})
                platform_win.open_file(checked['value']);answer=say('command_opened',target=checked['value'])
            elif command.kind=='application':
                platform_win.open_application(command.value);answer=say('command_opened',target=command.value)
            elif command.kind=='volume_delta':
                current=platform_win.volume_control()['value'];value=max(0,min(100,current+int(command.value)))
                platform_win.volume_control(value);answer=say('command_volume',value=str(round(value)))
            elif command.kind=='volume':
                platform_win.volume_control(float(command.value));answer=say('command_volume',value=command.value)
            elif command.kind=='mute':
                platform_win.volume_control(mute=command.value=='on');answer=say('command_muted' if command.value=='on' else 'command_unmuted')
            elif command.kind in ('music','track','timer','timer_stop','messages','panel','organize','spotify'):
                answer=self.ui_command(command,cancelled,language)
            else:raise ValueError('invalid_command')
            storage.audit('direct_command',{'kind':command.kind},{'status':'completed'})
            return answer
        except InterruptedError:raise
        except Exception:
            storage.audit('direct_command',{'kind':command.kind},{'error':'failed'})
            return say('command_failed')

    def ui_command(self,command,cancelled,language):
        request=dict(command=command,cancelled=cancelled,event=Event(),result=None,language=language)
        self.requested.emit(request)
        deadline=time.monotonic()+30
        while not request['event'].wait(.05):
            if cancelled.is_set():raise InterruptedError()
            if time.monotonic()>deadline:
                request['expired']=True;raise TimeoutError()
        if cancelled.is_set():raise InterruptedError()
        if request.get('error'):raise ValueError('command_failed')
        return request['result']

    @Slot(object)
    def on_request(self,request):
        b=self.bridge;command=request['command'];cancelled=request['cancelled'];language=request['language']
        def complete(text='',error=False):
            request['result']=text;request['error']=error;request['event'].set()
        def say(key,**values):return tr(key,language,**values)
        if cancelled.is_set() or request.get('expired'):complete(error=True);return
        if command.kind in ('timer','timer_stop'):
            if command.kind=='timer':b.timer_service.start('countdown',int(command.value))
            else:b.timer_service.stop()
            b.changed.emit();complete(say('command_timer',seconds=command.value) if command.kind=='timer' else say('command_timer_stopped'));return
        if command.kind=='panel':
            if command.value=='music':b.tab='music';b.page='';b.level=3;b.changed.emit()
            else:b.messengers.open(command.value)
            complete(say('command_opened',target=command.value));return
        if command.kind=='organize':
            b.workbench.action('workspace_open',{});b.workbench.action('workspace_plan',{})
            complete({'kk':'Реттеу жоспарын көрсетемін. Файлдарды көшіру алдында әр қадамды растаңыз.','ru':'Покажу план уборки. Подтвердите каждый шаг перед перемещением файлов.','en':'Opening the organization preview. Review each step before files move.'}[language]);return
        if command.kind=='messages':
            b.messengers.read_aloud(command.value,language,lambda text:complete(text));return
        explicit_spotify=command.kind=='spotify'
        if explicit_spotify:
            if not b.spotify.data['connected']:
                b.tab='music';b.page='';b.level=3;b.changed.emit();complete({'kk':'Spotify бұл нұсқада қосылмаған. Музыка бөліміне аудио файл қосыңыз.','ru':'Spotify в этой версии не подключён. Добавьте аудиофайл в разделе музыки.','en':'Spotify is not connected in this version. Add an audio file in Music.'}[language],error=True);return
            command=Command('music','play') if command.value.casefold() in ('музыка','music','музыку') else Command('track',command.value)
        if command.kind in ('music','track') and (explicit_spotify or getattr(b.config,'music_source','local')=='spotify') and hasattr(b,'spotify') and b.spotify.data['connected']:
            hub=b.spotify
            def work():
                if cancelled.is_set():raise InterruptedError()
                if command.kind=='track':
                    if explicit_spotify and command.value=='@liked':return hub.client.play_liked(hub.data['device'])
                    tracks=hub.client.search(command.value)
                    if not tracks:raise ValueError('command_no_music')
                    hub.client.play(tracks[0]['uri'],hub.data['device']);return tracks[0]['title']
                action=command.value
                if action=='play':hub.client.play(device=hub.data['device'])
                else:
                    from urllib.parse import urlencode
                    if not hub.data['device']:raise ValueError('device_not_ready')
                    endpoint='pause' if action in ('pause','stop') else action
                    hub.client.api('/me/player/'+endpoint+'?'+urlencode({'device_id':hub.data['device']}),{},'POST' if action in ('next','previous') else 'PUT')
                return ''
            hub.job(work,lambda title:complete(say('command_music_changed') if not title else say('command_music_playing',title=title))) or complete(error=True)
            # Complete failures as well; the hub retains a useful connection error.
            timer=QTimer(self);timer.setInterval(100)
            def check_spotify():
                if request['event'].is_set():timer.stop();timer.deleteLater()
                elif not hub.data['busy']:complete(error=True);timer.stop();timer.deleteLater()
            timer.timeout.connect(check_spotify);timer.start();return
        if command.kind=='music' and not b.music_player.state.get('playing') and b.media.get('session'):
            source=b.media.get('source','current')
            action='pause' if command.value=='stop' else command.value
            b.run_job(lambda:platform_win.media_control(action,source) if not cancelled.is_set() else {},lambda r:complete(say('command_music_changed') if r.get('session') else say('command_no_music')),'command_failed',lambda _:complete(error=True));return
        player=b.music_player
        if command.kind=='track':
            rows=b.music_rows
            matches=[r for r in rows if command.value.casefold() in r['title'].casefold()]
            if not matches:
                # Search is honest: it does not claim that a streamed song played.
                url='https://music.youtube.com/search?'+urlencode({'q':command.value})
                def searched(_):complete(say('command_music_search',query=command.value))
                b.run_job(lambda:platform_win.open_website(url) if not cancelled.is_set() else None,searched,'command_failed',lambda _:complete(error=True));return
            identifier=matches[0]['id']
        elif command.value in ('pause','stop'):
            if player.player:
                if command.value=='stop':b.music_request+=1;player.command('stop')
                else:player.player.pause()
                complete(say('command_music_paused'));return
            def controlled(value):
                complete(say('command_music_paused') if value.get('session') else say('command_no_music'))
            b.run_job(lambda:platform_win.media_control('pause') if not cancelled.is_set() else {},controlled,'command_failed',lambda _:complete(error=True));return
        elif command.value in ('next','previous'):
            identifier=player.adjacent(1 if command.value=='next' else -1)
            if not identifier:
                b.run_job(lambda:platform_win.media_control(command.value) if not cancelled.is_set() else {},lambda r:complete(say('command_music_changed') if r.get('session') else say('command_no_music')),'command_failed',lambda _:complete(error=True));return
        elif player.row:
            identifier=player.row['id']
            if player.player and not player.resolving:
                player.player.play();identifier=''
        else:
            if not b.music_rows:complete(say('command_no_music'));return
            files=[r for r in b.music_rows if r.get('favorite') or r['kind']=='file']
            identifier=(files[0] if files else b.music_rows[0])['id']
        if identifier:b.play_music(identifier)
        expected=b.music_request
        poll=QTimer(self);poll.setInterval(80);started=time.monotonic()
        def check():
            if request['event'].is_set():poll.stop();poll.deleteLater();return
            if cancelled.is_set() or request.get('expired') or time.monotonic()-started>25:
                if expected==b.music_request:b.music_request+=1;player.command('stop')
                complete(error=True)
            elif expected!=b.music_request or player.state['error']:complete(error=True)
            elif player.state['playing']:complete(say('command_music_playing',title=player.state['title']))
            if request['event'].is_set():poll.stop();poll.deleteLater()
        poll.timeout.connect(check);poll.start();check()


def smoke_test():
    """Packaged wake → command → speech routing; muted native music, no sensors."""
    import json,wave
    from PySide6.QtCore import QUrl
    from PySide6.QtWidgets import QApplication
    from ..island import IslandController
    from ..config import data_dir
    app=QApplication([]);app.setQuitOnLastWindowClosed(False)
    b=IslandController(app,integration=False);b.clock.stop();b.config.name='Kaito'
    b.config.language='en';b.config.voice_enabled=True;b.config.speak_answers=False
    path=data_dir()/'command-silence.wav'
    with wave.open(str(path),'wb') as f:
        f.setnchannels(1);f.setsampwidth(2);f.setframerate(16000);f.writeframes(b'\0\0'*16000*8)
    b.music_rows=b.music_library.add([QUrl.fromLocalFile(str(path)).toString()])
    b.music_player.ensure_player();b.music_player.output.setMuted(True)
    calls=[];spoken=[];result={};stage=[0];original=platform_win.open_website
    platform_win.open_website=lambda url:calls.append(url) or 'opened'
    def say(text,finished=None,fast=False,language=None):
        spoken.append(text)
        if finished:QTimer.singleShot(0,lambda:finished(True))
        if not fast and stage[0]==0:
            stage[0]=1
            def music_done(answer):
                result['music_played']=b.music_player.state['playing'] and 'command-silence' in answer
                b.run_job(lambda:b.command_service.execute(Command('music','stop'),Event()),stopped)
            b.run_job(lambda:b.command_service.execute(Command('music','play'),Event()),music_done)
    def stopped(_):
        result.update(single_ack=sum(value in ('Тыңдап тұрмын.','Слушаю вас.','I’m listening.') for value in spoken)==1,spoken_reply=len(spoken)==2,
                      opened_once=calls==['https://www.youtube.com/'],music_stopped=not b.music_player.state['playing'],muted=True)
        b.shutdown()
    b.speak=say
    QTimer.singleShot(0,lambda:b.wake_detected('open YouTube'))
    QTimer.singleShot(30000,b.shutdown)
    try:app.exec()
    finally:platform_win.open_website=original
    result['passed']=all(result.get(key) for key in ('single_ack','spoken_reply','opened_once','music_played','music_stopped','muted'))
    (data_dir()/'commands-smoke.json').write_text(json.dumps(result),encoding='utf-8')
    return 0 if result['passed'] else 2
