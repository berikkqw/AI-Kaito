import QtQuick
import QtQuick.Controls
Slider {
    id:control;implicitHeight:18;leftPadding:6;rightPadding:6;topPadding:0;bottomPadding:0
    background:Rectangle { x:control.leftPadding;y:(control.height-height)/2;width:control.availableWidth;height:2;radius:1;color:win.line
        Rectangle { width:parent.width*control.visualPosition;height:2;radius:1;color:control.enabled?win.ink:win.muted }
    }
    handle:Rectangle { x:control.leftPadding+control.visualPosition*(control.availableWidth-width);y:(control.height-height)/2;width:control.pressed?12:9;height:width;radius:width/2;color:control.enabled?win.ink:win.muted;visible:control.enabled
        Behavior on width { NumberAnimation { duration:win.s.reduceMotion?0:70 } }
    }
}
