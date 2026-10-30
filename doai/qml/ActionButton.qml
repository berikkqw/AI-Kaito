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
    opacity:enabled?1:0.4
    contentItem:Item {
        Row { anchors.centerIn:parent;spacing:6
            Icon { anchors.verticalCenter:parent.verticalCenter;width:["whatsapp","telegram","instagram"].indexOf(root.symbol)>=0?20:18;height:width;visible:root.symbol.length>0;name:root.symbol;color:root.primary?win.surface:win.ink }
            Text { id:label;visible:!root.iconOnly;width:Math.min(implicitWidth,Math.max(0,root.width-24-(root.symbol.length?22:0)));text:root.text;color:root.primary?win.surface:win.ink;font.pixelSize:12;verticalAlignment:Text.AlignVCenter;elide:Text.ElideRight }
        }
    }
    background:Rectangle { color:root.primary?win.ink:root.down||root.hovered?win.hoverFill:root.iconOnly?"transparent":win.raised;radius:height/2;border.width:root.activeFocus?1:0;border.color:win.muted }
    CompactTip { visible:root.hovered&&root.text.length>0;text:root.text }
}
