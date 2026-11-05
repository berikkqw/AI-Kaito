import QtQuick
import QtQuick.Controls as Controls
Controls.SpinBox {
    id:control
    implicitWidth:112;implicitHeight:34
    leftPadding:34;rightPadding:34
    editable:true
    font.pixelSize:12
    contentItem:TextInput {
        text:control.displayText;font:control.font;color:win.ink
        horizontalAlignment:Text.AlignHCenter;verticalAlignment:Text.AlignVCenter
        readOnly:!control.editable;validator:control.validator;inputMethodHints:control.inputMethodHints
        selectByMouse:true;selectionColor:win.ink;selectedTextColor:win.surface
    }
    background:Rectangle { radius:14;color:win.raised;border.width:1;border.color:control.activeFocus?win.muted:win.line }
    up.indicator:Rectangle {
        x:control.width-width-3;y:3;width:28;height:control.height-6;radius:11
        color:control.up.pressed||control.up.hovered?win.hoverFill:"transparent"
        opacity:control.enabled&&control.value<control.to?1:0.3
        Icon { anchors.centerIn:parent;width:14;height:14;name:"plus";color:win.ink }
    }
    down.indicator:Rectangle {
        x:3;y:3;width:28;height:control.height-6;radius:11
        color:control.down.pressed||control.down.hovered?win.hoverFill:"transparent"
        opacity:control.enabled&&control.value>control.from?1:0.3
        Rectangle { anchors.centerIn:parent;width:10;height:1.5;radius:0.75;color:win.ink }
    }
}
