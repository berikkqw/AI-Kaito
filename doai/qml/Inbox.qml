import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
ColumnLayout {
    spacing:7
    ActionButton { visible:win.s.inbox.length>0;Layout.alignment:Qt.AlignRight;text:win.tr("clear_all");onClicked:win.act("clear_inbox") }
    Repeater { model:win.s.pending
        ActionButton { required property var modelData; Layout.fillWidth:true;iconOnly:false;symbol:"inbox";text:modelData.text;primary:true;onClicked:win.act("pending_open",{id:modelData.id}) }
    }
    ListView { id:list;visible:win.s.inbox.length>0;Layout.fillWidth:true;Layout.fillHeight:true;Layout.minimumHeight:0;clip:true;spacing:6;model:win.s.inbox
        delegate:Rectangle { required property var modelData;width:list.width-6;height:message.implicitHeight+28;radius:16;color:rowHover.hovered?win.hoverFill:win.raised;border.color:win.line
            HoverHandler { id:rowHover }
            Behavior on color { ColorAnimation { duration:win.s.reduceMotion?0:120 } }
            Text { id:message;x:14;y:14;width:parent.width-28;text:modelData.text||win.tr("done_step");textFormat:Text.PlainText;color:win.ink;font.pixelSize:12;wrapMode:Text.Wrap;maximumLineCount:4;elide:Text.ElideRight }
            TapHandler { onTapped:win.act("inbox_open",{id:modelData.id}) }
        }
        ScrollBar.vertical:SlimScrollBar {}
    }
    Item { visible:win.s.inbox.length===0;Layout.fillWidth:true;Layout.fillHeight:true
        Column { anchors.centerIn:parent;spacing:8
            Icon { anchors.horizontalCenter:parent.horizontalCenter;width:26;height:26;name:"inbox";color:win.muted }
            Text { anchors.horizontalCenter:parent.horizontalCenter;text:win.tr("nothing_here");color:win.muted;font.pixelSize:12 }
        }
    }
}
