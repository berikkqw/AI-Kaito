"""Check real bootstrap gate and logout with isolated accounts and no live services."""
import sys,os,tempfile,json,subprocess
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'.deps'),str(ROOT)]
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QDialog
from doai.services import account_ui,accounts
from doai import island
mode=sys.argv[1];sys.argv=[sys.argv[0]];created=[];spawned=[]
original=island.IslandController
original_popen=subprocess.Popen
with tempfile.TemporaryDirectory(prefix='kaito-lifecycle-') as tmp:
    os.environ['DOAI_DATA_DIR']=tmp
    def auth_exec(dialog):
        assert not created,'Controller started before authentication'
        if mode=='cancel':return QDialog.Rejected
        uid=dialog.store.register('Demo','demo@example.test','Example-pass-123','Example-pass-123')
        dialog.authenticated_uid=dialog.store.login('demo@example.test','Example-pass-123')
        dialog.store.remember(dialog.authenticated_uid)
        return QDialog.Accepted
    def controller(app,integration=True):
        assert accounts.ACTIVE,'Controller started without a session'
        b=original(app,integration=False);created.append(b)
        def logout():
            account_ui.open_profile(b);b.account_dialog.logoutRequested.emit();b.account_dialog.accept()
        QTimer.singleShot(1200,logout)
        QTimer.singleShot(15000,app.quit)
        return b
    def spawn(command,**kwargs):
        if command[0]==sys.executable and any(str(arg).endswith('main.py') for arg in command):spawned.append(dict(command=command,root=kwargs['env']['DOAI_DATA_DIR']))
        else:return original_popen(command,**kwargs)
    with patch.object(account_ui.AccountDialog,'exec',auth_exec),patch.object(island,'IslandController',controller),patch('subprocess.Popen',side_effect=spawn):
        result=island.main()
    if mode=='cancel':assert not created and not spawned
    else:
        assert created and created[0]._closing and spawned and spawned[0]['root']==tmp
        assert accounts.AccountStore(tmp).remembered() is None
    print(json.dumps(dict(mode=mode,passed=True,controller_created=bool(created),relogin_requested=bool(spawned))))
