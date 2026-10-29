import QtQuick
import QtQuick.Controls
Button {
    id:root
    property color accent:win.ink
    property bool primary:false
    property bool iconOnly:true
    property string symbol:win.symbolFor(text)
    implicitWidth:iconOnly?30:Math.max(42,label.implicitWidth+26+(symbol.length?22:0))
    implicitHeight:30;leftPadding:0;rightPadding:0
    Accessible.name:text
    scale:down?0.97:1;opacity:enabled?1:0.4
    Behavior on scale { NumberAnimation { duration:win.s.reduceMotion?0:90;easing.type:Easing.OutCubic } }
    contentItem:Item {
        Row { anchors.centerIn:parent;spacing:6
            Icon { anchors.verticalCenter:parent.verticalCenter;width:16;height:16;visible:root.symbol.length>0;name:root.symbol;color:root.primary?win.surface:win.ink }
            Text { id:label;visible:!root.iconOnly;width:Math.min(implicitWidth,Math.max(0,root.width-24-(root.symbol.length?22:0)));text:root.text;color:root.primary?win.surface:win.ink;font.pixelSize:11;verticalAlignment:Text.AlignVCenter;elide:Text.ElideRight }
        }
    }
    background:Rectangle { color:root.primary?win.ink:root.hovered?win.hoverFill:root.iconOnly?"transparent":win.raised;radius:height/2;border.width:root.activeFocus?1:0;border.color:win.muted }
    CompactTip { visible:root.hovered&&root.text.length>0;text:root.text }
}
