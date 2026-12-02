import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as Controls
Controls.ComboBox {
    Layout.minimumWidth:0
    id:control
    implicitHeight:32
    hoverEnabled:true;focusPolicy:Qt.StrongFocus
    leftPadding:12;rightPadding:30;topPadding:6;bottomPadding:6
    background:Rectangle {
        radius:12;color:control.hovered||control.down?win.hoverFill:win.raised
        border.color:control.activeFocus||control.popup.visible?win.ink:win.line;border.width:1;antialiasing:true
        Behavior on color { ColorAnimation { duration:win.s.reduceMotion?0:120 } }
        Behavior on border.color { ColorAnimation { duration:win.s.reduceMotion?0:120 } }
    }
    contentItem:Text { text:control.displayText;color:win.ink;verticalAlignment:Text.AlignVCenter;font.pixelSize:12;elide:Text.ElideRight;opacity:control.enabled?1:0.45 }
    indicator:Icon {
        x:control.width-width-10;y:(control.height-height)/2;width:14;height:14;name:"down";color:win.muted
        rotation:control.popup.visible?180:0
        Behavior on rotation { NumberAnimation { duration:win.s.reduceMotion?0:140;easing.type:Easing.OutCubic } }
    }
    delegate:Controls.ItemDelegate {
        id:option;required property int index
        width:control.popup.availableWidth;height:32;hoverEnabled:true
        text:control.textAt(index);highlighted:control.highlightedIndex===index
        contentItem:Text { text:option.text;color:win.ink;font.pixelSize:12;verticalAlignment:Text.AlignVCenter;elide:Text.ElideRight;rightPadding:22 }
        background:Rectangle { radius:9;color:option.highlighted||option.hovered?win.hoverFill:option.index===control.currentIndex?win.surface:"transparent";antialiasing:true }
        Icon { visible:option.index===control.currentIndex;name:"check";color:win.ink;width:14;height:14;anchors.right:parent.right;anchors.rightMargin:9;anchors.verticalCenter:parent.verticalCenter }
    }
    popup:Controls.Popup {
        y:control.height+5;width:Math.max(control.width,110);implicitHeight:Math.min(contentItem.implicitHeight+12,224);padding:6
        margins:8
        background:Rectangle { radius:15;color:win.raised;border.color:win.line;border.width:1;antialiasing:true }
        contentItem:ListView { clip:true;spacing:2;implicitHeight:contentHeight;model:control.popup.visible?control.delegateModel:null;currentIndex:control.highlightedIndex;highlightMoveDuration:0;boundsBehavior:Flickable.StopAtBounds;Controls.ScrollIndicator.vertical:Controls.ScrollIndicator {} }
        enter:Transition { NumberAnimation { property:"opacity";from:0;to:1;duration:win.s.reduceMotion?0:100 } }
        exit:Transition { NumberAnimation { property:"opacity";from:1;to:0;duration:win.s.reduceMotion?0:80 } }
    }
}
