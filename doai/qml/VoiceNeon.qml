import QtQuick

// One GPU pass: a travelling light on the existing island silhouette.
// This item handles no pointer events and allocates no blur surfaces.
Item {
    id:root
    property bool active:false
    property real level:0
    property color light:"#55CFFF"
    property real radius:18
    property bool topFlat:true
    property bool reduceMotion:false
    property real intensity:1
    property real phase:0
    property real energy:Math.max(0,Math.min(1,level))
    readonly property bool software:GraphicsInfo.api===GraphicsInfo.Software
    enabled:false
    visible:opacity>.001
    opacity:active?1:0
    Behavior on opacity { NumberAnimation { duration:root.reduceMotion?0:220 } }
    Behavior on energy { NumberAnimation { duration:root.reduceMotion?0:110;easing.type:Easing.OutSine } }
    NumberAnimation on phase {
        from:0;to:1;duration:3600;loops:Animation.Infinite
        running:root.active&&root.visible&&!root.reduceMotion&&!root.software
    }
    ShaderEffect {
        anchors.fill:parent
        visible:!root.software
        property vector2d resolution:Qt.vector2d(width,height)
        property color neonColor:root.light
        property real cornerRadius:root.radius
        property real flatTop:root.topFlat?1:0
        property real phase:root.phase
        property real energy:root.energy
        property real intensity:Math.max(0,Math.min(1,root.intensity))
        fragmentShader:"voice-neon.frag.qsb"
    }
    // Qt's software backend cannot execute shaders. Still show the true level.
    Rectangle {
        visible:root.software;anchors.fill:parent;anchors.margins:2
        radius:Math.max(0,root.radius-2)
        topLeftRadius:root.topFlat?0:radius;topRightRadius:root.topFlat?0:radius
        color:"transparent";antialiasing:true;border.width:1.5+root.energy*2.5
        border.color:Qt.rgba(root.light.r,root.light.g,root.light.b,(.35+.65*root.energy)*root.intensity)
    }
}
