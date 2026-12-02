import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
ColumnLayout {
    spacing:6
    Text { text:win.tr("safe_mode");color:win.muted;font.pixelSize:12;wrapMode:Text.Wrap;Layout.fillWidth:true }
    Repeater { model:win.s.allowedTools
        ActionButton { required property string modelData; iconOnly:false; symbol:"close"; text:win.tr("deny")+" · "+modelData; onClicked:win.act("revoke",{tool:modelData}) }
    }
    Item { Layout.fillHeight:true }
}
