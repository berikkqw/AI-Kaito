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
    readonly property bool live:animate&&visible
    readonly property bool face:skin==="cat"||skin==="ghost"||skin==="moth"||skin==="nova"
    readonly property var outlines:({
        orbit:"M4 17 C8 4 28 2 35 15 C43 28 24 39 10 32 C-1 26 6 10 22 10 C38 10 37 28 22 30",
        seed:"M20 3 C39 13 37 33 22 37 C5 36 2 18 20 3 M20 12 Q11 21 20 29",
        ribbon:"M20 3 C36 1 39 17 24 21 C9 25 4 38 20 37 C35 36 35 24 20 20 C5 16 4 4 20 3",
        cat:"M6 18 L5 5 L15 11 Q20 9 25 11 L35 5 L34 18 C39 37 1 37 6 18 Z M3 23 H10 M30 23 H37",
        ghost:"M7 35 V17 C7 -1 33 -1 33 17 V35 L27 31 L20 36 L13 31 Z",
        moth:"M20 17 C-1 -5 0 27 14 25 C3 33 14 41 20 26 C26 41 37 33 26 25 C40 27 41 -5 20 17 M17 11 L14 6 M23 11 L26 6",
        nova:"M20 2 Q24 14 37 12 Q29 20 34 33 Q20 28 6 33 Q11 20 3 12 Q16 14 20 2 Z"
    })
    implicitWidth:40;implicitHeight:40
    Timer { interval:4100;repeat:true;running:root.live;onTriggered:{root.blink=true;blinkEnd.restart()} }
    Timer { id:blinkEnd;interval:120;onTriggered:root.blink=false }
    onLiveChanged:if(!live){breath=0;blink=false}
    Item { width:40;height:40;scale:Math.min(root.width,root.height)/40;transformOrigin:Item.TopLeft
        Shape { anchors.fill:parent;preferredRendererType:Shape.CurveRenderer
            ShapePath { strokeColor:win.ink;strokeWidth:1.5;fillColor:"transparent";capStyle:ShapePath.RoundCap;joinStyle:ShapePath.RoundJoin
                PathSvg { path:root.outlines[root.skin]||root.outlines.orbit }
            }
        }
        Row { visible:root.face;x:12+root.gazeX;y:root.skin==="ghost"?17:18;spacing:9
            Repeater { model:2
                Rectangle { width:3;height:root.blink||root.mood==="sleepy"?1:4;radius:2;color:win.ink
                    Behavior on height { NumberAnimation { duration:root.live?90:0 } }
                }
            }
        }
        Rectangle { visible:root.face;x:18;y:25;width:4;height:root.mood==="speaking"?2+root.breath*2:1.5;radius:2;color:win.ink }
        Rectangle { visible:!root.face;x:15+root.gazeX*2;y:16+root.gazeY;width:10;height:root.blink||root.mood==="sleepy"?2:root.mood==="speaking"?8+root.breath:8;radius:5;color:win.ink
            Behavior on height { NumberAnimation { duration:root.live?100:0 } }
            Rectangle { x:6;y:1;width:2;height:2;radius:1;color:win.surface;visible:!root.blink }
        }
        Rectangle { visible:!root.face;x:31;y:4+root.breath;width:4;height:4;radius:2;color:win.ink }
    }
    SequentialAnimation on breath { running:root.live&&(root.mood==="speaking"||root.mood==="thinking"||root.mood==="listening");loops:Animation.Infinite
        NumberAnimation { to:2;duration:240;easing.type:Easing.InOutSine } NumberAnimation { to:0;duration:240;easing.type:Easing.InOutSine }
    }
}
