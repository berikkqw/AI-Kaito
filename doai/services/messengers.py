"""In-memory notifications for persistent user-operated in-island web chats."""
from ..config import save_config
SERVICES={'whatsapp','telegram','instagram'}
class MessengerHub:
    def __init__(self,bridge):
        self.bridge=bridge;self.rows=[];self.actions={};self.counter=0;self.selected='';self.enabled=list(bridge.config.messenger_services)
    def open(self,service):
        if service not in SERVICES:return
        if service not in self.enabled:
            self.enabled.append(service);self.bridge.config.messenger_services=list(self.enabled);save_config(self.bridge.config)
        self.selected=service;self.bridge.tab='messengers';self.bridge.page='';self.bridge.level=3;self.bridge.changed.emit()
    def notify(self,service,item):
        if service not in SERVICES:return
        self.counter+=1;identifier=str(self.counter)
        self.rows.insert(0,dict(id=identifier,service=service,title=item.title()[:200],body=item.message()[:1500]))
        self.rows=self.rows[:100];self.actions[identifier]=item
        retained={r['id'] for r in self.rows};self.actions={k:v for k,v in self.actions.items() if k in retained}
        item.closed.connect(lambda:self.remove(identifier));item.show();self.bridge.changed.emit()
    def remove(self,identifier):
        self.actions.pop(identifier,None);self.rows=[r for r in self.rows if r['id']!=identifier];self.bridge.changed.emit()
    def activate(self,identifier):
        row=next((r for r in self.rows if r['id']==identifier),None)
        if not row:return
        self.open(row['service']);item=self.actions.get(identifier)
        if item:item.click()
        self.remove(identifier)
    def disconnect(self,service):
        if service not in self.enabled:return
        self.enabled.remove(service);self.bridge.config.messenger_services=list(self.enabled);save_config(self.bridge.config)
        if self.selected==service:self.selected=''
        for row in list(self.rows):
            if row['service']==service:self.remove(row['id'])
        self.bridge.changed.emit()
    def shutdown(self):self.actions.clear();self.rows.clear()
