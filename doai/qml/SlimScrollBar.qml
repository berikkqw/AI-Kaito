import QtQuick
import QtQuick.Controls

// Thin monochrome scrollbar shared by every list; fades out when idle.
ScrollBar {
    id:control
    minimumSize:0.12;padding:2
    background:null
    contentItem:Rectangle {
        implicitWidth:4;implicitHeight:4;radius:2;antialiasing:true
        color:control.pressed?win.ink:win.muted
        opacity:control.policy===ScrollBar.AlwaysOn||(control.active&&control.size<1.0)?(control.pressed||control.hovered?0.85:0.5):0
        Behavior on opacity { NumberAnimation { duration:win.s.reduceMotion?0:160 } }
        Behavior on color { ColorAnimation { duration:win.s.reduceMotion?0:120 } }
    }
}
