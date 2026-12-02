import QtQuick
import QtQuick.Controls
Button {
    id:tile
    property string symbol:""
    property string subtitle:""
    property bool active:false
    property color iconColor:symbol==="binance"?"#F0B90B":win.sectionColor(symbol)
    hoverEnabled:true
    focusPolicy:Qt.StrongFocus
    Accessible.name:text
    Accessible.description:subtitle
    implicitWidth:48;implicitHeight:48;padding:0
    background:Rectangle {
        radius:Math.min(win.corner,16)
        color:tile.down?win.hoverFill:tile.active?win.tint(tile.iconColor,win.dark?.20:.12):tile.hovered?win.hoverFill:win.raised
        border.width:1
        border.color:tile.activeFocus?tile.iconColor:tile.active?win.tint(tile.iconColor,.42):win.line
        antialiasing:true
        Behavior on color { ColorAnimation { duration:win.s.reduceMotion?0:160 } }
        Behavior on border.color { ColorAnimation { duration:win.s.reduceMotion?0:160 } }
    }
    contentItem:Item {
        Icon { anchors.centerIn:parent;name:tile.symbol;width:22;height:22;color:tile.iconColor }
    }
    CompactTip { visible:(tile.hovered||tile.activeFocus)&&tile.text.length>0;text:tile.text+(tile.subtitle.length?"\n"+tile.subtitle:"") }
    scale:down?.96:1
    Behavior on scale { NumberAnimation { duration:win.s.reduceMotion?0:140;easing.type:Easing.OutCubic } }
}
