"""Login gate shown before any assistant controller or background service exists."""
from pathlib import Path
from PySide6.QtCore import Qt,QThreadPool,Signal,QRectF,QPropertyAnimation,QEasingCurve
from PySide6.QtGui import QPixmap,QPainter,QColor,QLinearGradient,QPen
from PySide6.QtWidgets import (QDialog,QVBoxLayout,QHBoxLayout,QLabel,QLineEdit,QPushButton,QTabWidget,QWidget,QFileDialog,QScrollArea,QComboBox)
from ..jobs import Job
from .academic_hub import ERRORS
from .academic_reports import smtp_config

STYLE='''QDialog{background:transparent} QWidget{color:#f6f8ff;font-family:"Segoe UI";font-size:13px} QLabel{background:transparent} QLineEdit,QComboBox{background:rgba(255,255,255,12);border:1px solid #414b55;border-radius:11px;padding:7px;color:#f6f8ff;selection-background-color:#477568} QLineEdit:focus{border:1px solid #8ad9bc;background:rgba(138,217,188,14)} QPushButton{background:rgba(255,255,255,15);border:1px solid #46515c;border-radius:11px;padding:8px 12px} QPushButton:hover{background:rgba(138,217,188,35);border-color:#8ad9bc} QPushButton:disabled{color:#777} QPushButton[primary="true"]{background:#9de3c8;color:#15241f;border:0;font-weight:600} QPushButton[primary="true"]:hover{background:#c1f2df} QTabWidget::pane{border:0;background:transparent} QTabBar::tab{color:#aab7c5;background:transparent;padding:9px 12px;border-radius:10px;margin:2px} QTabBar::tab:selected{color:#d8fff0;background:rgba(138,217,188,24)} QScrollArea{border:0;background:transparent} QScrollBar:vertical{background:transparent;width:5px} QScrollBar::handle:vertical{background:#596876;border-radius:2px;min-height:30px} QScrollBar::add-line:vertical,QScrollBar::sub-line:vertical{height:0}'''

class AccountDialog(QDialog):
    profileChanged=Signal()
    logoutRequested=Signal()
    def __init__(self,store,uid=None,parent=None):
        super().__init__(parent);self.store=store;self.uid=uid;self.authenticated_uid=None;self.busy=False;self.jobs=set();self.pool=QThreadPool(self);self.pool.setMaxThreadCount(1)
        self.setWindowFlags(Qt.Dialog|Qt.FramelessWindowHint);self.setAttribute(Qt.WA_TranslucentBackground)
        self.setWindowTitle('Kaito · Профиль' if uid else 'Kaito · Аккаунтқа кіру');self.setMinimumWidth(390);self.resize(430,610 if uid else 550);self.setStyleSheet(STYLE)
        outer=QVBoxLayout(self);outer.setContentsMargins(22,16,22,16);outer.setSpacing(9)
        chrome=QHBoxLayout();chrome.setSpacing(7)
        for color,label,action in [('#ff655e','Жабу',self.reject),('#f5bf4f','Жасыру',self.showMinimized)]:
            control=QPushButton();control.setFixedSize(13,13);control.setToolTip(label);control.setStyleSheet('QPushButton{background:'+color+';border:0;border-radius:6px;padding:0}');control.clicked.connect(action);chrome.addWidget(control)
        chrome.addStretch();brand=QLabel('KAITO');brand.setStyleSheet('color:#a1cdbf;font-size:11px;letter-spacing:2px');chrome.addWidget(brand);outer.addLayout(chrome)
        header=QHBoxLayout();logo=QLabel();logo.setFixedSize(48,48)
        mascot=QPixmap(str(Path(__file__).resolve().parents[1]/'ui/characters/chibi/levi.png'))
        if not mascot.isNull():logo.setPixmap(mascot.copy(0,0,mascot.width()//4,mascot.height()//2).scaled(48,48,Qt.KeepAspectRatio,Qt.SmoothTransformation))
        else:logo.setText('K');logo.setStyleSheet('font-size:30px;color:#9de3c8')
        header.addWidget(logo);titles=QVBoxLayout();titles.setSpacing(2)
        title=QLabel('Қайта қош келдіңіз' if not uid else 'Менің профилім');title.setStyleSheet('font-size:21px;font-weight:600');titles.addWidget(title)
        subtitle=QLabel('Жеке көмекшіңіз әрдайым жаныңызда' if not uid else 'Кайтоны өзіңізге бейімдеңіз');subtitle.setStyleSheet('color:#aab7c5;font-size:11px');titles.addWidget(subtitle);header.addLayout(titles,1);outer.addLayout(header)
        self.tabs=QTabWidget();outer.addWidget(self.tabs,1)
        self.status=QLabel('');self.status.setStyleSheet('color:#a1cdbf;font-size:11px');self.status.setWordWrap(True);self.status.setMinimumHeight(26);outer.addWidget(self.status)
        if uid:
            self.build_profile()
            actions=QHBoxLayout();actions.addWidget(self.profile_save);outer.addLayout(actions)
            self.logout_button=self.button(actions,'Аккаунттан шығу',lambda:(self.logoutRequested.emit(),self.accept()))
        else:self.build_auth()
        self.fade=QPropertyAnimation(self,b'windowOpacity',self);self.fade.setDuration(180);self.fade.setStartValue(0.0);self.fade.setEndValue(1.0);self.fade.setEasingCurve(QEasingCurve.OutCubic)
        self.tabs.currentChanged.connect(self.fit_page);self.fit_page()
    def fit_page(self):
        if self.uid:self.profile_save.setVisible(self.tabs.currentIndex()==0)
        else:self.resize(430,[420,550,590][self.tabs.currentIndex()])
    def paintEvent(self,event):
        painter=QPainter(self);painter.setRenderHint(QPainter.Antialiasing)
        gradient=QLinearGradient(0,0,self.width(),self.height());gradient.setColorAt(0,QColor('#2b4243'));gradient.setColorAt(.35,QColor('#202a32'));gradient.setColorAt(1,QColor('#191e27'))
        painter.setPen(QPen(QColor('#61747b'),1));painter.setBrush(gradient);painter.drawRoundedRect(QRectF(.5,.5,self.width()-1,self.height()-1),22,22)
    def showEvent(self,event):
        super().showEvent(event)
        if not self.isMinimized():self.fade.start()
    def mousePressEvent(self,event):
        if event.button()==Qt.LeftButton and event.position().y()<95 and self.windowHandle():self.windowHandle().startSystemMove()
        else:super().mousePressEvent(event)
    def page(self,name):
        scroll=QScrollArea();scroll.setWidgetResizable(True);scroll.viewport().setObjectName('accountViewport');scroll.viewport().setStyleSheet('QWidget#accountViewport{background:transparent}');widget=QWidget();widget.setObjectName('accountPage');widget.setStyleSheet('QWidget#accountPage{background:transparent}');layout=QVBoxLayout(widget);layout.setContentsMargins(1,10,5,4);layout.setSpacing(7);scroll.setWidget(widget);self.tabs.addTab(scroll,name);return layout
    def field(self,layout,label,password=False,value=''):
        caption=QLabel(label);caption.setStyleSheet('color:#b4c0cd;font-size:11px');layout.addWidget(caption);field=QLineEdit(value)
        if password:field.setEchoMode(QLineEdit.Password)
        layout.addWidget(field);return field
    def button(self,layout,label,action):
        button=QPushButton(label);button.setProperty('primary',label in ('Кіру','Аккаунт жасау','Профильді сақтау','Құпиясөзді жаңарту','Пошта баптауларын сақтау'));button.clicked.connect(action);layout.addWidget(button);return button
    def message(self,error):
        if error=='photo_invalid':return 'PNG/JPG фотосын таңдаңыз, көлемі 10 МБ-тан аспасын.'
        if error=='session_save_failed':return 'Сеансты сақтау мүмкін болмады. Қайта кіріп көріңіз.'
        return ERRORS.get(str(error),('Операция орындалмады. Қайта тексеріңіз.',))[0]
    def run(self,work,done=None):
        if self.busy:return
        self.busy=True;self.tabs.setEnabled(False);self.status.setText('Орындалуда…')
        if hasattr(self,'logout_button'):self.logout_button.setEnabled(False)
        if hasattr(self,'profile_save'):self.profile_save.setEnabled(False)
        def wrapped():
            try:return True,work()
            except Exception as e:return False,str(e)
        job=Job(wrapped);self.jobs.add(job)
        def finished(result):
            self.jobs.discard(job);self.busy=False;self.tabs.setEnabled(True)
            if hasattr(self,'logout_button'):self.logout_button.setEnabled(True)
            if hasattr(self,'profile_save'):self.profile_save.setEnabled(True)
            if result[0]:
                self.status.setText('Сақталды.')
                if done:done(result[1])
            else:self.status.setText(self.message(result[1]))
        job.signals.done.connect(finished);self.pool.start(job)
    def reject(self):
        if not self.busy:super().reject()
    def build_auth(self):
        login=self.page('Кіру');self.email=self.field(login,'Email');self.password=self.field(login,'Құпиясөз',True)
        def enter():
            email,password=self.email.text(),self.password.text();self.password.clear()
            def ready(uid):self.authenticated_uid=uid;self.accept()
            def sign_in():
                uid=self.store.login(email,password);self.store.remember(uid);return uid
            self.run(sign_in,ready)
        self.button(login,'Кіру',enter);self.password.returnPressed.connect(enter)
        remembered=QLabel('Осы компьютерде кіруіңіз сақталады.');remembered.setStyleSheet('color:#9cafbc;font-size:11px');login.addWidget(remembered);login.addStretch()
        signup=self.page('Тіркелу');name=self.field(signup,'Аты-жөні');email=self.field(signup,'Email');password=self.field(signup,'Құпиясөз · кемінде 10 таңба',True);confirm=self.field(signup,'Құпиясөзді қайталау',True)
        hint=QLabel('Бірінші аккаунт Кайтоның осы компьютердегі бұрынғы деректерін сақтап қолданады.');hint.setWordWrap(True);signup.addWidget(hint)
        def register():
            values=name.text(),email.text(),password.text(),confirm.text();password.clear();confirm.clear()
            def ready(_):self.email.setText(values[1]);self.tabs.setCurrentIndex(0);self.status.setText('Тіркелдіңіз. Енді құпиясөзіңізбен кіріңіз.')
            self.run(lambda:self.store.register(*values),ready)
        self.button(signup,'Аккаунт жасау',register);signup.addStretch()
        reset=self.page('Қалпына келтіру');email2=self.field(reset,'Email')
        def request_code():
            address=email2.text()
            self.run(lambda:self.store.request_reset(address),lambda _:self.status.setText('Аккаунт пен пошта бапталған болса, код жіберілді.'))
        self.button(reset,'Кодты поштаға жіберу',request_code)
        code=self.field(reset,'8 таңбалы код');new=self.field(reset,'Жаңа құпиясөз',True);repeat=self.field(reset,'Қайталау',True)
        hint=QLabel('Код 10 минут жарамды. Профильде SMTP алдын ала бапталуы керек.');hint.setWordWrap(True);reset.addWidget(hint)
        def restore():
            values=email2.text(),code.text(),new.text(),repeat.text();code.clear();new.clear();repeat.clear()
            self.run(lambda:self.store.reset_password(*values),lambda _:self.tabs.setCurrentIndex(0))
        self.button(reset,'Құпиясөзді жаңарту',restore);reset.addStretch()
    def build_profile(self):
        profile=self.store.profile(self.uid);layout=self.page('Профиль');self.photo=QLabel();self.photo.setFixedSize(64,64);self.photo.setAlignment(Qt.AlignCenter);layout.addWidget(self.photo,0,Qt.AlignHCenter);self.refresh_photo()
        def change_photo():
            path,_=QFileDialog.getOpenFileName(self,'Профиль фотосы','','Images (*.png *.jpg *.jpeg *.webp)')
            if path:self.run(lambda:self.store.set_photo(self.uid,path),lambda _:self.changed())
        photo_actions=QHBoxLayout();layout.addLayout(photo_actions)
        self.button(photo_actions,'Фото таңдау',change_photo);self.button(photo_actions,'Фотоны алып тастау',lambda:self.run(lambda:self.store.set_photo(self.uid,''),lambda _:self.changed()))
        name=self.field(layout,'Аты-жөні',value=profile['name']);email=self.field(layout,'Email',value=profile['email']);bio=self.field(layout,'Өзіңіз туралы',value=profile['bio']);password=self.field(layout,'Email ауыстыру үшін ағымдағы құпиясөз',True)
        def save():
            values=name.text(),email.text(),bio.text(),password.text();password.clear();self.run(lambda:self.store.update_profile(self.uid,*values),lambda _:self.changed())
        self.profile_save=QPushButton('Профильді сақтау');self.profile_save.setProperty('primary',True);self.profile_save.clicked.connect(save)
        layout.addStretch()
        security=self.page('Құпиясөз');old=self.field(security,'Ағымдағы құпиясөз',True);new=self.field(security,'Жаңа құпиясөз',True);repeat=self.field(security,'Қайталау',True)
        def change():
            values=old.text(),new.text(),repeat.text();old.clear();new.clear();repeat.clear();self.run(lambda:self.store.change_password(self.uid,*values))
        self.button(security,'Құпиясөзді өзгерту',change);security.addStretch()
        mail=self.page('Пошта');cfg=self.store.preferences(self.uid)['smtp'];host=self.field(mail,'SMTP сервері',value=cfg.get('host',''));port=QComboBox();port.addItems(['465 · TLS','587 · STARTTLS']);port.setCurrentIndex(1 if cfg.get('port')==587 else 0);mail.addWidget(port);user=self.field(mail,'SMTP логині',value=cfg.get('user',''));sender=self.field(mail,'Жіберуші email',value=cfg.get('sender',''));secret=self.field(mail,'Пошта қолданбасының құпиясөзі',True)
        def save_mail():
            data=dict(host=host.text(),port=465 if port.currentIndex()==0 else 587,user=user.text(),sender=sender.text());value=secret.text();secret.clear()
            def work():
                checked=smtp_config(data)
                if value:self.store.mail_password(self.uid,value)
                if not self.store.mail_password(self.uid):raise ValueError('smtp_required')
                self.store.set_preference(self.uid,'smtp',checked)
            self.run(work)
        self.button(mail,'Пошта баптауларын сақтау',save_mail);mail.addStretch()
    def changed(self):self.refresh_photo();self.profileChanged.emit()
    def refresh_photo(self):
        profile=self.store.profile(self.uid);pixmap=QPixmap(profile['photo']) if profile['photo'] else QPixmap()
        if pixmap.isNull():self.photo.setPixmap(QPixmap());self.photo.setText(profile['name'][:1].upper());self.photo.setStyleSheet('background:#303946;border-radius:18px;font-size:36px')
        else:self.photo.setText('');self.photo.setPixmap(pixmap.scaled(64,64,Qt.KeepAspectRatio,Qt.SmoothTransformation))

def authenticate(app,root):
    from .accounts import AccountStore,activate
    store=AccountStore(root)
    remembered=store.remembered()
    if remembered is not None:return activate(store,remembered)
    dialog=AccountDialog(store)
    if dialog.exec()!=QDialog.Accepted or dialog.authenticated_uid is None:return None
    return activate(store,dialog.authenticated_uid)

def open_profile(bridge):
    from .accounts import ACTIVE
    if not ACTIVE:return
    old=getattr(bridge,'account_dialog',None)
    if old and old.isVisible():old.raise_();old.activateWindow();return
    dialog=AccountDialog(ACTIVE['store'],ACTIVE['uid']);bridge.account_dialog=dialog
    def changed():bridge.account_profile=ACTIVE['store'].profile(ACTIVE['uid']);bridge.changed.emit()
    def logout():
        ACTIVE['store'].forget()
        bridge.app.setProperty('accountLogout',True)
        for window in bridge.app.topLevelWindows():window.hide()
        bridge.shutdown()
    dialog.profileChanged.connect(changed);dialog.logoutRequested.connect(logout);dialog.show();dialog.raise_();dialog.activateWindow()
