import QtQuick
import QtQuick.Controls as Controls
Controls.TextField {
    implicitHeight:42
    color:win.ink;placeholderTextColor:win.ink;leftPadding:16;rightPadding:16;topPadding:10;bottomPadding:10
    background:Rectangle { radius:18;color:win.surface;border.color:win.ink;border.width:parent.activeFocus?1.2:0.5 }
}
