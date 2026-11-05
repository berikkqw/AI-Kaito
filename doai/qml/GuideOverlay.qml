import QtQuick
import QtQuick.Window
Window {
    readonly property var point:win.s.guide.steps[win.s.guide.index]||({x:0,y:0,width:10,height:10})
    x:point.x-4;y:point.y-4;width:point.width+8;height:point.height+8
    visible:win.s.guide.visible&&win.s.guide.steps.length>0
    color:"transparent"
    flags:Qt.Tool|Qt.FramelessWindowHint|Qt.WindowStaysOnTopHint|Qt.WindowTransparentForInput|Qt.WindowDoesNotAcceptFocus
    Rectangle { anchors.fill:parent;anchors.margins:1;color:"transparent";radius:9;border.color:"white";border.width:3
        Rectangle { anchors.fill:parent;anchors.margins:3;color:"transparent";radius:7;border.color:"black";border.width:2 }
    }
}
