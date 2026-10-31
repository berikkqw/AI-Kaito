import QtQuick
import QtQuick.Shapes

// Original vector characters. Motion changes transforms/opacity, never bitmaps.
Item {
    id: root
    property string mood: "idle"
    property string skin: "orbit"
    property string accessory: "none"
    property color bodyColor: "transparent"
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
    property string agentBrand: ""
    readonly property string resolvedSkin: skin === "agent" ? (agentBrand || "orbit") : skin
    readonly property bool branded: ["claude","grok","openai","gemini","github","mistral","deepseek","ollama"].indexOf(resolvedSkin)>=0
    readonly property bool face: ["orbit","seed","ribbon","moon","prism"].indexOf(resolvedSkin)<0
    readonly property var palette: palettes[resolvedSkin] || palettes.orbit
    readonly property color primaryColor: bodyColor.a>0 ? bodyColor : palette[0]
    readonly property color secondaryColor: palette[1]
    readonly property color faceInk: "#202533"
    readonly property real faceY: branded ? 4 : resolvedSkin === "jelly" ? -2 : 0
    readonly property var palettes: ({
        orbit:["#B7ADFF","#7668D7"], seed:["#B6F4CA","#46BFA0"], ribbon:["#FFC8EA","#B188EF"],
        cat:["#FFC98C","#E8A1C1"], ghost:["#D8E7FF","#A8B8F2"], moth:["#E6C7FF","#B69DEB"], nova:["#FFE7A3","#F4B66C"],
        fox:["#FFBD80","#F28165"], panda:["#F1F5F8","#BEDACD"], owl:["#C5B4F3","#8E91D8"], otter:["#E6C5A8","#BF917E"],
        moon:["#FFF0BB","#E8C47B"], jelly:["#F3B8E8","#BFA0F6"], comet:["#AFF1F5","#78BDE5"],
        lotus:["#FAC2DC","#D88DCA"], prism:["#B6EBEF","#A79DFA"], aurora:["#9BEBD9","#A2A6F5"],
        claude:["#F2B494","#D97757"], grok:["#EEF4FF","#AAB9CF"], openai:["#B8EAD9","#61BEA3"], gemini:["#95C4FF","#BE9AEA"],
        github:["#C9D5EE","#8F9EBE"], mistral:["#FFD56D","#F29656"], deepseek:["#A0CCFF","#6F99E9"], ollama:["#F5E9DC","#CEBEAF"]
    })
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
        orbit: "M20 5 C31 5 36 12 36 22 C36 32 29 37 19 36 C9 36 4 29 5 19 C6 10 11 5 20 5 Z",
        seed: "M20 3 C39 13 37 33 22 37 C5 36 2 18 20 3 M20 12 Q11 21 20 29",
        ribbon: "M20 3 C36 0 39 13 29 20 C39 27 35 39 20 37 C5 39 1 27 11 20 C1 13 5 0 20 3 Z",
        cat: "M6 18 L5 5 L15 11 Q20 9 25 11 L35 5 L34 18 C39 37 1 37 6 18 Z M3 23 H10 M30 23 H37",
        ghost: "M7 35 V17 C7 -1 33 -1 33 17 V35 L27 31 L20 36 L13 31 Z",
        moth: "M20 17 C-1 -5 0 27 14 25 C3 33 14 41 20 26 C26 41 37 33 26 25 C40 27 41 -5 20 17 M17 11 L14 6 M23 11 L26 6",
        nova: "M20 2 Q24 14 37 12 Q29 20 34 33 Q20 28 6 33 Q11 20 3 12 Q16 14 20 2 Z",
        fox:"M5 18 L5 3 Q13 7 15 12 Q20 10 25 12 Q28 7 35 3 L35 18 Q38 30 20 37 Q2 30 5 18 Z",
        panda:"M8 14 C-2 9 4 -1 12 6 Q20 1 28 6 C36 -1 42 9 32 14 Q39 36 20 37 Q1 36 8 14 Z",
        owl:"M5 6 L14 10 Q20 7 26 10 L35 6 L34 26 Q30 37 20 38 Q10 37 6 26 Z",
        otter:"M7 14 C0 11 3 4 9 7 Q20 2 31 7 C37 4 40 11 33 14 Q39 22 34 31 Q29 38 20 37 Q11 38 6 31 Q1 22 7 14 Z",
        moon:"M28 3 C12 -1 2 10 4 24 C6 37 24 42 35 29 C21 31 12 15 28 3 Z",
        jelly:"M4 22 C3 0 37 0 36 22 Q33 25 30 22 Q27 26 24 22 Q20 27 16 22 Q13 26 10 22 Q7 25 4 22 Z M9 23 Q6 30 11 35 M17 24 Q13 32 18 38 M25 24 Q30 31 25 36 M32 23 Q36 29 32 33",
        comet:"M34 3 Q21 5 15 12 C3 12 0 31 13 36 C25 41 35 31 32 20 Q37 14 37 9 L30 13 Z",
        lotus:"M20 3 Q27 9 27 17 Q33 11 38 13 Q39 28 30 32 Q25 38 20 37 Q15 38 10 32 Q1 28 2 13 Q7 11 13 17 Q13 9 20 3 Z",
        prism:"M20 3 Q22 3 24 6 L36 20 Q38 22 35 25 L23 37 Q20 39 17 37 L5 25 Q2 22 4 20 L16 6 Q18 3 20 3 Z",
        aurora:"M5 28 Q1 13 11 8 Q20 -1 28 8 Q39 6 36 22 Q42 31 29 35 Q21 41 14 35 Q5 39 5 28 Z",
        claude:"M17 5 L20 1 L23 6 L28 3 L29 9 L35 8 L33 14 L39 17 L34 21 L38 26 L32 28 L32 34 L26 33 L22 39 L18 34 L12 37 L11 31 L5 32 L7 26 L1 22 L6 18 L2 13 L8 12 L8 6 L14 8 Z",
        grok:"M15 5 Q34 -1 36 15 L34 29 Q30 37 15 36 Q1 35 4 21 L7 11 Q9 7 15 5 Z",
        openai:"M20 3 Q25 1 30 7 Q38 8 37 17 Q42 23 34 29 Q33 38 24 37 Q17 42 11 35 Q2 33 4 24 Q-1 17 7 11 Q8 3 16 5 Z",
        gemini:"M20 2 Q23 14 38 20 Q25 24 20 39 Q16 25 2 20 Q16 16 20 2 Z",
        github:"M5 17 L5 3 L14 9 Q20 7 26 9 L35 3 L35 17 Q40 36 20 37 Q0 36 5 17 Z",
        mistral:"M9 5 H31 Q35 5 35 9 V31 Q35 36 30 36 H10 Q5 36 5 31 V9 Q5 5 9 5 Z",
        deepseek:"M7 13 Q17 3 29 9 Q37 12 35 24 L39 20 L38 30 Q35 34 31 32 Q19 40 7 31 Q0 23 7 13 Z",
        ollama:"M10 12 L8 3 Q8 -1 12 2 L17 10 H24 L27 2 Q31 -1 31 4 L29 13 Q37 19 33 31 Q30 37 20 37 Q10 37 7 31 Q3 20 10 12 Z"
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

        Rectangle {
            x:-2;y:-2;width:44;height:44;radius:22
            color:root.primaryColor;opacity:root.live ? 0.035+root.breath*0.035+root.voice*0.08 : 0.045
            scale:1+root.breath*0.05+root.voice*0.05
            antialiasing:true
        }
        Rectangle {
            visible:root.mood==="listening"||root.mood==="thinking"||root.speaking
            x:-1.5;y:-1.5;width:43;height:43;radius:21.5;color:"transparent"
            border.width:0.8;border.color:root.primaryColor;opacity:0.22+root.breath*0.2+root.voice*0.25
            scale:1+root.breath*0.035
            antialiasing:true
        }
        Shape {
            y:1.6;anchors.left:parent.left;anchors.right:parent.right;height:40;opacity:0.16
            preferredRendererType:Shape.CurveRenderer
            ShapePath {
                strokeColor:"transparent";fillColor:"#111728"
                PathSvg { path:root.outlines[root.resolvedSkin]||root.outlines.orbit }
            }
        }
        Shape {
            anchors.fill: parent
            preferredRendererType: Shape.CurveRenderer
            ShapePath {
                strokeColor: Qt.lighter(root.primaryColor,1.2)
                strokeWidth: 0.85
                fillGradient: LinearGradient {
                    x1:7;y1:3;x2:32;y2:38
                    GradientStop { position:0;color:Qt.lighter(root.primaryColor,1.06) }
                    GradientStop { position:0.4;color:root.primaryColor }
                    GradientStop { position:1;color:root.secondaryColor }
                }
                capStyle: ShapePath.RoundCap
                joinStyle: ShapePath.RoundJoin
                PathSvg { path: root.outlines[root.resolvedSkin] || root.outlines.orbit }
            }
        }

        // Each silhouette gets a small material detail, all scalable geometry.
        Shape {
            anchors.fill:parent;preferredRendererType:Shape.CurveRenderer
            ShapePath {
                fillColor:root.resolvedSkin==="fox"?"#FFF0DF":root.resolvedSkin==="panda"?"#45536C":root.resolvedSkin==="otter"?"#FFF0DB":"transparent"
                strokeColor:"transparent"
                PathSvg { path:root.resolvedSkin==="fox"?"M7 20 Q14 19 20 27 Q26 19 33 20 Q32 32 20 34 Q8 32 7 20 Z":root.resolvedSkin==="panda"?"M9 15 Q15 11 17 17 Q18 24 12 25 Q6 23 9 15 Z M31 15 Q25 11 23 17 Q22 24 28 25 Q34 23 31 15 Z":root.resolvedSkin==="otter"?"M10 24 Q10 18 20 22 Q30 18 30 24 Q31 33 20 33 Q9 33 10 24 Z":"" }
            }
            ShapePath {
                strokeColor:Qt.lighter(root.primaryColor,1.35);strokeWidth:1.2;fillColor:"transparent";capStyle:ShapePath.RoundCap;joinStyle:ShapePath.RoundJoin
                PathSvg { path:root.resolvedSkin==="seed"?"M20 11 Q12 20 18 29 M17 21 L25 16":root.resolvedSkin==="owl"?"M7 14 Q13 9 20 17 Q27 9 33 14 M8 26 L13 30 M32 26 L27 30":root.resolvedSkin==="prism"?"M20 4 L12 21 L20 37 M20 4 L29 21 L20 37 M5 22 L12 21 M29 21 L35 22":root.resolvedSkin==="lotus"?"M13 17 Q16 21 20 34 Q24 21 27 17 M6 20 Q8 27 16 31 M34 20 Q32 27 24 31":root.resolvedSkin==="aurora"?"M9 12 Q17 4 27 12 M7 27 Q15 37 27 30":root.resolvedSkin==="comet"?"M28 8 L22 13 M33 12 L28 18":root.resolvedSkin==="ribbon"?"M11 9 Q21 6 28 13 M12 28 Q22 35 29 27":"" }
            }
        }
        Rectangle {
            visible:root.resolvedSkin==="orbit";x:1;y:13;width:38;height:15;radius:9;color:"transparent"
            border.color:Qt.lighter(root.primaryColor,1.4);border.width:1.3;rotation:-24;opacity:0.7;antialiasing:true
        }
        Rectangle {
            x:root.branded?11:10;y:root.branded?10:8;width:root.branded?5:6;height:2.2;radius:1.1
            color:"white";opacity:0.28;rotation:-25;antialiasing:true
            visible:["moth","nova","claude","moon","prism","lotus"].indexOf(root.resolvedSkin)<0
        }
        Item {
            visible:root.branded;x:14;y:8;width:12;height:11
            BrandLogo { anchors.fill:parent;visible:root.resolvedSkin!=="mistral"&&root.resolvedSkin!=="deepseek";brandName:root.resolvedSkin;nativeColor:false;ink:root.faceInk;agent:({id:root.resolvedSkin,name:root.resolvedSkin}) }
            // Original M and whale crests match these companion identities;
            // agent buttons themselves use the provider's supplied logo.
            Shape {
                anchors.fill:parent;visible:root.resolvedSkin==="mistral"||root.resolvedSkin==="deepseek";preferredRendererType:Shape.CurveRenderer
                ShapePath {
                    fillColor:root.faceInk;strokeColor:"transparent"
                    PathSvg { path:root.resolvedSkin==="mistral"?"M0 1 H3 V4 H5 V6 H7 V4 H9 V1 H12 V11 H9 V6 H7 V9 H5 V6 H3 V11 H0 Z":"M1 5 Q3 2 8 3 L10 1 L11 2 L10 5 Q13 8 8 10 Q2 12 0 7 L2 6 Z" }
                }
            }
            Rectangle { visible:root.resolvedSkin==="deepseek";x:3.1;y:5.6;width:1.1;height:1.1;radius:0.55;color:root.primaryColor;antialiasing:true }
        }

        Repeater {
            model:2
            Rectangle {
                required property int index
                visible:root.face&&root.resolvedSkin!=="panda";x:index===0?7:28;y:24+root.faceY;width:4.6;height:2.4;radius:1.2
                color:root.offended?"#DE6C77":"#D86F8B";opacity:root.offended?0.55:root.delighted?0.42:0.18;antialiasing:true
                Behavior on opacity { NumberAnimation { duration:root.live?160:0 } }
            }
        }

        // Eyes follow the cursor in both axes; the head leans in while listening.
        Item {
            visible: root.face
            x: root.eyeX * 2.1
            y: root.eyeY * 1.5 + root.faceY
            width: 40
            height: 40
            Repeater {
                model: 2
                Item {
                    required property int index
                    x: index === 0 ? 11.7 : 24.7
                    y: root.resolvedSkin === "ghost" ? 16.5 : 17.5
                    width: 3.6
                    height: 5
                    Rectangle {
                        anchors.centerIn: parent
                        width: root.mood === "listening" ? 3.8 : 3.3
                        height: root.blink || root.sleepy ? 1 : root.offended ? 2.4 : root.mood === "listening" ? 5.5 : 4.4
                        radius: width / 2
                        color: root.resolvedSkin==="panda"?"#F8FCFF":root.faceInk
                        antialiasing: true
                        visible: !root.delighted
                        Behavior on height { NumberAnimation { duration: root.live ? 85 : 0 } }
                        Rectangle { visible:!root.blink&&!root.sleepy&&!root.offended&&root.resolvedSkin!=="panda";x:0.7;y:0.7;width:0.8;height:0.8;radius:0.4;color:"#FFFFFF";opacity:0.75;antialiasing:true }
                    }
                    Shape {
                        visible: root.delighted
                        anchors.fill: parent
                        preferredRendererType: Shape.CurveRenderer
                        ShapePath {
                            strokeColor: root.resolvedSkin==="panda"?"#F8FCFF":root.faceInk; strokeWidth: 1.6; fillColor: "transparent"; capStyle: ShapePath.RoundCap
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
                    strokeColor: root.faceInk; strokeWidth: 1.25; fillColor: "transparent"; capStyle: ShapePath.RoundCap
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
            x: (root.resolvedSkin==="moon"?7.5:13.5) + root.eyeX * 1.1
            y: 14.3 + root.eyeY
            width: 13
            height: 10
            Rectangle {
                anchors.centerIn: parent
                width: parent.width
                height: root.blink || root.sleepy ? 1.7 : root.offended ? 5 : 10
                radius: height / 2
                color: Qt.lighter(root.primaryColor,1.3)
                border.color: root.faceInk
                border.width: 1.35
                antialiasing: true
                Behavior on height { NumberAnimation { duration: root.live ? 90 : 0 } }
                Rectangle {
                    width: 4.2
                    height: Math.max(0, Math.min(width, parent.height - 2.6))
                    radius: width / 2
                    x: (parent.width - width) / 2 + root.eyeX * 2.2
                    y: (parent.height - height) / 2 + (root.blink || root.sleepy || root.offended ? 0 : root.eyeY * 1.3)
                    color: root.faceInk
                    antialiasing: true
                    visible: parent.height > 3 && !root.delighted
                }
            }
            Shape {
                visible: root.delighted && !root.blink
                anchors.fill: parent
                preferredRendererType: Shape.CurveRenderer
                ShapePath {
                    strokeColor: root.faceInk; strokeWidth: 1.5; fillColor: "transparent"; capStyle: ShapePath.RoundCap
                    PathMove { x: 3.6; y: 6 }
                    PathQuad { x: 9.4; y: 6; controlX: 6.5; controlY: 2.4 }
                }
            }
        }

        Item {
            x: (root.resolvedSkin==="moon"?14:20) + root.eyeX * 0.9
            y: (root.face ? 26 : 28)+root.faceY
            // Speech amplitude opens the mouth; silence leaves it closed.
            Rectangle {
                visible: root.mood === "laughing" || root.mouthLevel > 0.045 || root.mood === "listening"
                width: root.mood === "laughing" ? 6 : root.mood === "listening" ? 2.4 : 3.4 + root.mouthLevel * 2.6
                height: root.mood === "laughing" ? 4 + root.chuckle * 1.6 : root.mood === "listening" ? 2.6 : 1.5 + root.mouthLevel * 5
                x: -width / 2
                y: -height / 2
                radius: width / 2
                color: root.faceInk
                antialiasing: true
                Rectangle {
                    visible: root.mood === "laughing"
                    anchors.horizontalCenter: parent.horizontalCenter
                    y: 0.8; width: 3.8; height: 1; radius: 0.5
                    color: Qt.lighter(root.primaryColor,1.5); antialiasing: true
                }
            }
            Shape {
                visible: root.mood !== "laughing" && root.mouthLevel <= 0.045 && root.mood !== "listening"
                width: 1; height: 1
                preferredRendererType: Shape.CurveRenderer
                ShapePath {
                    strokeColor: root.faceInk; strokeWidth: 1.3; fillColor: "transparent"; capStyle: ShapePath.RoundCap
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
                strokeColor: root.faceInk; strokeWidth: 1.25; fillColor: "transparent"; capStyle: ShapePath.RoundCap; joinStyle: ShapePath.RoundJoin
                PathSvg { path: root.accessory === "glasses" ? "M8 17 H18 V23 H8 Z M22 17 H32 V23 H22 Z M18 19 H22" : root.accessory === "headphones" ? "M4 23 V18 C4 -1 36 -1 36 18 V23 M4 18 H7 V25 H4 Z M33 18 H36 V25 H33 Z" : root.accessory === "tymaq" ? "M9 9 C9 -2 31 -2 31 9 M7 9 H33 M9 9 V14 M31 9 V14" : "" }
            }
        }

        // A tiny orbiting marker provides motion without flashing or particle noise.
        Rectangle {
            visible: !root.face
            x: 31 + (root.mood === "thinking" ? root.breath * 0.8 : 0)
            y: 4 - root.breath * 0.8
            width: 3.6; height: 3.6; radius: 1.8
            color: Qt.lighter(root.primaryColor,1.4); antialiasing: true
        }
        Repeater {
            model:3
            Item {
                required property int index
                visible:root.delighted||root.mood==="thinking"||root.resolvedSkin==="nova"||root.resolvedSkin==="comet"||root.resolvedSkin==="aurora"
                x:[2,35,31][index];y:[6,9,35][index]-root.breath*(index+1)*0.35;width:3;height:3
                opacity:root.live?0.35+root.breath*(0.15+index*0.1):0.5
                Rectangle { anchors.centerIn:parent;width:3;height:0.8;radius:0.4;color:root.primaryColor;antialiasing:true }
                Rectangle { anchors.centerIn:parent;width:0.8;height:3;radius:0.4;color:root.primaryColor;antialiasing:true }
            }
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
