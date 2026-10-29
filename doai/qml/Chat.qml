import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
ColumnLayout {
    spacing:4
    ListView {
        id:chat;Layout.fillWidth:true;Layout.fillHeight:true;Layout.minimumHeight:0;clip:true;spacing:5;model:B.chatModel
        onCountChanged:positionViewAtEnd()
        delegate:Rectangle {
            required property var modelData
            width:chat.width-4;height:message.implicitHeight+14;radius:12;color:modelData.role==="user"?win.ink:win.surface
            Text { id:message;x:8;y:7;width:parent.width-16;text:parent.modelData.text||"…";textFormat:Text.PlainText;color:parent.modelData.role==="user"?win.surface:win.ink;font.pixelSize:12;wrapMode:Text.Wrap }
        }
        ScrollBar.vertical:ScrollBar {}
    }
    RowLayout {
        ActionButton { symbol:"paperclip";iconOnly:false;text:win.tr("attach");onClicked:files.open() }
        ActionButton { visible:win.s.attachments.length>0;symbol:"close";text:win.tr("cancel");onClicked:win.act("remove_attachments") }
        Text { visible:win.s.attachments.length>0;text:win.s.attachments.length;color:win.ink;font.pixelSize:11 }
        Item { Layout.fillWidth:true }
        ActionButton { symbol:"trash";iconOnly:false;text:win.tr("clear_chat");onClicked:win.act("clear_chat") }
    }
}
