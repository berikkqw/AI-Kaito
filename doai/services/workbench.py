"""UI orchestration for projects, comparison and reviewed desktop organization."""
from threading import Event
from .project_hub import ProjectStore,organize_plan,execute_plan
from .. import platform_win

class Workbench:
    def __init__(self,b):self.b=b;self.store=ProjectStore();self.error='';self.result='';self.comparison=[];self.plan=[];self.busy=False
    def snapshot(self):return dict(**self.store.snapshot(),error=self.error,result=self.result,comparison=self.comparison,plan=self.plan,busy=self.busy)
    def action(self,name,data):
        b=self.b
        if name=='workspace_open':b.tab='work';b.page='workspace';b.level=3;b.changed.emit();return
        if name=='workspace_auto':self.store.data['auto']=bool(data.get('enabled'));self.store.save()
        elif name=='workspace_route':
            if data.get('category') in ('code','study','writing','vision'):self.store.data['routes'][data['category']]=str(data.get('agent',''));self.store.save()
        elif name=='workspace_create':
            try:self.store.create(data.get('name',''),data.get('folder',''));self.error=''
            except ValueError:self.error=b.text('invalid_settings')
        elif name=='workspace_select':
            if data.get('id') in {r['id'] for r in self.store.data['projects']}|{''}:self.store.data['current']=data['id'];self.store.save()
        elif name=='workspace_save':self.store.update(data)
        elif name=='workspace_link':self.store.update({'chat':b.chat_store.current})
        elif name=='workspace_chat':
            row=self.store.selected()
            if row and data.get('id') in row['chats']:b.action('chat_select',__import__('json').dumps({'id':data['id']}))
        elif name=='workspace_folder':
            row=self.store.selected()
            if row and row['folder']:platform_win.open_project(row['folder'])
        elif name=='workspace_export':
            from .answer_export import export_answer
            text=next((r['text'] for r in reversed(b.messages) if r['role']=='assistant' and r.get('text')),'')
            if not text:self.error=b.text('no_response')
            else:self.job(lambda:export_answer(text,str(data.get('format','txt'))),lambda p:setattr(self,'result',p))
        elif name=='workspace_compare':self.compare(data)
        elif name=='workspace_plan':self.job(lambda:organize_plan(platform_win.default_folders()[2]),lambda rows:setattr(self,'plan',rows),allow_busy=True)
        elif name=='workspace_execute':
            plan=list(self.plan);cancelled=Event();b.cancelled=cancelled
            def approve(name,args):return b.ask(name+'\n'+'\n'.join(args.values()),args,False,cancelled)[0]
            self.job(lambda:execute_plan(plan,approve,cancelled),lambda rows:self.finished_plan(rows))
        elif name=='workspace_dismiss_plan':self.plan=[]
        b.changed.emit()
    def job(self,work,done,allow_busy=False):
        if self.busy or (self.b.busy and not allow_busy):return
        self.busy=True;self.error='';owns_busy=not self.b.busy
        if owns_busy:self.b.busy=True;self.b.task_phase=self.b.text('working')
        self.b.changed.emit()
        def ready(value):
            self.busy=False
            if owns_busy:self.b.busy=False;self.b.task_phase=''
            done(value);self.b.changed.emit()
        def failed(key):
            self.busy=False;self.error=self.b.text(key)
            if owns_busy:self.b.busy=False;self.b.task_phase=''
            self.b.changed.emit()
        self.b.run_job(work,ready,'service_error',failed)
    def finished_plan(self,rows):self.plan=[];self.result=str(len(rows));self.b.page='workspace';self.b.tab='work';self.b.level=3;self.b.refresh_history()
    def compare(self,data):
        if self.busy or self.b.busy:return
        b=self.b;ids=list(dict.fromkeys([str(data.get('first','')),str(data.get('second',''))]));prompt=str(data.get('prompt','')).strip()[:12000]
        allowed={r['id'] for r in b.agent_cards() if r['kind'] not in ('setup','launcher')}
        if len(ids)!=2 or not set(ids)<=allowed or not prompt:return
        detail=' / '.join(b.agent_name(i) for i in ids)+'\n'+prompt+'\n'+{'kk':'Екі агентке жіберіледі, екеуінің де лимитін жұмсайды.','ru':'Отправка двум агентам расходует оба лимита.','en':'Sends to both agents and uses both quotas.'}[b.config.language]
        def confirmed():
            b.page="workspace";b.tab="work";b.level=3
            cancelled=Event();b.cancelled=cancelled
            def work():
                rows=[]
                for identifier in ids:
                    if cancelled.is_set():break
                    cfg=b.effective_config(identifier);cfg.share_personal_context=False
                    provider=b.readonly_provider(config=cfg)
                    try:
                        from .agent_router import checked
                        answer=checked(provider,lambda:provider.reply(prompt,[],lambda *_:{'error':'read_only'},cancelled))
                        rows.append(dict(agent=b.agent_name(identifier),answer=answer,error=False))
                    except Exception:rows.append(dict(agent=b.agent_name(identifier),answer=b.text('agent_connection_error'),error=True))
                return rows
            self.job(work,lambda rows:setattr(self,'comparison',rows))
        b.confirm(detail,confirmed)

def smoke_test():
    import json,time
    from pathlib import Path
    from PySide6.QtCore import QUrl,Qt
    from PySide6.QtWidgets import QApplication
    from PySide6.QtQml import QQmlApplicationEngine
    from PySide6.QtWebEngineCore import QWebEnginePage
    from ..config import data_dir
    from ..island import IslandController
    from .answer_export import export_answer
    from docx import Document
    from openpyxl import load_workbook
    from pptx import Presentation
    from pypdf import PdfReader
    from shiboken6 import delete
    QApplication.setAttribute(Qt.AA_ShareOpenGLContexts)
    app=QApplication([]);app.setQuitOnLastWindowClosed(False)
    from PySide6.QtQuickControls2 import QQuickStyle
    QQuickStyle.setStyle("Basic")
    b=IslandController(app,integration=False);b.clock.stop();b.pool.waitForDone(5000);b.config.name='Test';b.config.reduce_motion=True;b.pinned=True;b.level=3;b.page='workspace'
    engine=QQmlApplicationEngine();warnings=[];engine.warnings.connect(lambda rows:warnings.extend(r.toString() for r in rows));engine.rootContext().setContextProperty('B',b)
    engine.load(QUrl.fromLocalFile(str(Path(__file__).resolve().parents[1]/'qml/Island.qml')))
    def settle():
        deadline=time.monotonic()+0.5
        while time.monotonic()<deadline:app.processEvents();time.sleep(.01)
    result={'loaded':bool(engine.rootObjects()),'account_access':False}
    try:
        assert engine.rootObjects();window=engine.rootObjects()[0];b.bind(window);b.changed.emit();settle()
        b.page='';b.tab='music';b.changed.emit();settle()
        text='Қазақша · English · Русский'
        root=data_dir()/'exports-test'
        assert Document(export_answer(text,'docx',root)).paragraphs[0].text==text
        assert load_workbook(export_answer(text,'xlsx',root)).active['A1'].value==text
        assert len(Presentation(export_answer(text,'pptx',root)).slides)==1
        assert len(PdfReader(export_answer(text,'pdf',root)).pages)>0
        result.update(exports=True,webengine_import=True,warnings=warnings,passed=not warnings)
    finally:
        b.spotify.close();b.cancelled.set();b.pool.waitForDone(5000)
        for window in engine.rootObjects():window.hide()
        delete(engine)
        (data_dir()/'workspace-smoke.json').write_text(json.dumps(result,ensure_ascii=False),encoding='utf-8')
    return 0 if result.get('passed') else 2
