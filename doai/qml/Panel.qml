import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
ScrollView {
    id:root; clip:true
    ColumnLayout { width:root.availableWidth; spacing:14
        Text { text:win.s.name; color:win.ink; font.pixelSize:28; font.bold:true }
        Text { text:win.tr("home_hint"); color:win.muted; wrapMode:Text.Wrap; Layout.fillWidth:true }
        RowLayout { ActionButton { text:win.tr("tab_chat"); onClicked:win.act("tab",{tab:"chat"}) } ActionButton { text:win.tr("tab_notes"); onClicked:win.act("tab",{tab:"notes"}) } ActionButton { text:win.tr("tab_timer"); onClicked:win.act("tab",{tab:"timer"}) } }
    }
}
