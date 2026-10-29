import QtQuick
import QtQuick.Controls
Button {
    id: root
    property color accent: "#E4A173"
    property bool primary: false
    implicitHeight: 38
    leftPadding: 16; rightPadding: 16
    scale: down ? 0.96 : 1
    Behavior on scale { NumberAnimation { duration: win.s.reduceMotion?0:100 } }
    contentItem: Text { text: root.text; color: root.primary ? "#211B18" : "#ECEEF2"; font.pixelSize: 13; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter; elide: Text.ElideRight }
    background: Rectangle { color: root.primary ? root.accent : root.hovered ? "#41444D" : "#30333B"; radius: 12; border.color: "#484B54" }
}
