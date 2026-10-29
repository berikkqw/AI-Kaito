import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as Controls
Controls.CheckBox {
    Layout.minimumWidth:0;Layout.fillWidth:true
    id:control
    spacing:10
    indicator:Rectangle {
        x:control.leftPadding;y:(control.height-height)/2;width:26;height:26;radius:13
        color:control.checked?win.ink:win.surface;border.color:win.ink;border.width:0.8
        Rectangle { anchors.centerIn:parent;width:10;height:10;radius:5;color:win.surface;visible:control.checked }
    }
    contentItem:Text {
        text:control.text;color:win.ink;leftPadding:36;wrapMode:Text.Wrap
        verticalAlignment:Text.AlignVCenter;font.pixelSize:12;opacity:control.enabled?1:0.5
    }
}
