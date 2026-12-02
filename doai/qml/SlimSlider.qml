import QtQuick
import QtQuick.Controls
Slider {
    id:control;implicitHeight:24;leftPadding:7;rightPadding:7;topPadding:0;bottomPadding:0;hoverEnabled:true;focusPolicy:Qt.StrongFocus
    background:Rectangle { x:control.leftPadding;y:(control.height-height)/2;width:control.availableWidth;height:4;radius:2;color:win.line;antialiasing:true
        Rectangle { width:parent.width*control.visualPosition;height:4;radius:2;color:control.enabled?win.ink:win.muted;antialiasing:true }
    }
    handle:Rectangle { x:control.leftPadding+control.visualPosition*(control.availableWidth-width);y:(control.height-height)/2;width:control.pressed||control.hovered||control.activeFocus?13:10;height:width;radius:width/2;color:control.enabled?win.ink:win.muted;visible:control.enabled;antialiasing:true
        Behavior on width { NumberAnimation { duration:win.s.reduceMotion?0:70 } }
    }
}
