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
 property real power:0
 property bool blink:false
 property bool mouthOpen:false
 property bool transformed:false
 property bool idleGlance:false
 readonly property bool live:animate&&visible
 readonly property bool delighted:mood==="happy"||mood==="laughing"
 readonly property bool offended:mood==="offended"
 readonly property bool speaking:mood==="speaking"
 readonly property var profiles:({naruto:[1.2,8,2900,1350,"clone"],kakashi:[.35,3,4600,2400,"lightning"],sasuke:[.45,5,4000,2100,"lightning"],itachi:[.25,2,4900,2500,"crow"],mikasa:[.3,3,4200,2350,"wind"],sakura:[.85,6,3200,1650,"bloom"],gojo:[.95,9,3500,1850,"infinity"],levi:[.25,2,4700,2300,"wind"],yuji:[1.1,7,3000,1450,"curse"],nobara:[.9,8,3100,1600,"resonance"],l:[.35,15,5100,2450,"candy"],megumi:[.3,4,4400,2400,"shadow"],light:[.4,4,4300,2200,"paper"],eren:[1.0,8,3100,1500,"titan"]})
 readonly property string resolvedSkin:profiles[skin]?skin:"gojo"
 readonly property var profile:profiles[resolvedSkin]
 readonly property url atlas:"../ui/characters/chibi/"+resolvedSkin+".png"
 readonly property bool signature:mood==="special"||transformed
 readonly property int currentFrame:signature?7:delighted?1:offended?2:mood==="thinking"?3:mood==="sleepy"?4:speaking?(mouthOpen?6:0):blink?5:idleGlance?3:0
 property int displayedFrame:0
 property int previousFrame:0
 property real blend:1
 implicitWidth:60;implicitHeight:60
 function chooseFrame(){previousFrame=displayedFrame;displayedFrame=currentFrame;if(live){blend=0;fade.restart()}else blend=1}
 onCurrentFrameChanged:chooseFrame()
 Component.onCompleted:chooseFrame()
 onSpeechLevelChanged:{if(speechLevel>.10)mouthOpen=true;else if(speechLevel<.04)mouthOpen=false}
 onMoodChanged:{transformed=false;specialStart.stop();specialEnd.stop();if(mood==="offended"&&animate&&visible)specialStart.restart();if(animate&&visible)reaction.restart()}
 onSkinChanged:{transformed=false;specialStart.stop();specialEnd.stop();blink=false;idleGlance=false}
 onReactionSerialChanged:{if(live)reaction.restart();if(offended&&live)specialStart.restart()}
 onLiveChanged:if(!live){reaction.stop();fade.stop();blend=1;bounce=0;blink=false;idleGlance=false;transformed=false;specialStart.stop();specialEnd.stop()}
 NumberAnimation { id:fade;target:root;property:"blend";to:1;duration:root.speaking?70:140;easing.type:Easing.OutCubic }
 Timer { id:specialStart;interval:420;onTriggered:{root.transformed=true;specialEnd.restart()} }
 Timer { id:specialEnd;interval:1500;onTriggered:root.transformed=false }
 Timer { interval:root.profile[2];repeat:true;running:root.live&&!root.signature&&!root.delighted&&!root.offended;onTriggered:{root.blink=true;blinkEnd.restart()} }
 Timer { id:blinkEnd;interval:130;onTriggered:root.blink=false }
 Timer { interval:9000+root.profile[2];repeat:true;running:root.live&&root.mood==="idle";onTriggered:{root.idleGlance=true;glanceEnd.restart()} }
 Timer { id:glanceEnd;interval:1150;onTriggered:root.idleGlance=false }
 SequentialAnimation on breath { loops:Animation.Infinite;running:root.live;NumberAnimation{to:1;duration:root.profile[3];easing.type:Easing.InOutSine} NumberAnimation{to:0;duration:root.profile[3];easing.type:Easing.InOutSine} }
 NumberAnimation on power { from:0;to:1;duration:1800;loops:Animation.Infinite;running:root.live&&root.signature }
 SequentialAnimation { id:reaction;loops:root.delighted&&root.profile[0]>1?2:1
  NumberAnimation{target:root;property:"bounce";to:1;duration:170;easing.type:Easing.OutCubic}
  NumberAnimation{target:root;property:"bounce";to:-.45;duration:170}
  NumberAnimation{target:root;property:"bounce";to:0;duration:260;easing.type:Easing.OutBack}
 }
 component HeadFrame:Item {
  property int frame:0
  property url sheet
  clip:true
  Image { width:parent.width*4;height:parent.height*2;x:-(parent.frame%4)*parent.width;y:-Math.floor(parent.frame/4)*parent.height;source:parent.sheet;fillMode:Image.Stretch;sourceSize:Qt.size(root.width>140?2048:1024,root.width>140?1024:512);smooth:true;mipmap:true;asynchronous:false;cache:true }
 }
 Item { id:portrait;anchors.centerIn:parent;width:parent.width*.90;height:parent.height*.90
  transform:Translate { x:Math.max(-1,Math.min(1,root.gazeX))*portrait.width*.025;y:Math.max(-1,Math.min(1,root.gazeY))*portrait.height*.015-(root.live?root.breath*root.profile[0]*portrait.height*.012:0) }
  rotation:root.live?(root.offended?root.bounce*root.profile[1]:(root.mood==="thinking"&&root.resolvedSkin==="l"?14:root.gazeX*root.profile[1]*.25)+root.bounce*root.profile[1]*.6):0
  scale:root.live?1+root.breath*.009*root.profile[0]+root.bounce*.025*root.profile[0]:1
  HeadFrame { anchors.fill:parent;sheet:root.atlas;frame:root.previousFrame;opacity:1-root.blend;visible:opacity>0 }
  HeadFrame { anchors.fill:parent;sheet:root.atlas;frame:root.displayedFrame;opacity:root.blend }
 }
 Repeater { model:2
  HeadFrame { required property int index;sheet:root.atlas;frame:1;width:root.width*.38;height:width;y:root.height*.38;x:index===0?-root.width*.02:root.width*.65;opacity:root.delighted&&root.resolvedSkin==="naruto"&&root.live?.35:0;visible:opacity>0;scale:.9+root.breath*.1 }
 }
 Canvas { id:powerFx;anchors.fill:parent;visible:root.signature
  Connections { target:root;function onPowerChanged(){powerFx.requestPaint()} function onSignatureChanged(){powerFx.requestPaint()} function onSkinChanged(){powerFx.requestPaint()} }
  onPaint:{var c=getContext("2d");c.reset();if(!root.signature)return;var w=width,h=height,p=root.live?root.power:.4;c.lineWidth=Math.max(1,w*.014);c.lineCap="round";c.strokeStyle=root.resolvedSkin==="eren"?"rgba(220,242,225,0.55)":root.resolvedSkin==="gojo"?"rgba(155,145,255,0.65)":"rgba(225,237,255,0.45)";
   if(root.resolvedSkin==="eren"){for(var i=0;i<3;i++){var x=w*(.18+i*.3);c.beginPath();c.moveTo(x,h*.7);c.bezierCurveTo(x-w*.08,h*(.55-p*.1),x+w*.09,h*(.35-p*.12),x,h*(.22-p*.1));c.stroke()}}
   else {c.beginPath();c.ellipse(w*.06,h*.1,w*.88,h*.75);c.globalAlpha=.25+.25*Math.sin(p*Math.PI*2);c.stroke()}
  }
 }
 Text { anchors.right:parent.right;anchors.top:parent.top;text:root.delighted?"♥":"";color:"#F698B4";font.pixelSize:Math.max(10,parent.width*.16);opacity:root.delighted?1:0;Behavior on opacity {NumberAnimation{duration:root.live?140:0}} }
 MouseArea { anchors.fill:parent;hoverEnabled:true;acceptedButtons:Qt.NoButton
  property real travel:0;property real lastX:0;property real lastY:0;property double lastPet:0
  onEntered:{travel=0;lastX=mouseX;lastY=mouseY}
  onPositionChanged:{travel+=Math.abs(mouseX-lastX)+Math.abs(mouseY-lastY);lastX=mouseX;lastY=mouseY;if(travel>width*2&&Date.now()-lastPet>1600){travel=0;lastPet=Date.now();if(typeof win.act==="function")win.act("pet")}}
 }
}
