import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import QtQuick.Dialogs

ApplicationWindow {
    id: win
    width: Math.min(720,Screen.width); height: Math.min(590,Screen.height); visible: true; color: "transparent"
    title: "Do AI"
    flags: Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool
    readonly property var s: B.state
    readonly property bool dark: s.theme === "system" ? Application.styleHints.colorScheme === Qt.Dark : s.theme !== "light"
    readonly property color ink: dark ? "#ECEEF2" : "#353B45"
    readonly property color muted: dark ? "#9298A6" : "#69727F"
    readonly property color surface: dark ? "#17191F" : "#D6D6D6"
    readonly property color raised: dark ? "#252830" : "#EBEBED"
    readonly property color accent: s.tab === "claude" ? (dark?"#E4A173":"#945A32") : (dark?"#AABCD7":"#566B89")
    background:null
    palette.window:surface
    palette.windowText:ink
    palette.text:ink
    palette.base:raised
    palette.button:raised
    palette.buttonText:ink
    palette.highlight:accent
    palette.highlightedText:"#20232A"
    palette.placeholderText:muted
    property bool menuOpen: false
    function tr(k) { s.language; return B.text(k) }
    function act(k, data) { B.action(k, data ? JSON.stringify(data) : "") }
    function maskNow() { B.mask(island.x,island.y,island.width,island.height,island.radius) }
    // The bridge binds the native window after engine.load(), before this timer fires.
    Timer { interval:1;running:true;repeat:false;onTriggered:win.maskNow() }
    onClosing: function(close) { close.accepted=false; act("hide") }
    Shortcut { sequence: "Escape"; onActivated: act("collapse") }
    Connections { target:B; function onFocusInput() { input.forceActiveFocus() } function onReviewText(text) { input.text=text;input.forceActiveFocus() } }
    FileDialog { id: files; fileMode:FileDialog.OpenFile; onAccepted:act("attach",{url:selectedFile.toString()}) }

    Rectangle {
        id:island
        anchors.horizontalCenter:parent.horizontalCenter
        y: s.level===0 ? 0 : 8
        width: s.level===0 ? 76 : s.level===3 ? Math.min(680,win.width-16) : 320
        height: s.level===0 ? 5 : s.level===1 ? 56+Math.min(2,Math.max(0,input.lineCount-1))*18 : s.level===2 ? Math.min(s.approval.questions&&s.approval.questions.length?400:330,win.height-16) : Math.min(540,win.height-16)
        radius: s.level===0 ? 3 : s.level===1 ? height/2 : 36
        color:win.surface; border.color: dark ? "#363940" : "#EFEFF0"; border.width:1
        clip:true
        onRadiusChanged: win.maskNow()
        onWidthChanged: win.maskNow()
        onHeightChanged: win.maskNow()
        onXChanged: win.maskNow()
        onYChanged: win.maskNow()
        Component.onCompleted: win.maskNow()
        Behavior on width { NumberAnimation { duration:s.reduceMotion?0:280; easing.type:Easing.OutBack; easing.overshoot:0.3 } }
        Behavior on height { NumberAnimation { duration:s.reduceMotion?0:280; easing.type:Easing.OutBack; easing.overshoot:0.3 } }
        Behavior on radius { NumberAnimation { duration:s.reduceMotion?0:280 } }
        Behavior on y { NumberAnimation { duration:s.reduceMotion?0:280; easing.type:Easing.OutCubic } }
        TapHandler { enabled:s.level===0; onTapped:act("wake") }
        DropArea { anchors.fill:parent; onDropped:function(drop) { if(drop.hasUrls) act("attach",{url:drop.urls[0].toString()}); drop.acceptProposedAction() } }
        Item {
            id:content
            anchors.fill:parent; opacity:s.level===0?0:1
            Behavior on opacity { NumberAnimation { duration:s.reduceMotion?0:120 } }
            Item {
                id:pill; x:(parent.width-320)/2; width:320; height:56
                Mascot { x:10; y:8; width:40; height:40; mood:s.mood; accessory:s.accessory; bodyColor:s.mascotColor;gazeX:s.gazeX;gazeY:s.gazeY; animate:s.level>0&&!s.reduceMotion
                    TapHandler { onTapped:act("expand") }
                    DragHandler { id:drag; target:null; property real startY:0; onActiveChanged: { if(active) startY=win.y;else act("dock",{y:win.y}) } onTranslationChanged: { if(active) win.y=Math.max(Screen.virtualY,startY+translation.y) } }
                }
                TextArea {
                    id:input; x:60; y:9; width:208; height:Math.min(78,38+Math.max(0,lineCount-1)*18)
                    color:ink; placeholderText:s.name ? tr("island_ask") : tr("name")
                    placeholderTextColor:muted; font.family:"Segoe UI Variable"; font.pixelSize:14
                    wrapMode:TextEdit.Wrap; selectByMouse:true; background:null
                    readOnly:s.busy
                    visible:!(s.level===1&&!activeFocus&&!text.length&&(s.activeLine||s.timerRunning))
                    Keys.onReturnPressed:function(event) { if(event.modifiers&Qt.ShiftModifier) { if(lineCount<3) insert(cursorPosition,"\n") } else { act("send",{text:text}); text="" };event.accepted=true }
                }
                Item { x:60;y:14;width:208;height:35;visible:!input.visible
                    Text { text:s.activeLine||s.timerText;color:ink;font.pixelSize:12;width:parent.width;elide:Text.ElideRight }
                    Rectangle { y:26;height:2;width:parent.width;color:raised;Rectangle { height:2;width:parent.width*((s.selectedSession.step||0)+1)/4;color:accent } }
                    TapHandler { onTapped:input.forceActiveFocus() }
                }
                Item { x:278; y:16; width:24; height:24
                    Icon { anchors.fill:parent; name:input.activeFocus ? input.text.length ? "paperclip":"mic" : "pen"; color:muted }
                    TapHandler { onTapped: { if(!input.activeFocus) input.forceActiveFocus();else if(input.text.length) files.open();else act("voice") } }
                    ToolTip.visible: hover.hovered; ToolTip.text:tr(input.text.length?"attach":"voice")
                    HoverHandler { id:hover }
                }
                Rectangle { visible:s.recording||s.wakeListening;x:48;y:8;width:6;height:6;radius:3;color:"#E88D82" }
            }
            Rectangle { x:20; y:58; width:parent.width-40; height:1; color:dark?"#30333A":"#C5C7CA"; visible:s.level>1 }
            Item {
                id:body; x:24; y:76; width:parent.width-48; height:parent.height-y-(s.level===3?64:20)
                visible:s.level>1
                ColumnLayout { anchors.fill:parent; spacing:12
                    RowLayout { Layout.fillWidth:true
                        Icon { name:s.level===2?"notes":s.tab; color:win.accent; width:20; height:20 }
                        Text { text:s.approval.id?tr("permissions"):s.page ? tr(s.page) : tr("tab_"+s.tab); color:ink; font.pixelSize:17; font.bold:true; Layout.fillWidth:true;Layout.minimumWidth:0;elide:Text.ElideRight }
                        Text { text:s.time+"  "+s.date; color:muted; font.pixelSize:10; visible:s.level===3 }
                        Row { spacing:2;visible:s.level===3&&s.usage>=0; Repeater { model:8;Rectangle { required property int index;width:4;height:12;radius:2;color:s.usage/100*8>index?accent:raised } } }
                        Text { text:s.usage<0?"—":s.usage+"%"; color:accent; font.pixelSize:11; visible:s.level===3 }
                        Item { width:24; height:24; Icon { anchors.fill:parent; name:"hexagon"; color:muted } TapHandler { onTapped:win.menuOpen=!win.menuOpen } }
                    }
                    Loader { id:pageLoader; Layout.fillWidth:true; Layout.fillHeight:true
                        active:s.level>1
                        onLoaded: { if(!s.reduceMotion) pageEnter.restart() }
                        NumberAnimation { id:pageEnter;target:pageLoader;property:"opacity";from:0;to:1;duration:180 }
                        source: s.level===2 ? (s.approval.id?(s.approval.questions&&s.approval.questions.length?"Questions.qml":"Card.qml"):s.page==="voice"||s.page==="voice_download"?"Voice.qml":"Card.qml") : s.page==="onboarding" ? "Onboarding.qml" : s.page==="settings" ? "Settings.qml" : s.page==="hooks" ? "Hooks.qml" : s.page==="permissions" ? "Permissions.qml" : s.page==="volume" ? "Volume.qml" : s.page==="notetaker"||s.page==="voice_review"?"Notetaker.qml":"Panel.qml"
                    }
                }
            }
            Rectangle {
                id:tabs; x:16; y:parent.height-56; width:parent.width-32; height:42; radius:20; color:raised; visible:s.level===3
                Rectangle { x:6+Math.max(0,["home","claude","music","chat","timer","inbox","clipboard","notes"].indexOf(s.tab))*49;y:4;width:106;height:34;radius:17;color:s.tab==="claude"?"#563C2F":"#434B5A";Behavior on x { NumberAnimation { duration:s.reduceMotion?0:240;easing.type:Easing.OutBack;easing.overshoot:0.2 } } }
                Row { id:tabRow; x:6; anchors.verticalCenter:parent.verticalCenter; spacing:2
                    Repeater { model:["home","claude","music","chat","timer","inbox","clipboard","notes"]
                        Item { id:tabItem; required property string modelData; width:s.tab===modelData?106:47; height:34
                            Behavior on width { NumberAnimation { duration:s.reduceMotion?0:180; easing.type:Easing.OutCubic } }

                            Icon { x:12; y:7; width:20; height:20; name:modelData; color:s.tab===modelData?"#F3E6DB":muted }
                            Text { x:39; anchors.verticalCenter:parent.verticalCenter; text:tr("tab_"+modelData); color:"#F3E6DB"; font.pixelSize:11; visible:s.tab===modelData; width:63; elide:Text.ElideRight }
                            TapHandler { onTapped:act("tab",{tab:modelData}) }
                        }
                    }
                    Item { width:30; height:34; Icon { x:4; y:7; width:20; height:20; name:"volume"; color:muted } TapHandler { onTapped:act("volume_panel") } }
                }
            }
            Rectangle { visible:win.menuOpen; z:30; width:190; height:281; anchors.right:parent.right; anchors.rightMargin:20; y:108; color:raised; radius:18; border.color:muted
                Column { anchors.fill:parent; anchors.margins:10; spacing:3
                    Repeater { model:["settings","screen_vision","permissions","audit","clear_chat","hide","quit"]
                        ActionButton { required property string modelData; width:170; height:34; text:tr(modelData); onClicked: { win.menuOpen=false; act(modelData) } }
                    }
                }
            }
        }
    }
}
