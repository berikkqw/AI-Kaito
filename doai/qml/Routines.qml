import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import QtQuick.Dialogs
ColumnLayout {
    id:root;objectName:"routinesPage";spacing:7
    property int fileStep:-1
    FileDialog { id:stepFile;nameFilters:["Documents (*.pdf *.docx *.xlsx *.pptx *.txt *.md *.png *.jpg *.jpeg)"];onVisibleChanged:win.dialogOpen=visible;onAccepted:{if(root.fileStep>=0&&root.fileStep<root.draftSteps.length)root.update(root.fileStep,"value",decodeURIComponent(selectedFile.toString().replace(/^file:\/\/\//,"")))} }
    property bool editing:false
    property string editId:""
    property var draftSteps:[]
    property var saving:null
    readonly property var sourceRoutines:win.s.routines||[]
    readonly property string backendError:win.s.error||""
    onSourceRoutinesChanged:finishSave()
    onBackendErrorChanged:if(backendError.length)saving=null
    function save(){
        var payload={id:editId,name:name.text.trim(),trigger:trigger.text.trim(),steps:JSON.parse(JSON.stringify(draftSteps))}
        saving={payload:payload,ids:sourceRoutines.map(function(row){return row.id})}
        win.act("routine_save",payload)
    }
    function finishSave(){
        if(!saving)return
        var payload=saving.payload
        for(var i=0;i<sourceRoutines.length;i++){
            var row=sourceRoutines[i]
            if((payload.id?row.id===payload.id:saving.ids.indexOf(row.id)<0)&&row.name===payload.name&&row.trigger===payload.trigger&&sameSteps(row.steps,payload.steps)){
                editId=row.id;saving=null;editing=false;return
            }
        }
        if(backendError.length)saving=null
    }
    function sameSteps(saved,draft){
        if(saved.length!==draft.length)return false
        for(var i=0;i<saved.length;i++){
            var value=["open_url","application","document"].indexOf(draft[i].kind)>=0?String(draft[i].value).trim():Number(draft[i].value)
            if(draft[i].kind==="open_url"&&value.indexOf("://")<0)value="https://"+value
            var expected=saved[i].value
            if(draft[i].kind==="document"){value=value.replace(/\\/g,"/").toLowerCase();expected=String(expected).replace(/\\/g,"/").toLowerCase()}
            if(draft[i].kind==="application")value=value.toLowerCase()
            if(saved[i].kind!==draft[i].kind||expected!==value)return false
        }
        return true
    }
    function say(kk,ru,en){return win.s.language==="kk"?kk:win.s.language==="ru"?ru:en}
    function edit(item){
        editId=item?item.id:"";name.text=item?item.name:"";trigger.text=item?item.trigger:""
        draftSteps=item?JSON.parse(JSON.stringify(item.steps)):[{kind:"volume",value:20},{kind:"timer",value:25}]
        editing=true
    }
    function update(index,key,value){var rows=draftSteps.slice();rows[index]=Object.assign({},rows[index]);rows[index][key]=value;draftSteps=rows}
    function remove(index){var rows=draftSteps.slice();rows.splice(index,1);draftSteps=rows}
    function stepText(step){return ["open_url","application","document"].indexOf(step.kind)>=0?step.value:step.kind==="volume"?say("Дыбыс","Громкость","Volume")+" "+step.value+"%":say("Таймер","Таймер","Timer")+" "+step.value+" "+say("минут","мин","min")}
    RowLayout { Layout.fillWidth:true
        Text { text:root.say("Сценарийлер","Сценарии","Routines");color:win.ink;font.pixelSize:14;font.weight:Font.DemiBold;Layout.fillWidth:true }
        ActionButton { visible:!root.editing;symbol:"work";text:root.say("Жұмысқа кірісейік","Приступим к работе","Let’s get to work");onClicked:{root.edit(null);name.text=root.say("Жұмысқа кірісейік","Приступим к работе","Let’s get to work");trigger.text=name.text;root.draftSteps=[{kind:"application",value:"notepad"},{kind:"timer",value:25}]} }
        ActionButton { symbol:root.editing?"close":"plus";text:root.editing?win.tr("cancel"):root.say("Қосу","Добавить","Add");onClicked:root.editing?root.editing=false:root.edit(null) }
        ActionButton { visible:root.editing;symbol:"check";iconOnly:false;text:win.tr("save");primary:true;enabled:name.text.trim().length>0&&root.draftSteps.length>0&&!root.saving;onClicked:root.save() }
    }
    ScrollView { id:editor;visible:root.editing;Layout.fillWidth:true;Layout.fillHeight:true;Layout.minimumHeight:0;clip:true;ScrollBar.horizontal.policy:ScrollBar.AlwaysOff
        ColumnLayout { width:editor.availableWidth-5;spacing:7
            RoundedField { id:name;Layout.fillWidth:true;maximumLength:80;placeholderText:root.say("Оқу режимі","Режим учёбы","Study mode") }
            RoundedField { id:trigger;Layout.fillWidth:true;maximumLength:100;placeholderText:root.say("Дауыс тіркесі (міндетті емес)","Голосовая фраза (необязательно)","Voice phrase (optional)") }
            Repeater { model:root.draftSteps
                Rectangle { required property var modelData;required property int index;Layout.fillWidth:true;Layout.preferredHeight:44;radius:14;color:win.raised;border.color:win.line
                    RowLayout { anchors.fill:parent;anchors.margins:6;spacing:6
                        RoundedCombo { property var kinds:["open_url","volume","timer","application","document"];model:[root.say("Сайт","Сайт","Website"),root.say("Дыбыс","Звук","Volume"),root.say("Таймер","Таймер","Timer"),root.say("Қолданба","Приложение","App"),root.say("Құжат","Документ","Document")];currentIndex:kinds.indexOf(modelData.kind);Layout.preferredWidth:104;onActivated:{var kind=kinds[currentIndex];var value=kind==="open_url"?"https://":kind==="volume"?20:kind==="application"?"notepad":kind==="document"?"":25;var rows=root.draftSteps.slice();rows[index]={kind:kind,value:value};root.draftSteps=rows} }
                        RoundedField { visible:modelData.kind==="open_url"||modelData.kind==="document";text:String(modelData.value);Layout.fillWidth:true;placeholderText:"https://…";onTextEdited:root.draftSteps[index].value=text }
                        ActionButton { visible:modelData.kind==="document";symbol:"folder";text:win.tr("open");onClicked:{root.fileStep=index;stepFile.open()} }
                        RoundedCombo { visible:modelData.kind==="application";Layout.fillWidth:true;model:["notepad","calculator","explorer","paint","chrome","edge","word","excel","vscode","terminal","minecraft"];currentIndex:Math.max(0,model.indexOf(String(modelData.value)));onActivated:root.draftSteps[index].value=model[currentIndex] }
                        RoundedSpinBox { visible:modelData.kind==="volume"||modelData.kind==="timer";from:modelData.kind==="volume"?0:1;to:modelData.kind==="volume"?100:1440;value:["volume","timer"].indexOf(modelData.kind)>=0?Number(modelData.value):0;Layout.fillWidth:true;onValueModified:root.draftSteps[index].value=value }
                        Text { visible:modelData.kind==="volume"||modelData.kind==="timer";text:modelData.kind==="volume"?"%":root.say("мин","мин","min");color:win.muted;font.pixelSize:11 }
                        ActionButton { symbol:"trash";text:win.tr("delete");onClicked:root.remove(index) }
                    }
                }
            }
            ActionButton { symbol:"plus";iconOnly:false;text:root.say("Қадам қосу","Добавить шаг","Add step");enabled:root.draftSteps.length<8;onClicked:root.draftSteps=root.draftSteps.concat([{kind:"open_url",value:"https://"}]) }
            Text { text:root.say("Іске қосқанда нақты қадамдар көрсетіліп, растау сұралады.","Перед запуском покажем шаги и запросим подтверждение.","Each run shows the exact steps and asks for approval.");color:win.muted;font.pixelSize:11;wrapMode:Text.Wrap;Layout.fillWidth:true }
        }
    }
    ListView { id:list;visible:!root.editing;Layout.fillWidth:true;Layout.fillHeight:true;Layout.minimumHeight:0;clip:true;spacing:7;model:win.s.routines||[]
        delegate:Rectangle { required property var modelData;width:list.width-5;height:content.implicitHeight+18;color:win.raised;border.color:win.line;radius:18
            ColumnLayout { id:content;anchors.left:parent.left;anchors.right:parent.right;anchors.top:parent.top;anchors.margins:9;spacing:3
                RowLayout { Layout.fillWidth:true
                    Icon { name:"spark";color:win.ink;Layout.preferredWidth:19;Layout.preferredHeight:19 }
                    Text { text:modelData.name;textFormat:Text.PlainText;color:win.ink;font.pixelSize:13;font.weight:Font.Medium;Layout.fillWidth:true;elide:Text.ElideRight }
                    ActionButton { symbol:"play";text:win.tr("start");primary:true;enabled:!win.s.busy;onClicked:win.act("routine_run",{id:modelData.id}) }
                    ActionButton { symbol:"pen";text:root.say("Өңдеу","Изменить","Edit");onClicked:root.edit(modelData) }
                    ActionButton { symbol:"trash";text:win.tr("delete");onClicked:win.act("routine_delete",{id:modelData.id}) }
                }
                Text { visible:modelData.trigger.length>0;text:"“"+modelData.trigger+"”";textFormat:Text.PlainText;color:win.muted;font.pixelSize:11;Layout.fillWidth:true;elide:Text.ElideRight }
                Text { text:modelData.steps.map(root.stepText).join(" · ");textFormat:Text.PlainText;color:win.muted;font.pixelSize:11;Layout.fillWidth:true;wrapMode:Text.Wrap;maximumLineCount:2;elide:Text.ElideRight }
            }
        }
        Text { visible:list.count===0;anchors.centerIn:parent;width:parent.width-30;text:root.say("Бір тіркес — бірнеше әрекет.\nОқу режимін немесе өз сценарийіңізді қосыңыз.","Одна фраза — несколько действий.\nСоздайте режим учёбы или свой сценарий.","One phrase, several actions.\nCreate a study routine or your own.");color:win.muted;font.pixelSize:12;wrapMode:Text.Wrap;horizontalAlignment:Text.AlignHCenter }
        ScrollBar.vertical:SlimScrollBar {}
    }
    Text { visible:win.s.error.length>0;text:win.s.error;color:win.ink;font.pixelSize:11;wrapMode:Text.Wrap;Layout.fillWidth:true }
}
