import QtQuick
import QtQuick.Shapes
Item {
 id:root
 property string mood:"idle"
 property string skin:"gojo"
 property string accessory:"none"
 property color bodyColor:"transparent"
 property color inkColor:"white"
 property color surfaceColor:"black"
 property color lightColor:"transparent"
 property real glowStrength:.75
 property bool spectrum:false
 property bool animate:true
 property real gazeX:0
 property real gazeY:0
 property real speechLevel:0
 property int reactionSerial:0
 property string agentBrand:""
 property real breath:0
 property real bounce:0
 property bool blink:false
 readonly property bool live:animate&&visible
 readonly property bool delighted:mood==="happy"||mood==="laughing"
 readonly property bool offended:mood==="offended"
 readonly property bool speaking:mood==="speaking"
 readonly property var ids:["naruto","kakashi","sasuke","itachi","mikasa","sakura","gojo","levi","yuji","nobara","l","megumi","light"]
 readonly property string resolvedSkin:ids.indexOf(skin)>=0?skin:"gojo"
 readonly property var metrics:({naruto:[.64,.76,"#F6CBB3"],kakashi:[.64,.78,"#EFC8AD"],sasuke:[.64,.77,"#F1CDBD"],itachi:[.62,.76,"#EFC9B8"],mikasa:[.58,.70,"#F2CBB7"],sakura:[.63,.76,"#F2C5B3"],gojo:[.59,.75,"#F5D5B9"],levi:[.60,.75,"#F0CCB5"],yuji:[.61,.75,"#F4CBAE"],nobara:[.61,.76,"#F5D0B5"],l:[.65,.80,"#F6D8BF"],megumi:[.64,.77,"#F4D0B4"],light:[.64,.80,"#F3D0B4"]})
 readonly property var face:metrics[resolvedSkin]
 implicitWidth:60;implicitHeight:60
 Timer { interval:3600;repeat:true;running:root.live;onTriggered:{root.blink=true;blinkEnd.restart()} }
 Timer { id:blinkEnd;interval:130;onTriggered:root.blink=false }
 SequentialAnimation on breath { loops:Animation.Infinite;running:root.live;NumberAnimation{to:1;duration:1900;easing.type:Easing.InOutSine} NumberAnimation{to:0;duration:1900;easing.type:Easing.InOutSine} }
 SequentialAnimation { id:reaction;NumberAnimation{target:root;property:"bounce";to:1;duration:160;easing.type:Easing.OutCubic} NumberAnimation{target:root;property:"bounce";to:-.4;duration:180} NumberAnimation{target:root;property:"bounce";to:0;duration:240;easing.type:Easing.OutBack} }
 onReactionSerialChanged:if(live)reaction.restart()
 onLiveChanged:if(!live){reaction.stop();bounce=0;blink=false}
 Item {
  id:portrait;anchors.centerIn:parent;width:parent.width*.92;height:parent.height*.92
  transform:Translate { x:Math.max(-1,Math.min(1,root.gazeX))*portrait.width*.025;y:Math.max(-1,Math.min(1,root.gazeY))*portrait.height*.015 }
  rotation:root.live?(root.offended?root.bounce*8:root.gazeX*2+root.bounce*3):0
  scale:root.live?1+root.breath*.013+root.bounce*.025:1
  Image { id:art;anchors.fill:parent;source:"../ui/characters/"+root.resolvedSkin+".png";fillMode:Image.PreserveAspectFit;smooth:true;mipmap:true;sourceSize:Qt.size(Math.max(128,Math.ceil(width*2)),Math.max(128,Math.ceil(height*2))) }
  Canvas {
   id:expression;anchors.fill:parent
   onWidthChanged:requestPaint();onHeightChanged:requestPaint()
   Connections { target:root;function onMoodChanged(){expression.requestPaint()} function onBlinkChanged(){expression.requestPaint()} function onSpeechLevelChanged(){expression.requestPaint()} function onSkinChanged(){expression.requestPaint()} }
   onPaint:{
    var c=getContext("2d"),w=width,h=height;c.reset();c.scale(w,h)
    var ey=root.face[0],my=root.face[1],skin=root.face[2];c.lineCap="round";c.lineJoin="round"
    if(root.delighted||root.blink){
     var eyes=root.resolvedSkin==="kakashi"?[.35]:[.35,.65]
     for(var n=0;n<eyes.length;n++){var x=eyes[n];c.fillStyle=skin;c.beginPath();c.ellipse(x-.091,ey-.045,.182,.080);c.fill();c.strokeStyle="#49332F";c.lineWidth=.012;c.beginPath();c.moveTo(x-.069,ey+.008);c.quadraticCurveTo(x,root.delighted?ey-.035:ey+.025,x+.069,ey+.008);c.stroke()}
    }
    if(root.delighted){c.fillStyle="rgba(245,141,154,0.32)";for(var x of [.25,.75]){c.beginPath();c.ellipse(x-.065,ey+.045,.13,.045);c.fill()}}
    if(root.offended){c.strokeStyle="#643E38";c.lineWidth=.015;for(var side of [-1,1]){c.beginPath();c.moveTo(.5+side*.23,ey-.080);c.lineTo(.5+side*.095,ey-.038);c.stroke()}}
    if(root.resolvedSkin!=="kakashi"&&(root.delighted||root.offended||root.speaking)){
     c.fillStyle=skin;c.beginPath();c.ellipse(.405,my-.033,.19,.07);c.fill();c.strokeStyle="#713C35";c.lineWidth=.009;c.beginPath();
     if(root.speaking&&root.speechLevel>.04){var opening=.012+Math.min(1,root.speechLevel)*.045;c.fillStyle="#6F3038";c.ellipse(.465,my-opening/2,.07,opening);c.fill()}
     else {c.moveTo(.445,my);c.quadraticCurveTo(.5,my+(root.offended?-.025:.038),.555,my);c.stroke()}
    }
   }
  }
 }
 Text { anchors.right:parent.right;anchors.top:parent.top;text:root.delighted?"♥":root.offended?"♯":"";color:root.delighted?"#F698B4":"#ED7B72";font.pixelSize:Math.max(10,parent.width*.18);opacity:root.delighted||root.offended?1:0;Behavior on opacity {NumberAnimation{duration:140}} }
 MouseArea {
  anchors.fill:parent;hoverEnabled:true;acceptedButtons:Qt.NoButton
  property real travel:0
  property real lastX:0
  property real lastY:0
  property double lastPet:0
  onEntered:{travel=0;lastX=mouseX;lastY=mouseY}
  onPositionChanged:{travel+=Math.abs(mouseX-lastX)+Math.abs(mouseY-lastY);lastX=mouseX;lastY=mouseY;if(travel>width*2&&Date.now()-lastPet>1600){travel=0;lastPet=Date.now();if(typeof win.act==="function")win.act("pet")}}
 }
}
