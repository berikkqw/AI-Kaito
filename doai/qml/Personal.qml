import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Item {
    id: root
    objectName: "personalPage"
    clip: true
    property string section: "memory"
    property bool editing: false
    property string editId: ""
    property string deleteId: ""
    property string error: ""
    property bool allTasks: false
    property bool savePending: false
    property int submittedRevision: -1
    readonly property int revision: win.s.personalRevision || 0
    readonly property string status: win.s.personalStatus || ""
    onRevisionChanged: { if(savePending&&revision>submittedRevision) { savePending=false;editing=false;error="" } }
    onStatusChanged: { if(status.length>0)savePending=false }
    readonly property var personalData: win.s.personal || ({memory:[],tasks:[],reminders:[],today:[]})
    function l(kk,ru,en) { return win.s.language==="ru"?ru:win.s.language==="en"?en:kk }
    function startEdit(item) {
        editId=item?item.id:"";deleteId="";error="";savePending=false;
        title.text=item?(item.title||item.text):"";
        details.text=item?(section==="memory"?item.text:item.description||""):"";
        deadline.text=item&&item.deadline?Qt.formatDateTime(new Date(item.deadline),"yyyy-MM-dd HH:mm"):"";
        if(section==="reminders") deadline.text=Qt.formatDateTime(new Date(Date.now()+30*60000),"yyyy-MM-dd HH:mm");
        editing=true;title.forceActiveFocus();
    }
    function save() {
        if(savePending)return;
        if(!title.text.trim() || section==="memory"&&!details.text.trim()) {
            error=l("Атау мен мәтінді толтырыңыз.","Заполните название и текст.","Enter a title and text.");return;
        }
        if(section==="memory") {
            for(var i=0;i<personalData.memory.length;i++) if(personalData.memory[i].id!==editId && personalData.memory[i].title===title.text.trim()) {
                error=l("Мұндай атау бар. Жазбаны өңдеңіз.","Такое название уже есть. Измените запись.","That title exists. Edit the existing entry.");return;
            }
        }
        var due=deadline.text.trim().replace(" ","T");
        if(section!=="memory" && (due.length>0||section==="reminders")) {
            var parsed=new Date(due);
            if(!/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}$/.test(due)||isNaN(parsed.getTime())||(section==="reminders"&&parsed.getTime()<=Date.now())) {
                error=l("Күнді YYYY-MM-DD HH:MM түрінде енгізіңіз. Еске салу уақыты алда болуы керек.","Дата: YYYY-MM-DD HH:MM. Напоминание должно быть в будущем.","Use YYYY-MM-DD HH:MM. Reminders must be in the future.");return;
            }
        }
        submittedRevision=revision;savePending=true;error="";
        win.act("personal_action",{action:section==="memory"?"memory_save":section==="day"?"task_save":"reminder_save",id:editId,title:title.text,text:section==="reminders"?title.text:details.text,deadline:due,due_at:due});
    }
    Popup { id:alarmChooser;width:Math.min(300,root.width);height:Math.min(190,win.height-50);x:root.width-width;y:28;property string taskId:""
        background:Rectangle { radius:14;color:win.raised;border.color:win.line }
        contentItem:ListView { clip:true;model:win.s.utilities.alarms;spacing:4
            delegate:Rectangle { objectName:"planAlarmDrop";required property var modelData;width:ListView.view.width;height:38;radius:9;color:drop.containsDrag?win.accent:win.surface
                Text { anchors.centerIn:parent;width:parent.width-12;text:modelData.time+" · "+modelData.title;color:win.ink;elide:Text.ElideRight }
                DropArea { id:drop;anchors.fill:parent;keys:["kaito-task"];onDropped:function(event){var args={id:modelData.id,taskId:event.source.taskId};event.acceptProposedAction();alarmChooser.close();win.act("alarm_attach",args)} }
                TapHandler { onTapped:{var args={id:modelData.id,taskId:alarmChooser.taskId};alarmChooser.close();if(args.taskId)win.act("alarm_attach",args)} }
            }
            Text { visible:parent.count===0;text:win.t("Алдымен будильник қосыңыз","Сначала добавьте будильник","Add an alarm first");color:win.muted;wrapMode:Text.Wrap;width:parent.width }
        }
    }
    RowLayout {
        id: tabs;anchors.top:parent.top;anchors.left:parent.left;anchors.right:parent.right;spacing:4
        ActionButton { symbol:"heart";iconOnly:false;text:root.l("Жад","Память","Memory");primary:root.section==="memory";onClicked:{root.section="memory";root.editing=false;root.deleteId=""} }
        ActionButton { symbol:"clipboard";iconOnly:false;text:root.l("Жоспар","План","Plan");primary:root.section==="day";onClicked:{root.section="day";root.editing=false;root.deleteId=""} }
        ActionButton { symbol:"timer";text:root.l("Еске салу","Напоминания","Reminders");primary:root.section==="reminders";onClicked:{root.section="reminders";root.editing=false;root.deleteId=""} }
        ActionButton { objectName:"planAlarmTarget";symbol:"alarms";text:root.l("Будильник","Будильник","Alarms");onClicked:win.act("alarms")
            DropArea { anchors.fill:parent;keys:["kaito-task"];onEntered:function(event){alarmChooser.taskId=event.source.taskId;alarmChooser.open()} }
        }
        Item { Layout.fillWidth:true }
        ActionButton { symbol:root.editing?"close":"plus";text:root.editing?win.tr("cancel"):root.l("Қосу","Добавить","Add");onClicked:{if(root.editing)root.editing=false;else root.startEdit(null)} }
        ActionButton { visible:root.editing;enabled:!root.savePending;symbol:"check";text:win.tr("save");primary:true;onClicked:root.save() }
        ActionButton { visible:!root.editing;symbol:"refresh";text:root.l("Жаңарту","Обновить","Refresh");onClicked:win.act("personal_action",{action:"refresh"}) }
    }
    ColumnLayout {
        id: editor;visible:root.editing;anchors.top:tabs.bottom;anchors.topMargin:7;anchors.left:parent.left;anchors.right:parent.right;anchors.bottom:parent.bottom;spacing:6
        RoundedField { id:title;objectName:"personalTitle";Layout.fillWidth:true;maximumLength:200;placeholderText:root.section==="memory"?root.l("Атау, мысалы: сүйікті музыка","Название, например: любимая музыка","Title, e.g. favourite music"):root.l("Не істеу керек?","Что нужно сделать?","What needs to be done?");onAccepted:root.save() }
        RoundedField { id:deadline;visible:root.section!=="memory";Layout.fillWidth:true;maximumLength:16;placeholderText:root.section==="reminders"?"YYYY-MM-DD HH:MM":root.l("Мерзім (міндетті емес): YYYY-MM-DD HH:MM","Срок (необязательно): YYYY-MM-DD HH:MM","Due (optional): YYYY-MM-DD HH:MM") }
        ScrollView { visible:root.section!=="reminders";Layout.fillWidth:true;Layout.fillHeight:true;Layout.minimumHeight:45;clip:true
            TextArea { id:details;color:win.ink;padding:12;placeholderTextColor:win.muted;selectByMouse:true;wrapMode:TextEdit.Wrap;placeholderText:root.section==="memory"?root.l("Кайто не есте сақтасын?","Что Кайто должен запомнить?","What should Kaito remember?"):root.l("Ескерту","Заметка","Notes");background:Rectangle { radius:14;color:win.raised;border.color:parent.activeFocus?win.ink:win.line } }
        }
        Text { visible:root.error.length>0||root.status.length>0;text:root.error||root.status;color:win.ink;font.pixelSize:11;wrapMode:Text.Wrap;Layout.fillWidth:true }
        Text { visible:root.section==="day";text:root.l("Мерзімі бар тапсырмаға 1 сағат бұрын еске салу жасалады.","О задаче со сроком напомним за 1 час.","Tasks with a deadline get a reminder one hour before.");color:win.muted;font.pixelSize:11;wrapMode:Text.Wrap;Layout.fillWidth:true }
        Item { visible:root.section==="reminders";Layout.fillHeight:true }
    }
    ColumnLayout {
        visible:!root.editing;anchors.top:tabs.bottom;anchors.topMargin:5;anchors.left:parent.left;anchors.right:parent.right;anchors.bottom:parent.bottom;spacing:4
        RoundedCheck { visible:root.section==="memory";Layout.fillWidth:true;text:root.l("AI жауаптарында жеке жадты қолдану","Использовать память в ответах AI","Use personal memory in AI answers");checked:win.s.sharePersonalContext===true;onToggled:win.act("personal_share",{enabled:checked}) }
        Text { visible:root.section==="memory";text:win.s.sharePersonalContext===true?root.l("Сақталған деректер сұраумен бірге таңдалған AI-ға жіберіледі.","Сохранённые сведения передаются выбранному AI вместе с запросом.","Saved facts are included in requests to your selected AI."):root.l("Құрылғыда сақталады. AI-ға жіберілмейді.","Хранится на устройстве. Не передаётся AI.","Stored on this device. Not sent to AI.");color:win.muted;font.pixelSize:11;wrapMode:Text.Wrap;Layout.fillWidth:true }
        RowLayout { visible:root.section==="day";Layout.fillWidth:true
            Text { text:root.allTasks?root.l("Барлық тапсырмалар","Все задачи","All tasks"):root.l("Бүгін: ","Сегодня: ","Today: ")+root.personalData.today.length;color:win.muted;font.pixelSize:11;Layout.fillWidth:true }
            ActionButton { iconOnly:false;symbol:"";text:root.allTasks?root.l("Бүгін","Сегодня","Today"):root.l("Барлығы","Все","All");onClicked:root.allTasks=!root.allTasks }
        }
        RoundedField { id:memorySearch;objectName:"memorySearch";visible:root.section==="memory";Layout.fillWidth:true;placeholderText:root.l("Жадтан іздеу","Поиск в памяти","Search memory") }
        ListView {
            id: entries;Layout.fillWidth:true;Layout.fillHeight:true;Layout.minimumHeight:0;clip:true;spacing:5
            model:root.section==="memory"?root.personalData.memory.filter(function(item){return !memorySearch.text||(item.title+" "+item.text).toLowerCase().indexOf(memorySearch.text.toLowerCase())>=0}):root.section==="day"?(root.allTasks?root.personalData.tasks:root.personalData.today):root.personalData.reminders
            ScrollBar.vertical:SlimScrollBar {}
            delegate:Rectangle {
                id:taskRow;required property var modelData
                width:entries.width-4;height:row.implicitHeight+16;radius:14;color:win.raised;border.color:win.line
                RowLayout {
                    id:row;x:9;y:8;width:parent.width-18;spacing:5
                    ActionButton { visible:root.section==="day"&&modelData.kind!=="reminder";symbol:modelData.status==="done"?"check":"clipboard";text:root.l("Аяқталды","Готово","Done");primary:modelData.status==="done";onClicked:win.act("personal_action",{action:"task_toggle",id:modelData.id,done:modelData.status!=="done"}) }
                    Icon { visible:root.section==="day"&&modelData.kind==="reminder";name:"timer";color:win.muted;width:24;height:24 }
                    Item { id:taskHandle;visible:root.section==="day"&&modelData.kind!=="reminder";Layout.preferredWidth:24;Layout.preferredHeight:24
                        Item { id:taskDrag;objectName:"planAlarmDrag";width:24;height:24;property string taskId:modelData.id;Drag.active:taskDragHandler.active;Drag.keys:["kaito-task"];Drag.source:taskDrag;Drag.hotSpot.x:12;Drag.hotSpot.y:12;z:100
                            Icon { anchors.fill:parent;name:"alarms";color:win.muted }
                            DragHandler { id:taskDragHandler;onActiveChanged:if(!active){taskDrag.Drag.drop();taskDrag.x=0;taskDrag.y=0} }
                            TapHandler { onTapped:{alarmChooser.taskId=modelData.id;alarmChooser.open()} }
                        }
                    }
                    ColumnLayout { Layout.fillWidth:true;spacing:3
                        Text { Layout.fillWidth:true;text:modelData.title||modelData.text;textFormat:Text.PlainText;color:win.ink;font.pixelSize:12;font.weight:Font.Medium;font.strikeout:modelData.status==="done";elide:Text.ElideRight;maximumLineCount:1 }
                        Text { visible:root.section==="day";Layout.fillWidth:true;text:win.s.utilities.alarms.filter(function(a){return a.taskId===modelData.id}).map(function(a){return "⏰ "+a.time+" "+a.title}).join(" · ");color:win.muted;font.pixelSize:10;elide:Text.ElideRight }
                        Text { visible:root.section==="memory";Layout.fillWidth:true;text:root.section==="memory"?modelData.text:"";textFormat:Text.PlainText;color:win.muted;font.pixelSize:11;wrapMode:Text.Wrap;maximumLineCount:2;elide:Text.ElideRight }
                        Text { visible:root.section!=="memory"&&!!(modelData.dueLabel||modelData.delivered_at);Layout.fillWidth:true;text:(modelData.dueLabel||"")+(modelData.delivered_at?root.l(" · жеткізілді"," · доставлено"," · delivered"):"");color:win.muted;font.pixelSize:11;elide:Text.ElideRight }
                    }
                    ActionButton { visible:root.section!=="reminders"&&modelData.kind!=="reminder"&&root.deleteId!==modelData.id;symbol:"pen";text:root.l("Өңдеу","Изменить","Edit");onClicked:root.startEdit(modelData) }
                    ActionButton { symbol:root.deleteId===modelData.id?"check":"trash";primary:root.deleteId===modelData.id;text:root.deleteId===modelData.id?root.l("Өшіруді растау","Подтвердить удаление","Confirm delete"):win.tr("delete");onClicked:{if(root.deleteId!==modelData.id){root.deleteId=modelData.id;return}win.act("personal_action",{action:root.section==="memory"?"memory_delete":root.section==="day"&&modelData.kind!=="reminder"?"task_delete":"reminder_delete",id:modelData.id});root.deleteId=""} }
                    ActionButton { visible:root.deleteId===modelData.id;symbol:"close";text:win.tr("cancel");onClicked:root.deleteId="" }
                }
            }
            Text { visible:entries.count===0;anchors.centerIn:parent;width:parent.width-30;text:root.section==="memory"?root.l("«Есте сақта: …» деп айтыңыз немесе + басыңыз.","Скажите «Запомни: …» или нажмите +.","Say “Remember: …” or tap +."):root.l("Алғашқы жазбаны + арқылы қосыңыз.","Добавьте первую запись через +.","Tap + to add your first entry.");horizontalAlignment:Text.AlignHCenter;wrapMode:Text.Wrap;color:win.muted;font.pixelSize:12 }
        }
    }
}
