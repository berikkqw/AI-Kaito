import QtQuick
import QtQuick.Shapes
import QtQuick.Window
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
 property bool musicListening:typeof win!=="undefined" && win.musicActive && ["idle","happy","sleepy"].indexOf(mood)>=0
 property real musicPhase:0
 NumberAnimation on musicPhase { id:musicMotion;from:0;to:Math.PI*2;duration:1800;loops:Animation.Infinite;running:root.live&&root.musicListening }
 onMusicListeningChanged:if(!musicListening){musicMotion.stop();musicPhase=0}
 property real gazeX:0
 property real gazeY:0
 property real speechLevel:0
 property real speechMouth:-1
 property real speechRound:0
 property real speechWide:0
 property real rounded:speechRound
 property real widened:speechWide
 Behavior on rounded { enabled:root.live;NumberAnimation { duration:55 } }
 Behavior on widened { enabled:root.live;NumberAnimation { duration:55 } }
 property real hairPhase:0
 property real hairLag:lookX
 Behavior on hairLag { enabled:root.live;NumberAnimation { duration:380;easing.type:Easing.OutSine } }
 readonly property real hairSway:live?(Math.sin(hairPhase)*.004+(lookX-hairLag)*.018+bounce*.005)*profile[0]:0
 readonly property real manner:!live||speaking?0:Math.sin(hairPhase*.5)*profile[0]
 property real blush:mood==="shy"?1:delighted?.45:0
 Behavior on blush { enabled:root.live;NumberAnimation { duration:420 } }
 property int reactionSerial:0
 property string agentBrand:""
 property real breath:0
 property real bounce:0
 property real power:0
 property bool blink:false
 property real jaw: speaking ? (speechMouth>=0?speechMouth:Math.min(1,Math.max(0,speechLevel)*2.2)) : mood==="surprised"?.48:0
 Behavior on jaw { enabled:root.live; NumberAnimation { id:jawEase; duration:root.live?95:0; easing.type:Easing.OutCubic } }
 property real lookX: Math.max(-1,Math.min(1,gazeX))
 property real lookY: Math.max(-1,Math.min(1,gazeY))
 Behavior on lookX { enabled:root.live; NumberAnimation { id:lookEaseX; duration:root.live?240:0; easing.type:Easing.OutCubic } }
 Behavior on lookY { enabled:root.live; NumberAnimation { id:lookEaseY; duration:root.live?240:0; easing.type:Easing.OutCubic } }
 property real eyelid:blink?1:0
 Behavior on eyelid { enabled:root.live; NumberAnimation { id:lidEase; duration:root.live?(root.blink?85:135):0; easing.type:Easing.InOutSine } }
 property real affection:delighted?1:0
 Behavior on affection { enabled:root.live; NumberAnimation { id:petEase; duration:root.live?420:0;easing.type:Easing.InOutSine } }
 readonly property var facePoints:({eren:[.511,.817,.514,.831,.342,.718],gojo:[.511,.828,.511,.821,.363,.752],itachi:[.502,.848,.505,.807,.350,.766],kakashi:[.51,.85,.51,.85,.369,.738],l:[.520,.858,.498,.814,.368,.761],levi:[.517,.848,.516,.807,.358,.761],light:[.509,.852,.509,.849,.341,.744],megumi:[.514,.851,.515,.818,.372,.745],mikasa:[.518,.848,.518,.801,.335,.746],naruto:[.525,.810,.525,.842,.357,.734],nobara:[.527,.809,.533,.801,.371,.717],sakura:[.512,.825,.519,.816,.360,.739],sasuke:[.507,.827,.507,.824,.350,.742],yuji:[.527,.850,.524,.830,.374,.760]})
 readonly property var rightEyes:({eren:[.681,.718],gojo:[.656,.751],itachi:[.653,.761],kakashi:[.65,.74],l:[.670,.758],levi:[.657,.761],light:[.674,.744],megumi:[.650,.743],mikasa:[.682,.733],naruto:[.679,.714],nobara:[.672,.702],sakura:[.659,.734],sasuke:[.661,.740],yuji:[.683,.747]})
 readonly property var face:facePoints[resolvedSkin]
 property bool transformed:false
 readonly property bool live:animate&&visible
 readonly property bool delighted:mood==="happy"||mood==="laughing"||mood==="shy"||musicListening
 readonly property bool offended:mood==="offended"
 readonly property bool speaking:mood==="speaking"
 readonly property var profiles:({naruto:[1.2,8,2900,1350,"clone"],kakashi:[.35,3,4600,2400,"lightning"],sasuke:[.45,5,4000,2100,"lightning"],itachi:[.25,2,4900,2500,"crow"],mikasa:[.3,3,4200,2350,"wind"],sakura:[.85,6,3200,1650,"bloom"],gojo:[.95,9,3500,1850,"infinity"],levi:[.25,2,4700,2300,"wind"],yuji:[1.1,7,3000,1450,"curse"],nobara:[.9,8,3100,1600,"resonance"],l:[.35,15,5100,2450,"candy"],megumi:[.3,4,4400,2400,"shadow"],light:[.4,4,4300,2200,"paper"],eren:[1.0,8,3100,1500,"titan"]})
 readonly property string resolvedSkin:profiles[skin]?skin:"gojo"
 readonly property var profile:profiles[resolvedSkin]
 readonly property url atlas:"../ui/characters/chibi/"+resolvedSkin+".png"
 // One atlas contains 4 x 2 frames. Size each frame for actual device pixels,
 // with headroom for hair motion, rather than a 256 px frame for a 26 px pill.
 readonly property int textureFrameSize: Math.min(512,Math.pow(2,Math.ceil(Math.log(Math.max(32,width*Screen.devicePixelRatio*1.25))/Math.LN2)))
 readonly property bool signature:mood==="special"||transformed
 // Frames 3/4 have a baked O-shaped mouth which becomes a black dot at pill size.
 // Thinking uses the neutral lips; sleeping uses the closed-mouth sleep frame.
 readonly property int currentFrame:speaking?0:signature?7:delighted?1:offended?2:mood==="sleepy"?5:0
 property int displayedFrame:0
 property int previousFrame:0
 property real blend:1
 implicitWidth:60;implicitHeight:60
 function chooseFrame(){previousFrame=displayedFrame;displayedFrame=currentFrame;if(live){blend=0;fade.restart()}else blend=1}
 onCurrentFrameChanged:chooseFrame()
 Component.onCompleted:chooseFrame()
 onMoodChanged:{transformed=false;specialStart.stop();specialEnd.stop();if(mood==="offended"&&animate&&visible)specialStart.restart();if(animate&&visible)reaction.restart()}
 onSkinChanged:{transformed=false;specialStart.stop();specialEnd.stop();blink=false}
 onReactionSerialChanged:{if(live)reaction.restart();if(offended&&live)specialStart.restart()}
 onLiveChanged:if(!live){jawEase.complete();lookEaseX.complete();lookEaseY.complete();lidEase.complete();petEase.complete();reaction.stop();fade.stop();blend=1;bounce=0;blink=false;transformed=false;specialStart.stop();specialEnd.stop()}
 NumberAnimation { id:fade;target:root;property:"blend";to:1;duration:360;easing.type:Easing.OutCubic }
 Timer { id:specialStart;interval:420;onTriggered:{root.transformed=true;specialEnd.restart()} }
 Timer { id:specialEnd;interval:1500;onTriggered:root.transformed=false }
 Timer { interval:root.profile[2];repeat:true;running:root.live&&!root.signature&&!root.delighted&&!root.offended;onTriggered:{root.blink=true;blinkEnd.restart()} }
 Timer { id:blinkEnd;interval:115;onTriggered:root.blink=false }
 NumberAnimation on hairPhase { from:0;to:Math.PI*4;duration:root.profile[3]*4;loops:Animation.Infinite;running:root.live }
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
  Image { id:texture;visible:GraphicsInfo.api===GraphicsInfo.Software;width:parent.width*4;height:parent.height*2;x:-(parent.frame%4)*parent.width;y:-Math.floor(parent.frame/4)*parent.height;source:parent.sheet;fillMode:Image.Stretch;sourceSize:Qt.size(root.textureFrameSize*4,root.textureFrameSize*2);smooth:true;mipmap:true;asynchronous:false;cache:true }
  ShaderEffect {
   visible:GraphicsInfo.api!==GraphicsInfo.Software
   anchors.fill:parent
   property var source:texture
   property real frame:parent.frame
   property real jaw:root.jaw
   property real eyelid:parent.frame===0?root.eyelid:0
   property real lookX:root.lookX
   property real lookY:root.lookY
   property vector4d landmarks:Qt.vector4d(root.face[0],root.face[1],root.face[2],root.face[3])
   property vector4d eyes:Qt.vector4d(root.face[4],root.face[5],root.rightEyes[root.resolvedSkin][0],root.rightEyes[root.resolvedSkin][1])
   property real hairSway:root.hairSway
   property real mouthRound:root.rounded
   property real mouthWide:root.widened
   property real blush:root.blush
   property real masked:root.resolvedSkin==="kakashi"?1:0
   fragmentShader:"face.frag.qsb"
  }
 }
 Item { id:portrait;anchors.centerIn:parent;width:parent.width*.90;height:parent.height*.90
  transformOrigin:Item.Bottom
  transform:Translate { x:root.lookX*portrait.width*.025;y:root.lookY*portrait.height*.015-(root.live?root.breath*root.profile[0]*portrait.height*.012+root.manner*portrait.height*(root.resolvedSkin==="naruto"||root.resolvedSkin==="yuji"?.008:.002):0) }
  rotation:(root.live&&root.musicListening?Math.sin(root.musicPhase)*3.5:0)+ (root.live?(root.offended?root.bounce*root.profile[1]:(root.mood==="thinking"&&root.resolvedSkin==="l"?14:root.lookX*root.profile[1]*.25+root.affection*root.profile[1]*.45+root.manner*(root.resolvedSkin==="gojo"?2.4:root.resolvedSkin==="l"?1.8:.7))+root.bounce*root.profile[1]*.6):0)
  scale:root.live?1+root.breath*.009*root.profile[0]+root.bounce*.025*root.profile[0]+root.affection*.018:1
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
 Text { visible:root.mood==="sleepy";anchors.right:parent.right;anchors.top:parent.top;text:"z";color:"#B6BCE1";font.pixelSize:Math.max(10,parent.width*.18);opacity:.45+root.breath*.3 }
 Text { anchors.right:parent.right;anchors.top:parent.top;text:root.delighted?"♥":"";color:"#F698B4";font.pixelSize:Math.max(10,parent.width*.16);opacity:root.affection }
 MouseArea { anchors.fill:parent;hoverEnabled:true;acceptedButtons:Qt.NoButton
  property real travel:0;property real lastX:0;property real lastY:0;property double lastPet:0
  onEntered:{travel=0;lastX=mouseX;lastY=mouseY}
  onPositionChanged:{travel+=Math.abs(mouseX-lastX)+Math.abs(mouseY-lastY);lastX=mouseX;lastY=mouseY;if(travel>width*2&&Date.now()-lastPet>1600){travel=0;lastPet=Date.now();if(typeof win!=="undefined"&&typeof win.act==="function")win.act("pet")}}
 }
}
