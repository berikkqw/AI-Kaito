import QtQuick
import QtQuick.Controls
Button {
    id:root
    property color accent:win.ink
    property bool primary:false
    property bool iconOnly:true
    property string symbol:win.symbolFor(text)
    implicitWidth:iconOnly?30:Math.max(38,label.implicitWidth+16)
    implicitHeight:30;leftPadding:0;rightPadding:0
    Accessible.name:text
    scale:down?0.96:1
    opacity:enabled?1:0.4
    Behavior on scale { NumberAnimation { duration:win.s.reduceMotion?0:90;easing.type:Easing.OutCubic } }
    contentItem:Item {
        Icon { anchors.centerIn:parent;width:17;height:17;visible:root.iconOnly;name:root.symbol;color:root.primary?win.surface:win.ink }
        Text { id:label;anchors.fill:parent;visible:!root.iconOnly;text:root.text;color:root.primary?win.surface:win.ink;font.pixelSize:11;horizontalAlignment:Text.AlignHCenter;verticalAlignment:Text.AlignVCenter;elide:Text.ElideRight }
    }
    background:Rectangle { color:root.primary?win.ink:win.surface;radius:height/2;border.width:root.hovered?1.2:1;border.color:win.ink }
    CompactTip { visible:root.hovered&&root.text.length>0;text:root.text }
}
