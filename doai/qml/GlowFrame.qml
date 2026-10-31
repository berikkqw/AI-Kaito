import QtQuick

// A small set of antialiased rim passes. No offscreen blur or texture copies.
Item {
    id:root
    property color light:"#59E7FF"
    property real strength:0.7
    property real radius:20
    property bool topFlat:false
    visible:strength>0.001
    function alpha(value){return Qt.rgba(light.r,light.g,light.b,value*Math.max(0,Math.min(1,strength)))}
    Rectangle { anchors.fill:parent;anchors.margins:1;radius:root.radius;topLeftRadius:root.topFlat?0:radius;topRightRadius:root.topFlat?0:radius;color:"transparent";border.width:12;border.color:root.alpha(0.018);antialiasing:true }
    Rectangle { anchors.fill:parent;anchors.margins:1.5;radius:Math.max(0,root.radius-.5);topLeftRadius:root.topFlat?0:radius;topRightRadius:root.topFlat?0:radius;color:"transparent";border.width:7;border.color:root.alpha(0.028);antialiasing:true }
    Rectangle { anchors.fill:parent;anchors.margins:2;radius:Math.max(0,root.radius-1);topLeftRadius:root.topFlat?0:radius;topRightRadius:root.topFlat?0:radius;color:"transparent";border.width:3;border.color:root.alpha(0.06);antialiasing:true }
    Rectangle { anchors.fill:parent;anchors.margins:2.3;radius:Math.max(0,root.radius-1.3);topLeftRadius:root.topFlat?0:radius;topRightRadius:root.topFlat?0:radius;color:"transparent";border.width:.65;border.color:root.alpha(.28);antialiasing:true }
}
