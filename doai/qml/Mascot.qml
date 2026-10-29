import QtQuick
Item {
    id: root
    property string mood: "idle"
    property string accessory: "none"
    property color bodyColor: "#F4F4F2"
    property bool animate: true
    property real gazeX: 0
    property real gazeY: 0
    property bool blinking: false
    property real bounce: 0
    onAnimateChanged: if(!animate) { hop.stop();bounce=0;blinking=false }
    implicitWidth: 40; implicitHeight: 40
    Timer { interval: 3000 + Math.random()*3000; running: root.animate; repeat: true; onTriggered: { root.blinking=true; blinkEnd.restart() } }
    Timer { id: blinkEnd; interval: 125; onTriggered: root.blinking=false }
    onMoodChanged: { if (animate && (mood==="wave" || mood==="attention" || mood==="happy")) hop.restart() }
    SequentialAnimation { id: hop; NumberAnimation { target: root; property:"bounce"; to:-4; duration:160; easing.type:Easing.OutCubic } NumberAnimation { target:root; property:"bounce"; to:0; duration:230; easing.type:Easing.OutBounce } }
    Rectangle {
        id: face
        x: 4; y: 4 + root.bounce; width: parent.width-8; height: parent.height-8
        radius: width*0.34; color: root.bodyColor
        border.color: "#FFFFFF"; border.width: 1
        Row { x: parent.width/2-width/2+(root.mood==="error"?3:root.gazeX*2); y: parent.height*0.38+(root.mood==="thinking"?-2:root.gazeY)
            spacing: face.width*0.22
            Repeater { model: 2
                Rectangle { width: face.width*0.09; height: root.blinking ? 1 : root.mood==="sleepy" ? 2 : root.mood==="attention" ? 7 : 4; radius: 2; color:"#363943"
                    Behavior on height { NumberAnimation { duration:root.animate?100:0 } }
                    rotation: root.mood==="happy" ? (index===0 ? -30 : 30) : 0
                }
            }
        }
        Rectangle { x: parent.width/2-width/2; y:parent.height*0.66; width: root.mood==="speaking" ? 9 : 5; height: root.mood==="speaking" ? 4+root.bounce : 2; radius:3; color:"#7D8491" }
        Rectangle { visible: root.accessory==="glasses"; x:5; y:face.height*0.25; width:face.width-10; height:face.height*0.3; radius:5; color:"transparent"; border.color:"#545B69"; border.width:2 }
        Rectangle { visible: root.accessory==="tymaq"; x:2; y:-2; width:face.width-4; height:face.height*0.23; radius:5; color:"#967257" }
        Rectangle { visible: root.accessory==="headphones"; x:-3; y:face.height*0.2; width:face.width+6; height:face.height*0.55; radius:face.width/2; color:"transparent"; border.color:"#808A9E"; border.width:3 }
    }
    Rectangle { visible: root.mood==="wave"; width:4; height:12; radius:2; color:root.bodyColor; x:root.width-3; y:12; rotation:35+root.bounce*10; transformOrigin:Item.Bottom }
    Row { visible: root.mood==="thinking"; anchors.horizontalCenter:parent.horizontalCenter; y:parent.height-2; spacing:3
        Repeater { model:3; Rectangle { width:3; height:3; radius:2; color:"#E4A173"; opacity:0.8 } }
    }
    SequentialAnimation on bounce { running: root.animate && root.mood==="speaking"; loops:Animation.Infinite
        NumberAnimation { to:2; duration:140 } NumberAnimation { to:-1; duration:180 }
    }
}
