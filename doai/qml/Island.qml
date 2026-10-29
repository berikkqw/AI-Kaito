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
    readonly property color ink: dark ? "#FFFFFF" : "#000000"
    readonly property color muted: ink
    readonly property color surface: dark ? "#000000" : "#FFFFFF"
    readonly property color raised: surface
    readonly property color accent: ink
    property var dockItems: ["chat","agents","music","timer","mail"]
    property string dockSignature: ""
    property var agentItems: []
    property string agentSignature:""
    onSChanged: {
        var signature=JSON.stringify(s.dockTabs);if(signature!==dockSignature) { dockSignature=signature;dockItems=s.dockTabs }
        var agents=JSON.stringify(s.agents);if(agents!==agentSignature) { agentSignature=agents;agentItems=s.agents }
        if(s.level===0)input.focus=false
    }
    background:null
    onActiveFocusItemChanged: win.act("form_active",{active:activeFocusItem!==null&&activeFocusItem!==input&&typeof activeFocusItem.text==="string"})
    palette.window:surface
    palette.windowText:ink
    palette.text:ink
    palette.base:raised
    palette.button:raised
    palette.buttonText:ink
    palette.highlight:accent
    palette.highlightedText:surface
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
        width: s.level===0 ? 46 : s.level===3 ? Math.min(660,win.width-16) : 280
        height: s.level===0 ? 30 : s.level===1 ? 52+Math.min(2,Math.max(0,input.lineCount-1))*18 : s.level===2 ? Math.min(s.approval.questions&&s.approval.questions.length?400:330,win.height-16) : Math.min(510,win.height-16)
        radius: s.level===0 ? 15 : s.level===1 ? height/2 : 38
        color:win.surface; border.color:win.ink; border.width:0.6
        clip:true
        onRadiusChanged: win.maskNow()
        onWidthChanged: win.maskNow()
        onHeightChanged: win.maskNow()
        onXChanged: win.maskNow()
        onYChanged: win.maskNow()
        Component.onCompleted: win.maskNow()
        Mascot { anchors.centerIn:parent;width:26;height:26;visible:s.level===0;skin:s.skin;animate:false;mood:s.mood }
        Behavior on width { NumberAnimation { duration:s.reduceMotion?0:280; easing.type:Easing.OutCubic } }
        Behavior on height { NumberAnimation { duration:s.reduceMotion?0:280; easing.type:Easing.OutCubic } }
        Behavior on radius { NumberAnimation { duration:s.reduceMotion?0:280 } }
        Behavior on y { NumberAnimation { duration:s.reduceMotion?0:280; easing.type:Easing.OutCubic } }
        TapHandler { enabled:s.level===0; onTapped:act("expand") }
        DropArea { anchors.fill:parent; onDropped:function(drop) { if(drop.hasUrls) act("attach",{url:drop.urls[0].toString()}); drop.acceptProposedAction() } }
        Item {
            id:content
            anchors.fill:parent; opacity:s.level===0?0:1
            Behavior on opacity { NumberAnimation { duration:s.reduceMotion?0:120 } }
            Item {
                id:pill; x:(parent.width-280)/2; width:280; height:56
                Mascot { x:10; y:8; width:36; height:36; skin:s.skin;mood:s.mood; accessory:s.accessory; bodyColor:s.mascotColor;gazeX:s.gazeX;gazeY:s.gazeY; animate:s.level>0&&!s.reduceMotion
                    TapHandler { onTapped:act("expand") }
                    DragHandler { id:drag; target:null; property real startY:0; onActiveChanged: { if(active) startY=win.y;else act("dock",{y:win.y}) } onTranslationChanged: { if(active) win.y=Math.max(Screen.virtualY,startY+translation.y) } }
                }
                TextArea {
                    id:input; x:52; y:7; width:184; height:Math.min(78,38+Math.max(0,lineCount-1)*18)
                    color:ink; placeholderText:s.name ? tr("island_ask") : tr("name")
                    placeholderTextColor:muted; font.family:"Segoe UI Variable"; font.pixelSize:14
                    wrapMode:TextEdit.Wrap; selectByMouse:true; background:null
                    readOnly:s.busy
                    onActiveFocusChanged:win.act("input_active",{active:activeFocus&&text.length>0})
                    onTextChanged:win.act("input_active",{active:activeFocus&&text.length>0})
                    visible:!(s.level===1&&!activeFocus&&!text.length&&(s.activeLine||s.timerRunning))
                    Keys.onReturnPressed:function(event) { if(event.modifiers&Qt.ShiftModifier) { if(lineCount<3) insert(cursorPosition,"\n") } else { act("send",{text:text}); text="" };event.accepted=true }
                }
                Item { x:52;y:14;width:184;height:35;visible:!input.visible
                    Text { text:s.activeLine||s.timerText;color:ink;font.pixelSize:12;width:parent.width;elide:Text.ElideRight }
                    Rectangle { y:26;height:2;width:parent.width;color:raised;Rectangle { height:2;width:parent.width*((s.selectedSession.step||0)+1)/4;color:accent } }
                    TapHandler { onTapped:input.forceActiveFocus() }
                }
                Item { x:244; y:14; width:24; height:24
                    Icon { anchors.fill:parent; name:input.activeFocus ? input.text.length ? "paperclip":"mic" : "pen"; color:muted }
                    TapHandler { onTapped: { if(!input.activeFocus) input.forceActiveFocus();else if(input.text.length) files.open();else act("voice") } }
                    ToolTip.visible: hover.hovered; ToolTip.text:tr(input.text.length?"attach":"voice")
                    HoverHandler { id:hover }
                }
                Rectangle { visible:s.recording||s.wakeListening;x:48;y:8;width:6;height:6;radius:3;color:win.ink }
            }
            Rectangle { x:20; y:58; width:parent.width-40; height:1; color:dark?win.surface:win.ink; visible:s.level>1 }
            Item {
                id:body; x:24; y:76; width:parent.width-48; height:parent.height-y-(s.level===3?64:20)
                visible:s.level>1
                ColumnLayout { anchors.fill:parent; spacing:12
                    RowLayout { Layout.fillWidth:true
                        Icon { name:s.level===2?"notes":s.page==="addons"?"plus":s.tab; color:win.accent; width:20; height:20 }
                        Text { text:s.approval.id?tr("permissions"):s.page ? tr(s.page) : tr("tab_"+s.tab); color:ink; font.pixelSize:17; font.bold:true; Layout.fillWidth:true;Layout.minimumWidth:0;elide:Text.ElideRight }
                        Text { text:s.time+"  "+s.date; color:muted; font.pixelSize:10; visible:s.level===3 }
                        Row { spacing:2;visible:s.level===3&&s.tab==="claude"&&!s.page&&s.usage>=0; Repeater { model:8;Rectangle { required property int index;width:4;height:12;radius:2;color:s.usage/100*8>index?accent:raised } } }
                        Text { text:s.usage<0?"—":s.usage+"%"; color:accent; font.pixelSize:11; visible:s.level===3&&s.tab==="claude"&&!s.page }
                        Item { width:24; height:24; Icon { anchors.fill:parent; name:"hexagon"; color:muted } TapHandler { onTapped:win.menuOpen=!win.menuOpen } }
                    }
                    Loader { id:pageLoader; Layout.fillWidth:true; Layout.fillHeight:true;asynchronous:true
                        active:s.level>1
                        onLoaded: { if(!s.reduceMotion) pageEnter.restart() }
                        NumberAnimation { id:pageEnter;target:pageLoader;property:"opacity";from:0;to:1;duration:180 }
                        source: s.level===2 ? (s.approval.id?(s.approval.questions&&s.approval.questions.length?"Questions.qml":"Card.qml"):s.page==="voice"||s.page==="voice_download"?"Voice.qml":"Card.qml") : s.page==="addons" ? "Addons.qml" : s.page==="onboarding" ? "Onboarding.qml" : s.page==="settings" ? "Settings.qml" : s.page==="hooks" ? "Hooks.qml" : s.page==="permissions" ? "Permissions.qml" : s.page==="volume" ? "Volume.qml" : s.page==="notetaker"||s.page==="voice_review"?"Notetaker.qml":"Panel.qml"
                    }
                }
            }
            Rectangle {
                id:tabs; height:50;width:Math.min(parent.width-32,tabRow.implicitWidth+16);radius:25
                anchors.horizontalCenter:parent.horizontalCenter;y:parent.height-62;color:surface;border.color:ink;border.width:0.7;visible:s.level===3
                Row { id:tabRow;spacing:4;anchors.centerIn:parent
                    Repeater { model:win.dockItems
                        Item { required property string modelData;width:44;height:40
                            Rectangle { anchors.fill:parent;radius:20;color:s.tab===modelData&&!s.page?ink:surface
                                Behavior on color { ColorAnimation { duration:s.reduceMotion?0:140 } }
                            }
                            Icon { anchors.centerIn:parent;width:21;height:21;name:modelData;color:s.tab===modelData&&!s.page?surface:ink }
                            TapHandler { onTapped:win.act("tab",{tab:modelData}) }
                            HoverHandler { id:tabHover }
                            ToolTip.visible:tabHover.hovered;ToolTip.text:win.tr("tab_"+modelData)
                        }
                    }
                    Item { width:38;height:40;Icon { anchors.centerIn:parent;width:19;height:19;name:"plus";color:ink } TapHandler { onTapped:win.act("addons") } }
                    Item { width:38;height:40;Icon { anchors.centerIn:parent;width:19;height:19;name:"volume";color:ink } TapHandler { onTapped:win.act("volume_panel") } }
                }
            }
            Rectangle { visible:win.menuOpen; z:30; width:190; height:318; anchors.right:parent.right; anchors.rightMargin:20; y:108; color:raised; radius:18; border.color:muted
                Column { anchors.fill:parent; anchors.margins:10; spacing:3
                    Repeater { model:["settings","addons","screen_vision","permissions","audit","clear_chat","hide","quit"]
                        ActionButton { required property string modelData; width:170; height:34; text:tr(modelData); onClicked: { win.menuOpen=false; act(modelData) } }
                    }
                }
            }
        }
    }
}
