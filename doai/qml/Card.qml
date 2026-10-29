import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
ColumnLayout {
    Text { text:win.s.card; color:win.ink; wrapMode:Text.Wrap; Layout.fillWidth:true; Layout.fillHeight:true }
    ActionButton { text:win.tr("close"); onClicked:win.act("collapse") }
}
