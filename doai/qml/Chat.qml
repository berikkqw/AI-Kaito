import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
ColumnLayout {
    RowLayout { Layout.fillWidth:true
        Text { text:win.s.agents.filter(a=>a.id===win.s.activeAgent).map(a=>a.name).join("")||win.s.provider;color:win.ink;font.pixelSize:12;Layout.fillWidth:true }
        ActionButton { text:win.tr("tab_agents");onClicked:win.act("agents") }
    }
    ListView {
        id:chat; Layout.fillWidth:true; Layout.fillHeight:true; clip:true; spacing:10; model:B.chatModel
        onCountChanged: positionViewAtEnd()
        delegate:Rectangle {
            required property var modelData
            width:chat.width-6; height:message.implicitHeight+26; radius:18
            color:modelData.role==="user"?win.ink:win.surface
            Text { id:message; x:14; y:13; width:parent.width-28; text:parent.modelData.text||win.tr("working"); textFormat:Text.PlainText; color:parent.modelData.role==="user"?win.surface:win.ink; font.pixelSize:14; wrapMode:Text.Wrap
            }
        }
        ScrollBar.vertical:ScrollBar {}
    }
    Text { visible:win.s.attachments.length>0; text:win.tr("attached_files")+": "+win.s.attachments.join(", "); color:win.muted; wrapMode:Text.Wrap; Layout.fillWidth:true }
    Image { visible:win.s.attachmentPreview.length>0;source:win.s.attachmentPreview;Layout.fillWidth:true;Layout.preferredHeight:120;fillMode:Image.PreserveAspectFit;asynchronous:true }
    RowLayout {
        ActionButton { text:win.tr("attach"); onClicked:files.open() }
        ActionButton { visible:win.s.attachments.length>0; text:win.tr("cancel"); onClicked:win.act("remove_attachments") }
        ActionButton { text:win.tr("clear_chat"); onClicked:win.act("clear_chat") }
    }
}
