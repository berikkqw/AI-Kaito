import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as Controls
Controls.TextField {
    Layout.minimumWidth:0
    implicitHeight:32
    color:win.ink;placeholderTextColor:win.muted;leftPadding:16;rightPadding:16;topPadding:6;bottomPadding:6
    background:Rectangle { radius:18;color:win.raised;border.color:win.line;border.width:parent.activeFocus?1.2:1 }
}
