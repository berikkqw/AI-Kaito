import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
ColumnLayout {
    id:root;spacing:7;property bool editing:false;property string deleteId:""
    function t(kk,ru,en){return win.s.language==="kk"?kk:win.s.language==="ru"?ru:en}
    RowLayout { Layout.fillWidth:true
        Text { text:root.t("Тоқтаған жеріміз","Где остановились","Where we left off");color:win.ink;font.pixelSize:14;font.weight:Font.DemiBold;Layout.fillWidth:true }
        ActionButton { symbol:"check";text:root.t("Күн қорытындысы","Итоги дня","Daily review");onClicked:win.act("daily_review") }
        ActionButton { symbol:root.editing?"close":"plus";text:root.t("Сақтау","Сохранить этап","Save checkpoint");onClicked:root.editing=!root.editing }
        ActionButton { visible:root.editing;symbol:"check";text:win.tr("save");enabled:title.text.trim().length>0&&done.text.trim().length>0;onClicked:{win.act("checkpoint_save",{title:title.text,done:done.text,next:next.text});root.editing=false} }
    }
    Text { text:root.t("Өзіңіз сақтаған жұмыс барысы ғана","Только этапы, сохранённые вами","Only checkpoints you choose to save");font.pixelSize:11;color:win.muted }
    ColumnLayout { visible:root.editing;Layout.fillWidth:true;Layout.fillHeight:true
        RoundedField { id:title;Layout.fillWidth:true;maximumLength:150;placeholderText:root.t("Жоба атауы","Название проекта","Project name") }
        RoundedField { id:done;Layout.fillWidth:true;maximumLength:6000;placeholderText:root.t("Не бітті, қайда тоқтадық?","Что сделано, где остановились?","What is done? Where did you stop?") }
        RoundedField { id:next;Layout.fillWidth:true;maximumLength:6000;placeholderText:root.t("Келесі қадам","Следующий шаг","Next step") }
        Item { Layout.fillHeight:true }
    }
    ListView { visible:!root.editing;Layout.fillWidth:true;Layout.fillHeight:true;clip:true;spacing:7;model:win.s.checkpoints
        delegate:Rectangle { required property var modelData;width:ListView.view.width;height:88;radius:17;color:win.raised
            Column { x:10;y:8;width:parent.width-80;spacing:4
                Text { width:parent.width;text:modelData.title+" · "+modelData.created.slice(0,10);textFormat:Text.PlainText;color:win.ink;font.pixelSize:13;elide:Text.ElideRight }
                Text { width:parent.width;text:modelData.done;textFormat:Text.PlainText;color:win.muted;font.pixelSize:12;elide:Text.ElideRight }
                Text { width:parent.width;text:"→ "+modelData.next;textFormat:Text.PlainText;color:win.ink;font.pixelSize:12;elide:Text.ElideRight }
            }
            Row { anchors.right:parent.right;anchors.rightMargin:5;anchors.verticalCenter:parent.verticalCenter
                ActionButton { symbol:"play";text:root.t("Жалғастыру","Продолжить","Resume");onClicked:win.act("checkpoint_recap",{id:modelData.id}) }
                ActionButton { symbol:root.deleteId===modelData.id?"check":"trash";text:win.tr("delete");onClicked:{if(root.deleteId===modelData.id){win.act("checkpoint_delete",{id:modelData.id});root.deleteId=""}else root.deleteId=modelData.id} }
            }
        }
    }
}
