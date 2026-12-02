import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
ColumnLayout {
    id:root;spacing:5;property bool editing:false;property string editId:"";property var days:[]
    RowLayout { Layout.fillWidth:true
        Text { text:win.t("Будильник","Будильник","Alarms");color:win.ink;Layout.fillWidth:true }
        ActionButton { symbol:"personal";text:win.t("Жоспар","План","Plan");onClicked:win.act("personal") }
        ActionButton { visible:win.s.utilities.ringing.length>0;symbol:"stop";text:win.tr("stop");primary:true;onClicked:win.act("alarm_stop") }
        ActionButton { symbol:root.editing?"close":"plus";text:win.tr("add");onClicked:{root.editing=!root.editing;root.editId="";title.text="";clock.text="08:00";root.days=[]} }
    }
    ColumnLayout { visible:root.editing;Layout.fillWidth:true;spacing:5
        RowLayout { Layout.fillWidth:true
            RoundedField { id:title;Layout.fillWidth:true;placeholderText:win.t("Атауы","Название","Name") }
            RoundedField { id:clock;Layout.preferredWidth:65;text:"08:00";inputMask:"99:99" }
        }
        RowLayout { Layout.fillWidth:true;spacing:3
            Repeater { model:win.s.language==="kk"?["Дс","Сс","Ср","Бс","Жм","Сб","Жс"]:win.s.language==="ru"?["Пн","Вт","Ср","Чт","Пт","Сб","Вс"]:["Mo","Tu","We","Th","Fr","Sa","Su"]
                Button { required property int index;required property string modelData;Layout.fillWidth:true;text:modelData;checkable:true;checked:root.days.indexOf(index)>=0;onClicked:{var a=root.days.slice();var i=a.indexOf(index);if(i>=0)a.splice(i,1);else a.push(index);root.days=a} }
            }
        }
        ActionButton { symbol:"check";iconOnly:false;text:win.tr("save");enabled:title.text.trim().length>0;onClicked:{win.act("alarm_save",{id:root.editId,title:title.text,time:clock.text,days:root.days});if(!win.s.utilities.error)root.editing=false} }
    }
    Text { visible:!!win.s.utilities.error;text:win.s.utilities.error;color:win.negative;Layout.fillWidth:true;wrapMode:Text.Wrap }
    ListView { visible:!root.editing;Layout.fillWidth:true;Layout.fillHeight:true;clip:true;spacing:4;model:win.s.utilities.alarms
        delegate:Rectangle { required property var modelData;width:ListView.view.width;height:58;radius:12;color:win.raised
            RowLayout { anchors.fill:parent;anchors.margins:5
                ActionButton { symbol:"alarms";primary:modelData.enabled;text:win.t("Қосу/өшіру","Включить/выключить","Enable/disable");onClicked:win.act("alarm_toggle",{id:modelData.id}) }
                ColumnLayout { Layout.fillWidth:true;spacing:1
                    Text { Layout.fillWidth:true;text:modelData.time+" · "+modelData.title;color:win.ink;elide:Text.ElideRight }
                    Text { Layout.fillWidth:true;text:(modelData.days.length?modelData.days.map(function(d){return ["Mo","Tu","We","Th","Fr","Sa","Su"][d]}).join(" "):modelData.date)+(modelData.taskTitle?" · "+modelData.taskTitle:"");color:win.muted;font.pixelSize:10;elide:Text.ElideRight }
                }
                ActionButton { symbol:"pen";text:win.tr("edit");onClicked:{root.editId=modelData.id;title.text=modelData.title;clock.text=modelData.time;root.days=modelData.days;root.editing=true} }
                ActionButton { symbol:"trash";text:win.tr("delete");onClicked:win.act("alarm_delete",{id:modelData.id}) }
            }
        }
    }
}
