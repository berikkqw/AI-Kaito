import QtQuick
import QtQuick.Shapes
Item {
    id:root
    property string mood:"idle"
    property string skin:"orbit"
    property string accessory:"none"
    property color bodyColor:"white"
    property bool animate:true
    property real gazeX:0
    property real gazeY:0
    property bool blink:false
    property real breath:0
    implicitWidth:40;implicitHeight:40
    Timer { interval:4200;repeat:true;running:root.animate;onTriggered:{root.blink=true;blinkEnd.restart()} }
    Timer { id:blinkEnd;interval:130;onTriggered:root.blink=false }
    onAnimateChanged:if(!animate) { breath=0;blink=false }
    Item { width:40;height:40;scale:Math.min(root.width,root.height)/40;transformOrigin:Item.TopLeft
        Shape { anchors.fill:parent;preferredRendererType:Shape.CurveRenderer
            ShapePath { strokeColor:win.ink;strokeWidth:1.3;fillColor:"transparent";capStyle:ShapePath.RoundCap
                PathSvg { path:root.skin==="ribbon"?"M20 3 C36 1 39 17 24 21 C9 25 4 38 20 37 C35 36 35 24 20 20 C5 16 4 4 20 3":root.skin==="seed"?"M20 3 C39 13 37 33 22 37 C5 36 2 18 20 3 M20 12 Q11 21 20 29":"M4 17 C8 4 28 2 35 15 C43 28 24 39 10 32 C-1 26 6 10 22 10 C38 10 37 28 22 30" }
            }
        }
        Rectangle { x:15+root.gazeX*2;y:16+root.gazeY; width:10;height:root.blink||root.mood==="sleepy"?2:root.mood==="speaking"?8+root.breath:8;radius:5;color:win.ink
            Behavior on height { NumberAnimation { duration:root.animate?100:0 } }
            Rectangle { x:6;y:1;width:2;height:2;radius:1;color:win.surface;visible:!root.blink }
        }
        Rectangle { x:31;y:4+root.breath;width:4;height:4;radius:2;color:win.ink }
    }
    SequentialAnimation on breath { running:root.animate&&(root.mood==="speaking"||root.mood==="thinking"||root.mood==="listening");loops:Animation.Infinite
        NumberAnimation { to:2;duration:240;easing.type:Easing.InOutSine } NumberAnimation { to:0;duration:240;easing.type:Easing.InOutSine }
    }
}
