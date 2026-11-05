import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
ColumnLayout {
    Text { text:win.tr("safe_mode");color:win.muted;wrapMode:Text.Wrap;Layout.fillWidth:true }
    Repeater { model:win.s.allowedTools
        ActionButton { required property string modelData; text:win.tr("deny")+" · "+modelData; onClicked:win.act("revoke",{tool:modelData}) }
    }
    Item { Layout.fillHeight:true }
}
