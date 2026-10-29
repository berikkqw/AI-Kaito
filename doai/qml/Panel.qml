import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
Item {
    id:root
    Loader { anchors.fill:parent; visible:win.s.tab!=="home"; source:({chat:"Chat.qml",notes:"Notes.qml",claude:"Claude.qml",timer:"TimerTab.qml",music:"Music.qml",inbox:"Inbox.qml",clipboard:"Clipboard.qml"})[win.s.tab]||"" }
    ColumnLayout { anchors.fill:parent; visible:win.s.tab==="home"; spacing:14
        Text { text:win.s.name; color:win.ink; font.pixelSize:28; font.bold:true }
        Text { text:win.tr("home_hint"); color:win.muted; wrapMode:Text.Wrap; Layout.fillWidth:true }
        RowLayout { ActionButton { text:win.tr("tab_chat"); onClicked:win.act("tab",{tab:"chat"}) } ActionButton { text:win.tr("tab_notes"); onClicked:win.act("tab",{tab:"notes"}) } ActionButton { text:win.tr("tab_timer"); onClicked:win.act("tab",{tab:"timer"}) } }
        Item { Layout.fillHeight:true }
    }
}
