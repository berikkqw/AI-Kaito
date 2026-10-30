import QtQuick
import QtQuick.Shapes

// Original Do AI characters. Every detail is drawn at the current device scale.
Item {
    id: root
    property string mood: "idle"
    property string skin: "orbit"
    property string accessory: "none"
    property color bodyColor: "white"
    property color inkColor: win.ink
    property color surfaceColor: win.surface
    property bool animate: true
    property real gazeX: 0
    property real gazeY: 0
    property real speechLevel: 0
    property int reactionSerial: 0
    property bool blink: false
    property real breath: 0
    property real chuckle: 0
    property real nudge: 0
    property int blinkCount: 0
    readonly property bool live: animate && visible
    readonly property bool face: skin === "cat" || skin === "ghost" || skin === "moth" || skin === "nova"
    readonly property bool delighted: mood === "happy" || mood === "laughing"
    readonly property bool offended: mood === "offended"
    readonly property bool sleepy: mood === "sleepy"
    readonly property bool speaking: mood === "speaking"
    readonly property real lookX: Math.max(-1, Math.min(1, gazeX))
    readonly property real lookY: Math.max(-1, Math.min(1, gazeY))
    readonly property real voice: Math.max(0, Math.min(1, speechLevel))
    property real mouthLevel: voice
    property real eyeX: lookX
    property real eyeY: lookY
    readonly property var outlines: ({
        orbit: "M4 17 C8 4 28 2 35 15 C43 28 24 39 10 32 C-1 26 6 10 22 10 C38 10 37 28 22 30",
        seed: "M20 3 C39 13 37 33 22 37 C5 36 2 18 20 3 M20 12 Q11 21 20 29",
        ribbon: "M20 3 C36 1 39 17 24 21 C9 25 4 38 20 37 C35 36 35 24 20 20 C5 16 4 4 20 3",
        cat: "M6 18 L5 5 L15 11 Q20 9 25 11 L35 5 L34 18 C39 37 1 37 6 18 Z M3 23 H10 M30 23 H37",
        ghost: "M7 35 V17 C7 -1 33 -1 33 17 V35 L27 31 L20 36 L13 31 Z",
        moth: "M20 17 C-1 -5 0 27 14 25 C3 33 14 41 20 26 C26 41 37 33 26 25 C40 27 41 -5 20 17 M17 11 L14 6 M23 11 L26 6",
        nova: "M20 2 Q24 14 37 12 Q29 20 34 33 Q20 28 6 33 Q11 20 3 12 Q16 14 20 2 Z"
    })
    implicitWidth: 40
    implicitHeight: 40

    Behavior on eyeX { NumberAnimation { duration: root.live ? 100 : 0; easing.type: Easing.OutCubic } }
    Behavior on eyeY { NumberAnimation { duration: root.live ? 100 : 0; easing.type: Easing.OutCubic } }
    Behavior on mouthLevel { NumberAnimation { duration: root.live ? 55 : 0 } }

    Timer {
        id: blinkTimer
        interval: root.blinkCount % 3 === 2 ? 5700 : 3900
        repeat: true
        running: root.live
        onTriggered: { root.blink = true; root.blinkCount++; blinkEnd.restart() }
    }
    Timer { id: blinkEnd; interval: 125; onTriggered: root.blink = false }
    onLiveChanged: {
        if (!live) {
            blinkEnd.stop()
            pokeMotion.stop()
            breath = 0
            chuckle = 0
            nudge = 0
            blink = false
        }
    }
    onReactionSerialChanged: if (live) pokeMotion.restart()
    onMoodChanged: if (live && mood === "offended") pokeMotion.restart()

    Item {
        id: drawing
        width: 40
        height: 40
        anchors.centerIn: parent
        scale: Math.min(root.width, root.height) / 44
        rotation: root.nudge + (root.offended ? -root.eyeX * 5 : root.mood === "listening" ? root.eyeX * 3 : root.mood === "wave" ? -7 : 0)
        transform: [
            Translate { y: root.mood === "laughing" ? -root.chuckle * 1.2 : -root.breath * 0.45 },
            Scale { origin.x: 20; origin.y: 31; xScale: 1 + root.breath * 0.009; yScale: 1 - root.breath * 0.013 + root.chuckle * 0.025 }
        ]
        Behavior on rotation { enabled: !pokeMotion.running; NumberAnimation { duration: root.live ? 180 : 0; easing.type: Easing.OutCubic } }

        Shape {
            anchors.fill: parent
            preferredRendererType: Shape.CurveRenderer
            ShapePath {
                strokeColor: root.inkColor
                strokeWidth: 1.5
                fillColor: "transparent"
                capStyle: ShapePath.RoundCap
                joinStyle: ShapePath.RoundJoin
                PathSvg { path: root.outlines[root.skin] || root.outlines.orbit }
            }
        }

        // Eyes follow the cursor in both axes; the head leans in while listening.
        Item {
            visible: root.face
            x: root.eyeX * 2.1
            y: root.eyeY * 1.5
            width: 40
            height: 40
            Repeater {
                model: 2
                Item {
                    required property int index
                    x: index === 0 ? 11.7 : 24.7
                    y: root.skin === "ghost" ? 16.5 : 17.5
                    width: 3.6
                    height: 5
                    Rectangle {
                        anchors.centerIn: parent
                        width: root.mood === "listening" ? 3.8 : 3.3
                        height: root.blink || root.sleepy ? 1 : root.offended ? 2.4 : root.mood === "listening" ? 5.5 : 4.4
                        radius: width / 2
                        color: root.inkColor
                        antialiasing: true
                        visible: !root.delighted
                        Behavior on height { NumberAnimation { duration: root.live ? 85 : 0 } }
                    }
                    Shape {
                        visible: root.delighted
                        anchors.fill: parent
                        preferredRendererType: Shape.CurveRenderer
                        ShapePath {
                            strokeColor: root.inkColor; strokeWidth: 1.6; fillColor: "transparent"; capStyle: ShapePath.RoundCap
                            PathMove { x: -0.3; y: 3.5 }
                            PathQuad { x: 3.9; y: 3.5; controlX: 1.8; controlY: 0 }
                        }
                    }
                }
            }
            Shape {
                visible: root.offended || root.mood === "thinking"
                anchors.fill: parent
                preferredRendererType: Shape.CurveRenderer
                ShapePath {
                    strokeColor: root.inkColor; strokeWidth: 1.25; fillColor: "transparent"; capStyle: ShapePath.RoundCap
                    PathMove { x: 11; y: root.offended ? 14 : 13.5 }
                    PathLine { x: 16; y: root.offended ? 16 : 14.5 }
                    PathMove { x: 24; y: root.offended ? 16 : 13.5 }
                    PathLine { x: 29; y: root.offended ? 14 : 13.5 }
                }
            }
        }

        // Abstract skins keep their distinct single eye instead of copying a face.
        Item {
            visible: !root.face
            x: 13.5 + root.eyeX * 1.1
            y: 14.3 + root.eyeY
            width: 13
            height: 10
            Rectangle {
                anchors.centerIn: parent
                width: parent.width
                height: root.blink || root.sleepy ? 1.7 : root.offended ? 5 : 10
                radius: height / 2
                color: root.surfaceColor
                border.color: root.inkColor
                border.width: 1.35
                antialiasing: true
                Behavior on height { NumberAnimation { duration: root.live ? 90 : 0 } }
                Rectangle {
                    width: 4.2
                    height: Math.max(0, Math.min(width, parent.height - 2.6))
                    radius: width / 2
                    x: (parent.width - width) / 2 + root.eyeX * 2.2
                    y: (parent.height - height) / 2 + (root.blink || root.sleepy || root.offended ? 0 : root.eyeY * 1.3)
                    color: root.inkColor
                    antialiasing: true
                    visible: parent.height > 3 && !root.delighted
                }
            }
            Shape {
                visible: root.delighted && !root.blink
                anchors.fill: parent
                preferredRendererType: Shape.CurveRenderer
                ShapePath {
                    strokeColor: root.inkColor; strokeWidth: 1.5; fillColor: "transparent"; capStyle: ShapePath.RoundCap
                    PathMove { x: 3.6; y: 6 }
                    PathQuad { x: 9.4; y: 6; controlX: 6.5; controlY: 2.4 }
                }
            }
        }

        Item {
            x: 20 + root.eyeX * 0.9
            y: root.face ? 26 : 28
            // Speech amplitude opens the mouth; silence leaves it closed.
            Rectangle {
                visible: root.mood === "laughing" || root.mouthLevel > 0.045 || root.mood === "listening"
                width: root.mood === "laughing" ? 6 : root.mood === "listening" ? 2.4 : 3.4 + root.mouthLevel * 2.6
                height: root.mood === "laughing" ? 4 + root.chuckle * 1.6 : root.mood === "listening" ? 2.6 : 1.5 + root.mouthLevel * 5
                x: -width / 2
                y: -height / 2
                radius: width / 2
                color: root.inkColor
                antialiasing: true
                Rectangle {
                    visible: root.mood === "laughing"
                    anchors.horizontalCenter: parent.horizontalCenter
                    y: 0.8; width: 3.8; height: 1; radius: 0.5
                    color: root.surfaceColor; antialiasing: true
                }
            }
            Shape {
                visible: root.mood !== "laughing" && root.mouthLevel <= 0.045 && root.mood !== "listening"
                width: 1; height: 1
                preferredRendererType: Shape.CurveRenderer
                ShapePath {
                    strokeColor: root.inkColor; strokeWidth: 1.3; fillColor: "transparent"; capStyle: ShapePath.RoundCap
                    PathMove { x: root.delighted ? -3.2 : -2.2; y: root.offended ? 0.8 : -0.5 }
                    PathQuad { x: root.delighted ? 3.2 : 2.2; y: root.offended ? 0.8 : -0.5; controlX: 0; controlY: root.offended ? -2.6 : root.delighted ? 3.7 : root.sleepy ? -0.5 : 1.4 }
                }
            }
        }

        Shape {
            visible: root.accessory !== "none"
            anchors.fill: parent
            preferredRendererType: Shape.CurveRenderer
            ShapePath {
                strokeColor: root.inkColor; strokeWidth: 1.25; fillColor: "transparent"; capStyle: ShapePath.RoundCap; joinStyle: ShapePath.RoundJoin
                PathSvg { path: root.accessory === "glasses" ? "M8 17 H18 V23 H8 Z M22 17 H32 V23 H22 Z M18 19 H22" : root.accessory === "headphones" ? "M4 23 V18 C4 -1 36 -1 36 18 V23 M4 18 H7 V25 H4 Z M33 18 H36 V25 H33 Z" : root.accessory === "tymaq" ? "M9 9 C9 -2 31 -2 31 9 M7 9 H33 M9 9 V14 M31 9 V14" : "" }
            }
        }

        // A tiny orbiting marker provides motion without flashing or particle noise.
        Rectangle {
            visible: !root.face
            x: 31 + (root.mood === "thinking" ? root.breath * 0.8 : 0)
            y: 4 - root.breath * 0.8
            width: 3.6; height: 3.6; radius: 1.8
            color: root.inkColor; antialiasing: true
        }
    }

    SequentialAnimation on breath {
        running: root.live
        loops: Animation.Infinite
        NumberAnimation { to: 1; duration: root.sleepy ? 2100 : root.mood === "listening" || root.mood === "thinking" ? 850 : 1700; easing.type: Easing.InOutSine }
        NumberAnimation { to: 0; duration: root.sleepy ? 2300 : root.mood === "listening" || root.mood === "thinking" ? 1050 : 1900; easing.type: Easing.InOutSine }
    }
    SequentialAnimation on chuckle {
        running: root.live && root.mood === "laughing"
        loops: Animation.Infinite
        NumberAnimation { to: 1; duration: 110; easing.type: Easing.InOutSine }
        NumberAnimation { to: 0; duration: 150; easing.type: Easing.InOutSine }
    }
    SequentialAnimation {
        id: pokeMotion
        NumberAnimation { target: root; property: "nudge"; to: -8; duration: 70; easing.type: Easing.OutCubic }
        NumberAnimation { target: root; property: "nudge"; to: 6; duration: 110; easing.type: Easing.InOutSine }
        NumberAnimation { target: root; property: "nudge"; to: -3; duration: 100; easing.type: Easing.InOutSine }
        NumberAnimation { target: root; property: "nudge"; to: 0; duration: 160; easing.type: Easing.OutCubic }
    }
}
