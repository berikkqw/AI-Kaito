import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as Controls
Controls.TextField {
    id:control
    Layout.minimumWidth:0
    implicitHeight:32
    font.pixelSize:13;selectByMouse:true;hoverEnabled:true
    color:win.ink;placeholderTextColor:win.muted;selectionColor:win.ink;selectedTextColor:win.surface
    leftPadding:12;rightPadding:12;topPadding:6;bottomPadding:6
    background:Rectangle {
        radius:12;color:control.hovered&&!control.activeFocus?win.hoverFill:win.raised
        border.color:control.activeFocus?win.ink:win.line;border.width:1;antialiasing:true
        Behavior on color { ColorAnimation { duration:win.s.reduceMotion?0:120 } }
        Behavior on border.color { ColorAnimation { duration:win.s.reduceMotion?0:120 } }
    }
}
