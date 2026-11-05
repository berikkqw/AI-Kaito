import QtQuick
import QtQuick.Controls
Button {
    id:root
    property color accent:win.accent
    property bool primary:false
    property bool tinted:false
    property bool iconOnly:true
    property string symbol:win.symbolFor(text)
    readonly property color foreground:primary||tinted?readable(accent):win.ink
    function readable(value){var c=Qt.lighter(value,1),l=c.r*.299+c.g*.587+c.b*.114;return win.dark&&l<.2?"#D0D8E9":!win.dark&&l>.58?Qt.darker(c,1.7):c}
    readonly property int motion:win.s.reduceMotion?0:150
    implicitWidth:iconOnly?30:Math.max(42,label.implicitWidth+26+(symbol.length?22:0))
    implicitHeight:30;leftPadding:0;rightPadding:0
    hoverEnabled:true;focusPolicy:Qt.StrongFocus
    Accessible.name:text
    opacity:enabled?1:0.4
    contentItem:Item {
        scale:root.down?0.94:1
        Behavior on scale { NumberAnimation { duration:root.motion;easing.type:Easing.OutCubic } }
        Row { anchors.centerIn:parent;spacing:6
            Icon { anchors.verticalCenter:parent.verticalCenter;width:["whatsapp","telegram","instagram"].indexOf(root.symbol)>=0?20:18;height:width;visible:root.symbol.length>0;name:root.symbol;color:root.foreground }
            Text { id:label;visible:!root.iconOnly;width:Math.min(implicitWidth,Math.max(0,root.width-24-(root.symbol.length?22:0)));text:root.text;color:root.foreground;font.pixelSize:12;font.weight:Font.Medium;verticalAlignment:Text.AlignVCenter;elide:Text.ElideRight }
        }
    }
    background:Rectangle {
        color:root.primary?win.tint(root.accent,root.down?0.3:root.hovered?0.24:0.17):root.down||root.hovered?win.hoverFill:root.iconOnly?"transparent":win.raised
        radius:Math.min(height/2,root.iconOnly?14:12);antialiasing:true
        border.width:root.activeFocus||root.primary||!root.iconOnly?1:0
        border.color:root.activeFocus?root.accent:root.primary?win.tint(root.accent,0.32):win.line
        Rectangle { anchors.fill:parent;anchors.margins:1.5;radius:Math.max(0,parent.radius-1.5);visible:root.primary;color:"transparent";border.width:2.5;border.color:win.tint(root.accent,.1*(typeof win.lightStrength==="number"?win.lightStrength:.7));antialiasing:true }
        Behavior on color { ColorAnimation { duration:root.motion } }
        Behavior on border.color { ColorAnimation { duration:root.motion } }
    }
    CompactTip { visible:root.hovered&&root.text.length>0;text:root.text }
}
