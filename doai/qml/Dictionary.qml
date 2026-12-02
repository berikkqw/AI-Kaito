import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Item {
    id:root;objectName:"dictionaryPage"
    property bool editing:false
    property string editId:""
    property string deleting:""
    property bool saving:false
    property int submittedRevision:-1
    readonly property var entries:win.s.dictionary||[]
    readonly property string status:win.s.dictionaryStatus||""
    readonly property int revision:win.s.dictionaryRevision||0
    onStatusChanged:if(status.length)saving=false
    onRevisionChanged:if(saving&&revision>submittedRevision){saving=false;editing=false}
    function l(kk,ru,en){return win.s.language==="kk"?kk:win.s.language==="ru"?ru:en}
    function edit(entry){editId=entry?entry.id:"";word.text=entry?entry.word:"";aliases.text=entry?entry.aliases.join(", "):"";editing=true;saving=false;deleting="";word.forceActiveFocus()}
    function save(){if(saving||!word.text.trim())return;submittedRevision=revision;saving=true;win.act("dictionary_action",{action:"save",id:editId,word:word.text,aliases:aliases.text})}
    ColumnLayout { anchors.fill:parent;spacing:7
        RowLayout { Layout.fillWidth:true
            Icon { name:"language";color:win.ink;width:20;height:20 }
            Text { text:root.l("Қазақша жеке сөздік","Личный словарь","Personal vocabulary");color:win.ink;font.pixelSize:14;font.weight:Font.DemiBold;Layout.fillWidth:true }
            ActionButton { symbol:root.editing?"close":"plus";text:root.editing?win.tr("cancel"):root.l("Қосу","Добавить","Add");onClicked:root.editing?root.editing=false:root.edit(null) }
            ActionButton { visible:root.editing;enabled:word.text.trim().length>0&&!root.saving;symbol:"check";text:win.tr("save");primary:true;onClicked:root.save() }
        }
        Text { visible:!root.editing;text:root.l("Адам аттары мен қолданба атаулары. Дыбыс жергілікті танылады.","Имена людей и названия приложений. Распознавание локальное.","People and app names. Speech recognition stays local.");color:win.muted;font.pixelSize:11;wrapMode:Text.Wrap;Layout.fillWidth:true }
        ColumnLayout { visible:root.editing;Layout.fillWidth:true;Layout.fillHeight:true;spacing:6
            RoundedField { id:word;objectName:"dictionaryWord";Layout.fillWidth:true;maximumLength:60;placeholderText:root.l("Дұрыс жазылуы: Берік","Правильно: Берік","Correct spelling: Berik");onAccepted:root.save() }
            Text { text:root.l("Кайто қалай қате таниды? Үтірмен бөліңіз.","Как Кайто распознаёт неправильно? Через запятую.","How does Kaito mishear it? Separate aliases with commas.");color:win.muted;font.pixelSize:11;Layout.fillWidth:true;wrapMode:Text.Wrap }
            ScrollView { Layout.fillWidth:true;Layout.fillHeight:true;Layout.minimumHeight:45;clip:true
                TextArea { id:aliases;objectName:"dictionaryAliases";color:win.ink;font.pixelSize:13;padding:10;wrapMode:TextEdit.Wrap;selectByMouse:true;placeholderTextColor:win.muted;placeholderText:root.l("Мысалы: Бәрік, Берек","Например: Бәрік, Берек","For example: Bereek, Berick");onTextChanged:if(text.length>366)text=text.slice(0,366);background:Rectangle { radius:14;color:win.raised;border.color:aliases.activeFocus?win.muted:win.line } }
            }
            Text { text:root.l("Нұсқалар міндетті емес. Тек атаулар түзетіледі; бұйрық пен «ашпа» өзгермейді.","Варианты необязательны. Исправляются только названия; команды и отрицания не меняются.","Aliases are optional. Only names are corrected; commands and negation stay unchanged.");color:win.muted;font.pixelSize:11;wrapMode:Text.Wrap;Layout.fillWidth:true }
        }
        ListView { id:list;visible:!root.editing;Layout.fillWidth:true;Layout.fillHeight:true;Layout.minimumHeight:0;clip:true;spacing:5;model:root.entries
            ScrollBar.vertical:SlimScrollBar {}
            delegate:Rectangle { required property var modelData;width:list.width-4;height:row.implicitHeight+16;radius:14;color:win.raised;border.color:win.line
                RowLayout { id:row;x:9;y:8;width:parent.width-18;spacing:5
                    ColumnLayout { Layout.fillWidth:true;spacing:3
                        Text { text:modelData.word;textFormat:Text.PlainText;color:win.ink;font.pixelSize:13;font.weight:Font.Medium;Layout.fillWidth:true;elide:Text.ElideRight }
                        Text { visible:modelData.aliases.length>0;text:modelData.aliases.join(" · ");textFormat:Text.PlainText;color:win.muted;font.pixelSize:11;Layout.fillWidth:true;elide:Text.ElideRight }
                    }
                    ActionButton { visible:root.deleting!==modelData.id;symbol:"pen";text:root.l("Өңдеу","Изменить","Edit");onClicked:root.edit(modelData) }
                    ActionButton { symbol:root.deleting===modelData.id?"check":"trash";primary:root.deleting===modelData.id;text:root.deleting===modelData.id?root.l("Өшіруді растау","Подтвердить удаление","Confirm deletion"):win.tr("delete");onClicked:{if(root.deleting!==modelData.id){root.deleting=modelData.id;return}win.act("dictionary_action",{action:"delete",id:modelData.id});root.deleting=""} }
                    ActionButton { visible:root.deleting===modelData.id;symbol:"close";text:win.tr("cancel");onClicked:root.deleting="" }
                }
            }
            Text { anchors.centerIn:parent;visible:list.count===0;text:root.l("Алғашқы сөзді + арқылы қосыңыз","Добавьте первое слово через +","Add your first word with +");color:win.muted;font.pixelSize:12 }
        }
        Text { visible:root.status.length>0;text:root.status;color:win.ink;font.pixelSize:11;Layout.fillWidth:true;wrapMode:Text.Wrap }
    }
}
