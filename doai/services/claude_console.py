"""Windowless Claude Code stream with per-request permission controls."""
import json
import os
import subprocess
import uuid
from pathlib import Path
from PySide6.QtCore import QObject,QProcess,QTimer
from .agent_chat import executable
from ..config import data_dir


class ClaudeConsole(QObject):
    def __init__(self,bridge,path=None):
        super().__init__(bridge)
        self.bridge=bridge;self.process=None;self.rows=[];self.pending={}
        self.session='';self.cwd='';self.model='';self.error='';self.busy=False
        self.buffer=b'';self.stderr='';self.prompt='';self.result_seen=False
        self.answer='';self.commands=[];self.auth=False;self.stopped=False
        self.path=Path(path) if path else data_dir()/'claude-console.json'
        self.draft='';self.project='';self.save_error='';self.load_failed=False
        self.save_timer=QTimer(self);self.save_timer.setSingleShot(True);self.save_timer.setInterval(500)
        self.save_timer.timeout.connect(self.save)
        self.notify=QTimer(self);self.notify.setSingleShot(True);self.notify.setInterval(50)
        self.notify.timeout.connect(bridge.changed.emit)
        self.deadline=QTimer(self);self.deadline.setSingleShot(True);self.deadline.setInterval(90000)
        self.deadline.timeout.connect(self.timeout)
        self.load()

    def load(self):
        if not self.path.exists():return
        try:
            data=json.loads(self.path.read_text(encoding='utf-8'))
            if not isinstance(data,dict) or not isinstance(data.get('rows'),list):raise ValueError('Invalid history')
            self.rows=[dict(role=r['role'],text=r['text']) for r in data['rows'] if isinstance(r,dict) and r.get('role') in ('user','assistant','system','tool') and isinstance(r.get('text'),str)]
            for name in ('cwd','model','draft','project'):
                if isinstance(data.get(name),str):setattr(self,name,data[name])
            if data.get('session'):self.session=str(uuid.UUID(data['session']))
            if data.get('busy'):self.rows.append(dict(role='system',text='Previous task was interrupted when Kaito closed. Send a message to continue.'))
        except (OSError,ValueError,TypeError,AttributeError):
            self.load_failed=True;self.save_error='Claude history could not be read; the original file was preserved.'

    def save(self):
        self.save_timer.stop()
        if self.load_failed:return
        try:
            self.path.parent.mkdir(parents=True,exist_ok=True)
            payload=dict(version=1,rows=self.rows,session=self.session,cwd=self.cwd,model=self.model,draft=self.draft,project=self.project,busy=self.busy)
            temporary=self.path.with_suffix('.tmp')
            temporary.write_text(json.dumps(payload,ensure_ascii=False),encoding='utf-8');temporary.replace(self.path)
            self.save_error=''
        except OSError:self.save_error='Claude history could not be saved.'

    def set_draft(self,text,project=None):
        self.draft=str(text)[:16000]
        if project is not None:self.project=str(project)
        if not self.save_timer.isActive():self.save_timer.start()

    def snapshot(self):
        return dict(rows=list(self.rows),busy=self.busy,error=self.error or self.save_error,cwd=self.cwd,draft=self.draft,project=self.project,
                    permissions=[dict(id=k,tool=v.get('tool_name',''),detail=json.dumps(v.get('input',{}),ensure_ascii=False)) for k,v in self.pending.items()],session=self.session)

    def changed(self):
        if not self.notify.isActive():self.notify.start()
        if not self.save_timer.isActive():self.save_timer.start()

    def add(self,role,text):
        if text:self.rows.append(dict(role=role,text=str(text)[-100000:]))
        self.changed()

    def send(self,prompt,model='sonnet',cwd=None):
        if self.busy:return False
        prompt=str(prompt).strip()
        if not prompt:return False
        if len(prompt)>16000 or model not in ('sonnet','opus','haiku'):return False
        try:
            folder=Path(cwd or self.cwd or data_dir()/'agent-chat').resolve()
            if not cwd and not self.cwd:folder.mkdir(parents=True,exist_ok=True)
            if not folder.is_dir():raise ValueError('invalid_settings')
            program=executable('claude')
        except (OSError,ValueError) as e:
            self.error=str(e);self.changed();return False
        if self.cwd!=str(folder):self.session=''
        self.cwd=str(folder);self.model=model;self.prompt=prompt
        self.draft='';self.project=self.cwd
        self.auth=prompt=='/login';self.result_seen=False;self.stopped=False
        self.error='';self.stderr='';self.buffer=b'';self.answer='';self.pending={};self.busy=True
        self.add('user',prompt)
        p=QProcess(self);self.process=p;p.setWorkingDirectory(self.cwd)
        # QProcess captures both channels; it does not create a visible console.
        p.setProcessChannelMode(QProcess.SeparateChannels)
        p.readyReadStandardOutput.connect(lambda:self.read(p))
        p.readyReadStandardError.connect(lambda:self.read_error(p))
        p.errorOccurred.connect(lambda error:self.failed(p,error))
        p.finished.connect(lambda code,status:self.finished(p,code))
        args=['auth','login'] if self.auth else ['-p','--model',model,'--input-format','stream-json','--output-format','stream-json','--verbose','--include-partial-messages','--permission-mode','manual','--permission-prompt-tool','stdio']
        if self.session and not self.auth:args+=['--resume='+self.session]
        p.started.connect(lambda:self.started(p))
        p.start(program,args);self.deadline.start();self.changed();return True

    def started(self,p):
        if p is not self.process:return
        if self.auth:self.deadline.stop();return
        self.write(dict(type='control_request',request_id='initialize',request=dict(subtype='initialize')))

    def write(self,value):
        if self.process:self.process.write((json.dumps(value,ensure_ascii=False)+'\n').encode('utf-8'))

    def read_error(self,p):
        raw=bytes(p.readAllStandardError()).decode('utf-8','replace')
        if p is self.process:
            self.stderr=(self.stderr+raw)[-6000:]
            if self.auth:self.add('system',raw)

    def read(self,p):
        raw=bytes(p.readAllStandardOutput())
        if p is not self.process:return
        if self.auth:self.add('system',raw.decode('utf-8','replace'));return
        self.buffer+=raw
        if len(self.buffer)>8*1024*1024:self.error='Claude output limit exceeded';self.stop();return
        while b'\n' in self.buffer:
            line,self.buffer=self.buffer.split(b'\n',1)
            try:record=json.loads(line)
            except (ValueError,UnicodeError):continue
            if isinstance(record,dict):self.receive(record)

    def receive(self,r):
        kind=r.get('type')
        if kind=='control_response':
            response=r.get('response',{})
            if response.get('request_id')=='initialize':
                if response.get('subtype')=='error':
                    self.error=str(response.get('error','Claude initialization failed'));self.stop();return
                self.deadline.stop();info=response.get('response',{})
                self.commands=info.get('commands',[])
                if self.prompt in ('/skills','/plugin'):
                    text='\n'.join('/'+str(c.get('name',''))+' — '+str(c.get('description','')) for c in self.commands if isinstance(c,dict))
                    self.add('system',text or 'No commands reported by Claude Code.')
                    self.result_seen=True;self.process.closeWriteChannel();return
                self.write(dict(type='user',message=dict(role='user',content=self.prompt),parent_tool_use_id=None,session_id=self.session))
        elif kind=='control_request':
            request=r.get('request',{});key=r.get('request_id')
            if not isinstance(key,str):return
            if request.get('subtype')=='can_use_tool' and isinstance(request.get('input'),dict):
                self.pending[key]=request;self.changed()
                self.bridge.claudeWindowRequested.emit()
            else:self.write(dict(type='control_response',response=dict(subtype='error',request_id=key,error='Unsupported control request')))
        elif kind=='control_cancel_request':
            self.pending.pop(r.get('request_id'),None);self.changed()
        elif kind=='system' and r.get('subtype')=='init':
            sid=r.get('session_id','')
            try:self.session=str(uuid.UUID(sid))
            except (ValueError,TypeError,AttributeError):pass
            self.changed()
        elif kind=='stream_event':
            event=r.get('event',{})
            if event.get('type')=='content_block_delta' and event.get('delta',{}).get('type')=='text_delta':
                text=event['delta'].get('text','')
                if not isinstance(text,str):return
                if not self.answer:self.add('assistant',' ')
                self.answer=(self.answer+text)[-100000:]
                self.rows[-1]['text']=self.answer;self.changed()
        elif kind=='assistant':
            for block in r.get('message',{}).get('content',[]):
                if block.get('type')=='text':
                    text=block.get('text','')
                    if not self.answer:self.add('assistant',text)
                    self.answer=''
                elif block.get('type')=='tool_use':self.add('tool',block.get('name',''))
        elif kind=='result':
            self.deadline.stop();self.result_seen=True;self.pending={}
            if r.get('is_error'):self.error=str(r.get('result') or '\n'.join(r.get('errors',[])) or 'Claude request failed')
            elif r.get('result') and not any(row['role']=='assistant' for row in self.rows[self.turn_start:]):self.add('assistant',r['result'])
            self.process.closeWriteChannel();self.changed()
            process=self.process
            QTimer.singleShot(5000,lambda:process.kill() if self.process is process and process.state()!=QProcess.NotRunning else None)

    @property
    def turn_start(self):
        return next((i for i in range(len(self.rows)-1,-1,-1) if self.rows[i]['role']=='user'),0)

    def permission(self,key,allow):
        request=self.pending.pop(key,None)
        if request is None:return
        result=dict(behavior='allow',updatedInput=request['input']) if allow else dict(behavior='deny',message='The user declined this action.')
        self.write(dict(type='control_response',response=dict(subtype='success',request_id=key,response=result)))
        self.changed()

    def timeout(self):
        self.error='Claude startup timed out';self.stop()

    def stop(self):
        self.deadline.stop();self.pending={};self.stopped=True
        if self.process:
            pid=int(self.process.processId())
            if os.name=='nt' and pid:
                # Only this owned process tree; never other Claude sessions.
                subprocess.Popen([str(Path(os.environ['SystemRoot'])/'System32'/'taskkill.exe'),'/PID',str(pid),'/T','/F'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,creationflags=subprocess.CREATE_NO_WINDOW)
            else:self.process.kill()
        self.changed()

    def failed(self,p,error):
        if p is self.process and error==QProcess.FailedToStart:
            self.error=p.errorString();self.busy=False;self.process=None;self.deadline.stop();p.deleteLater();self.changed()

    def finished(self,p,code):
        if p is not self.process:p.deleteLater();return
        self.read(p);self.read_error(p);self.deadline.stop()
        if not self.result_seen and not self.stopped:
            if self.auth and code==0:self.add('system','Claude login completed.')
            else:self.error=self.stderr or 'Claude exited without a response.'
        elif self.stopped and not self.error:self.add('system','Stopped')
        self.process=None;self.busy=False;self.pending={};p.deleteLater();self.changed()

    def clear(self):
        if self.busy:return
        self.rows=[];self.session='';self.error='';self.changed()

    def shutdown(self):
        self.stop()
        if self.process and not self.process.waitForFinished(1500):self.process.kill();self.process.waitForFinished(500)
        self.save()
