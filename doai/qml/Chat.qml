import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
ColumnLayout {
    ListView {
        id:chat; Layout.fillWidth:true; Layout.fillHeight:true; clip:true; spacing:10; model:win.s.messages
        onCountChanged: positionViewAtEnd()
        delegate:Rectangle {
            required property var modelData
            width:chat.width-6; height:message.implicitHeight+26; radius:18
            color:modelData.role==="user"?(win.dark?"#303944":"#E7E9EF"):win.raised
            Text { id:message; x:14; y:13; width:parent.width-28; text:parent.modelData.text||win.tr("working"); textFormat:Text.PlainText; color:win.ink; font.pixelSize:14; wrapMode:Text.Wrap }
        }
        ScrollBar.vertical:ScrollBar {}
    }
    Text { visible:win.s.attachments.length>0; text:win.tr("attached_files")+": "+win.s.attachments.join(", "); color:win.muted; wrapMode:Text.Wrap; Layout.fillWidth:true }
    RowLayout {
        ActionButton { text:win.tr("attach"); onClicked:files.open() }
        ActionButton { visible:win.s.attachments.length>0; text:win.tr("cancel"); onClicked:win.act("remove_attachments") }
        ActionButton { text:win.tr("clear_chat"); onClicked:win.act("clear_chat") }
    }
}
