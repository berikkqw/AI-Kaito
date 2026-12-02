"""Half-duplex conversation using local transcription and Claude text replies: listen → infer → speak → listen.

Generation tokens prevent cancelled workers or speech callbacks restarting a mic.
Camera frames only enter a fresh local provider and are removed after each turn.
"""
import copy
from threading import Event
from PySide6.QtCore import QObject, Property, Signal, Slot, QTimer
from .agent_chat import ClaudeCLI,AppToolCLI


class Conversation(QObject):
    changed = Signal()

    def __init__(self, bridge, camera):
        super().__init__(bridge)
        self.bridge, self.camera = bridge, camera
        self.active = False; self.pending = False; self.phase = 'call_ready'; self.error = ''
        self.generation = 0; self.cancel = Event(); self.finish_phrase = Event()
        self.history = []; self.silences = 0; self.answer = ''; self.owns_turn = False

    @Property('QVariantMap', notify=changed)
    def state(self):
        return dict(active=self.active, pending=self.pending, phase=self.phase, error=self.error, answer=self.answer)

    def update(self, phase):
        self.phase = phase; self.changed.emit(); self.bridge.changed.emit()

    @Slot()
    def start(self):
        from .. import local_voice
        b = self.bridge
        if self.active or self.pending or b.busy:return
        if not local_voice.available():
            self.error = 'voice_model_missing'; self.changed.emit(); return
        b.stop_speech(); b.wake_cancel.set(); b.wake_paused = True
        self.generation += 1; self.cancel = Event(); self.active = True; self.error = ''; self.silences = 0
        self.owns_turn = True; b.busy = True
        self.listen(self.generation)

    @Slot()
    def stop(self):
        self.active = False; self.generation += 1; self.cancel.set(); self.finish_phrase.set()
        for request in list(self.bridge.requests.values()):
            if request.get('cancelled') is self.cancel:self.bridge.resolve_request(request['id'],False)
        self.camera.stop()
        if self.owns_turn:
            self.bridge.stop_speech()
            if not self.pending:self.release()
            self.bridge.recording = False; self.bridge.mood = 'idle'
        self.update('call_ready')

    def release(self):
        if self.owns_turn:self.bridge.busy = False
        self.owns_turn = False

    @Slot()
    def finish(self):
        self.finish_phrase.set()

    def listen(self, generation):
        if not self.active or generation != self.generation:return
        b = self.bridge
        if b.wake_active or getattr(getattr(b,'barge_monitor',None),'mic_busy',False):
            QTimer.singleShot(150, lambda:self.listen(generation)); return
        from .voice import record_and_transcribe
        self.finish_phrase = Event(); stop, cancel = self.finish_phrase, self.cancel
        language = b.recognition_language()
        self.pending = True; b.recording = True; b.mood = 'listening'; self.update('call_listening')
        def done(text):
            self.pending = False; b.recording = False
            if generation != self.generation:
                self.release(); self.changed.emit(); return
            if not text.strip():
                self.silences += 1
                if self.silences >= 3:self.fail('call_silence', generation)
                else:QTimer.singleShot(250, lambda:self.listen(generation))
                return
            self.silences = 0; self.ask(text, generation)
        b.run_job(lambda:record_and_transcribe(language, stop, cancel, auto_stop=True), done,
                  'voice_error', lambda key:self.failed_job(key, generation))

    def failed_job(self, key, generation):
        self.pending = False
        if generation != self.generation:
            self.release(); self.changed.emit(); return
        self.fail(key, generation)

    def fail(self, key, generation):
        if generation != self.generation:return
        self.stop(); self.error = key; self.changed.emit()

    @Slot(str)
    def askFrame(self, text):
        if self.pending or self.active or self.bridge.busy:return
        if not self.camera.requested:
            self.error = 'camera_wait'; self.changed.emit(); return
        self.generation += 1; self.cancel = Event(); self.error = ''
        self.ask(text.strip() or self.bridge.text('camera_question'), self.generation)

    def ask(self, text, generation):
        b = self.bridge
        from .voice_commands import parse_sequence
        from ..permissions import PermissionManager
        from ..tools.dispatcher import ToolDispatcher
        # Use the same exact, whole-utterance fast path as wake-name chat.
        # A second unknown/negated step must not execute the first step alone.
        commands=parse_sequence(text)
        spoken_turn=self.active
        language=b.recognition_language() if spoken_turn else b.config.language
        if self.camera.requested and commands is None:
            self.fail('ollama_removed',generation);return
        attachments = []
        # Transcription stays local; text replies use the selected Claude account.
        config=copy.deepcopy(b.effective_config('claude_cli') if hasattr(b,'effective_config') else b.config)
        config.provider='claude_cli';config.active_agent='claude_cli';config.language=language
        provider = AppToolCLI(ClaudeCLI(config),config); provider.tools = {} if attachments else b.tools
        provider.history = copy.deepcopy(self.history[-8:])
        # Voice calls previously used the UI language and the ordinary chat
        # prompt, even when recognition was explicitly set to Kazakh/Russian.
        provider.voice_reply = spoken_turn
        provider.keep_alive = '10m' if spoken_turn and not attachments else '2m'
        answer_row = dict(role='assistant', text='')
        b.messages.extend([dict(role='user', text=text), answer_row]); b.messages = b.messages[-100:]
        self.owns_turn = True; self.pending = True; b.busy = True; b.mood = 'thinking'; self.update('call_thinking')
        cancel = self.cancel
        manager=PermissionManager(config,lambda description,args,remember:b.ask(description,args,remember,cancel),cancel)
        dispatcher=ToolDispatcher(manager,lambda _:None,provider.tools)
        def work():
            try:
                if commands is not None:
                    answer=b.command_service.execute_sequence(commands,cancel,language)
                    provider.history.extend([dict(role='user',content=text),dict(role='assistant',content=answer)])
                    return answer,''
                answer = provider.reply(text, attachments, dispatcher, cancel)
                return answer, getattr(provider,'last_error_type','')
            finally:
                attachments.clear()
                for row in provider.history:row.pop('images', None)
        def done(result):
            self.pending = False
            if generation != self.generation:
                answer_row['text'] = b.text('cancelled'); self.release(); self.changed.emit(); return
            answer, error = result; answer_row['text'] = answer; self.answer = answer
            if error:self.fail(error, generation); return
            self.history = provider.history[-8:]
            if self.active or b.config.speak_answers:
                self.update('call_speaking')
                def spoken(success):
                    if generation != self.generation:return
                    if not success:self.fail('voice_error', generation); return
                    if self.active:QTimer.singleShot(300, lambda:self.listen(generation))
                    else:self.release(); self.update('call_ready')
                b.speak(answer, spoken, language=language)
            else:self.release(); b.mood = 'idle'; self.update('call_ready')
        b.run_job(work, done, 'local_error', lambda key:self.failed_job(key, generation))
