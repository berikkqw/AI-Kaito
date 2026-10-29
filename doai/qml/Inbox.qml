import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
ColumnLayout {
    ActionButton { text:win.tr("clear_all");onClicked:win.act("clear_inbox") }
    Repeater { model:win.s.pending
        ActionButton { required property var modelData; Layout.fillWidth:true;text:modelData.text;primary:true;onClicked:win.act("pending_open",{id:modelData.id}) }
    }
    ListView { id:list;Layout.fillWidth:true;Layout.fillHeight:true;clip:true;spacing:8;model:win.s.inbox
        delegate:Rectangle { required property var modelData;width:list.width-6;height:message.implicitHeight+28;radius:16;color:win.raised
            Text { id:message;x:14;y:14;width:parent.width-28;text:modelData.text||win.tr("done_step");color:win.ink;wrapMode:Text.Wrap;maximumLineCount:4;elide:Text.ElideRight }
            TapHandler { onTapped:win.act("inbox_open",{id:modelData.id}) }
        }
        ScrollBar.vertical:ScrollBar {}
    }
    Text { visible:win.s.inbox.length===0;text:win.tr("nothing_here");color:win.muted }
}
