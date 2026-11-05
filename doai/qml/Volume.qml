import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
ColumnLayout {
    Text { text:win.tr("volume")+" · "+Math.round(volume.value)+"%";color:win.ink;font.pixelSize:26 }
    Slider { id:volume;from:0;to:100;value:B.volumeState.value;Layout.fillWidth:true;onPressedChanged:if(!pressed)win.act("volume_set",{value:value}) }
    RoundedCheck { text:win.tr("mute");checked:B.volumeState.muted;onToggled:win.act("volume_set",{muted:checked}) }
    Item { Layout.fillHeight:true }
}
