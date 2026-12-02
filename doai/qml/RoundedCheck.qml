import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as Controls
Controls.CheckBox {
    Layout.minimumWidth:0;Layout.fillWidth:true
    id:control
    implicitHeight:32;spacing:10;hoverEnabled:true;focusPolicy:Qt.StrongFocus
    background:Rectangle { radius:10;color:control.hovered?win.hoverFill:"transparent";antialiasing:true
        Behavior on color { ColorAnimation { duration:win.s.reduceMotion?0:120 } }
    }
    indicator:Rectangle {
        x:control.leftPadding+3;y:(control.height-height)/2;width:21;height:21;radius:7;antialiasing:true
        color:control.checked?win.ink:win.raised;border.color:control.activeFocus?win.ink:control.checked?win.ink:win.line;border.width:1
        Icon { anchors.centerIn:parent;width:14;height:14;name:"check";color:win.surface;opacity:control.checked?1:0
            Behavior on opacity { NumberAnimation { duration:win.s.reduceMotion?0:100 } }
        }
        Behavior on color { ColorAnimation { duration:win.s.reduceMotion?0:120 } }
    }
    contentItem:Text {
        text:control.text;textFormat:Text.PlainText;color:win.ink;leftPadding:34;rightPadding:6;wrapMode:Text.Wrap
        verticalAlignment:Text.AlignVCenter;font.pixelSize:12;opacity:control.enabled?1:0.5
    }
}
