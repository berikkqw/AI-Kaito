import QtQuick
import QtQuick.Controls
Button {
    id:root
    property color accent:win.ink
    property bool primary:false
    implicitHeight:38;leftPadding:16;rightPadding:16
    scale:down?0.96:1
    opacity:enabled?1:0.4
    Behavior on scale { NumberAnimation { duration:win.s.reduceMotion?0:90;easing.type:Easing.OutCubic } }
    contentItem:Text { text:root.text;color:root.primary?win.surface:win.ink;font.pixelSize:12;horizontalAlignment:Text.AlignHCenter;verticalAlignment:Text.AlignVCenter;elide:Text.ElideRight }
    background:Rectangle { color:root.primary?win.ink:win.surface;radius:height/2;border.width:root.hovered?1.2:0.6;border.color:win.ink }
}
