import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
ColumnLayout {
    id:root;spacing:12
    readonly property bool muted:!!B.volumeState.muted
    Rectangle { Layout.fillWidth:true;Layout.preferredHeight:92;radius:20;color:win.raised;border.color:win.line
        RowLayout { anchors.fill:parent;anchors.margins:16;spacing:14
            Rectangle { Layout.preferredWidth:44;Layout.preferredHeight:44;radius:22;color:win.hoverFill
                Icon { anchors.centerIn:parent;width:22;height:22;name:"volume";color:root.muted?win.muted:win.ink }
            }
            ColumnLayout { Layout.fillWidth:true;spacing:1
                Text { text:win.tr("volume");color:win.muted;font.pixelSize:11;font.letterSpacing:1;elide:Text.ElideRight;Layout.fillWidth:true }
                Text { text:Math.round(volume.value)+"%";color:root.muted?win.muted:win.ink;font.pixelSize:30;font.weight:Font.Light }
            }
        }
    }
    SlimSlider { id:volume;from:0;to:100;Layout.fillWidth:true;onMoved:win.act("volume_set",{value:value})
        Binding { target:volume;property:"value";value:B.volumeState.value;when:!volume.pressed;restoreMode:Binding.RestoreNone }
    }
    RoundedCheck { text:win.tr("mute");checked:B.volumeState.muted;onToggled:win.act("volume_set",{muted:checked}) }
    Item { Layout.fillHeight:true }
}
