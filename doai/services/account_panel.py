"""Compact account actions; UI carries no database or credential logic."""
def handle(b,name,data):
    from .accounts import ACTIVE
    from .academic_hub import ERRORS
    if not ACTIVE or getattr(b,'account_busy',False):return
    store,uid=ACTIVE['store'],ACTIVE['uid']
    if name=='account_mail':
        b.account_mail=store.preferences(uid)['smtp'];b.account_status='';b.changed.emit();return
    if name=='account_logout':
        store.forget();b.app.setProperty('accountLogout',True)
        for window in b.app.topLevelWindows():window.hide()
        b.shutdown();return
    if name not in ('account_save','account_avatar','account_password','account_mail_save'):return
    b.account_busy=True;b.account_status='';b.changed.emit()
    def work():
        try:
            if name=='account_save':store.update_profile(uid,data.get('name',''),data.get('email',''),data.get('bio',''),data.get('password',''))
            elif name=='account_avatar':store.set_avatar(uid,data.get('avatar',''))
            elif name=='account_mail_save':
                from .academic_reports import smtp_config
                checked=smtp_config(data)
                secret=data.get('secret','')
                if secret:store.mail_password(uid,secret)
                if not store.mail_password(uid):raise ValueError('smtp_required')
                store.set_preference(uid,'smtp',checked)
            else:store.change_password(uid,data.get('old',''),data.get('new',''),data.get('confirm',''))
            return store.profile(uid),''
        except Exception as e:
            return None,ERRORS.get(str(e),('Сақтау мүмкін болмады. Мәндерді тексеріңіз.',))[0]
    def done(result):
        b.account_busy=False
        if result[0]:
            b.account_profile=result[0]
            if name=='account_mail_save':b.account_mail=store.preferences(uid)['smtp']
        b.account_status=result[1] or 'Сақталды.';b.changed.emit()
    b.run_job(work,done)
