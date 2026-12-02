import QtQuick
import QtQuick.Controls
Button {
    id:root
    property string symbol:""
    property color accent:win.ink
    property real magnification:1
    property bool primary:false
    property bool unread:false
    readonly property bool social:["whatsapp","instagram","telegram"].indexOf(symbol)>=0
    hoverEnabled:true
    focusPolicy:Qt.StrongFocus
    Accessible.name:text
    padding:0
    contentItem:Item {
        Item {
            id:art
            objectName:"dockArtwork"
            anchors.centerIn:parent;width:parent.width;height:parent.height
            transformOrigin:Item.Center
            scale:root.down?.92:root.magnification
            Behavior on scale { NumberAnimation { duration:win.s.reduceMotion?0:180;easing.type:Easing.OutCubic } }
            Image { anchors.centerIn:parent;width:Math.min(25,root.width-4);height:width;visible:root.social;source:root.social?"../ui/icons/"+root.symbol+"-color.svg":"";sourceSize.width:80;sourceSize.height:80 }
            Icon { anchors.centerIn:parent;width:root.symbol==="music"?Math.min(25,root.width-4):21;height:width;visible:!root.social;name:root.symbol;color:root.accent }
            Rectangle { visible:root.unread;anchors.right:parent.right;anchors.top:parent.top;width:5;height:5;radius:3;color:win.positive }
        }
    }
    background:Rectangle {
        radius:8;color:root.hovered||root.activeFocus?win.tint(win.ink,.10):"transparent"
        border.width:root.activeFocus?1:0;border.color:win.accent
        Rectangle { visible:root.primary;anchors.bottom:parent.bottom;anchors.horizontalCenter:parent.horizontalCenter;width:3;height:3;radius:2;color:win.ink }
        Behavior on color { ColorAnimation { duration:win.s.reduceMotion?0:160 } }
    }
    CompactTip { visible:root.hovered;text:root.text }
}
