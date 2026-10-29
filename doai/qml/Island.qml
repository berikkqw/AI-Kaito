import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import QtQuick.Dialogs

ApplicationWindow {
    id: win
    width: Math.min(490,Screen.width); height: Math.min(280,Screen.height); visible: true; color: "transparent"
    title: "Do AI"
    flags: Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool
    readonly property var s: B.state
    readonly property bool dark: s.theme === "system" ? Application.styleHints.colorScheme === Qt.Dark : s.theme !== "light"
    readonly property color ink: dark ? "#FFFFFF" : "#000000"
    readonly property color muted: dark ? "#A4A7AE" : "#5C626B"
    readonly property color line: dark ? "#272A30" : "#DCE0E5"
    readonly property color hoverFill: dark ? "#252930" : "#E7EBEF"
    readonly property color surface: dark ? "#000000" : "#FFFFFF"
    readonly property color raised: dark ? "#111317" : "#F2F4F6"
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
    property bool languageOpen:false
    function languageName(code) { return ({kk:"Қазақша",en:"English",ru:"Русский"})[code] }
    function symbolFor(label) {
        var icons={open_folder:"notes",jump_terminal:"claude",record_system:"screen",review_insert:"check",summary_save:"notes",stop_recording:"stop",model_download:"down",attach:"paperclip",cancel:"close",clear_chat:"trash",close:"close",save:"check",continue:"check",start:"play",resume:"play",pause:"pause",stop:"stop",connect:"link",disconnect:"close",refresh:"refresh",add_agent:"plus",activate:"check",open:"play",agent_login:"claude",remove:"trash",tab_agents:"agents",tab_chat:"chat",tab_claude:"claude",tab_notes:"notes",tab_timer:"timer",tab_mail:"mail",tab_music:"music",settings:"settings",skins:"more",allow:"check",deny:"close",always:"shield",copy:"clipboard",new_note:"plus",delete:"trash",notetaker:"mic",install_hooks:"link",uninstall_hooks:"close",check_updates:"refresh",about:"info",open_data:"notes",screen_vision:"screen",permissions:"shield",audit:"notes",hide:"down",quit:"power",addons:"plus",record:"mic",insert:"check",summarize:"notes"};
        for(var key in icons)if(label===tr(key))return icons[key];return "more"
    }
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
        id:island;objectName:"islandSurface"
        anchors.horizontalCenter:parent.horizontalCenter
        y: s.level===0 ? 1 : 6
        width: s.level===0 ? 46 : s.level===3 ? Math.min(460,win.width-12) : s.level===2 ? Math.min(460,win.width-12) : 244
        height: s.level===0 ? 30 : s.level===1 ? 44+Math.min(2,Math.max(0,input.lineCount-1))*16 : Math.min(255,win.height-12)
        radius: s.level===0 ? 15 : s.level===1 ? height/2 : 24
        color:win.surface;antialiasing:true
        Rectangle { anchors.fill:parent;anchors.margins:1.5;radius:Math.max(1,parent.radius-1.5);color:"transparent";border.color:win.line;border.width:1;antialiasing:true }
        // Compose clipped pages together so their scissor state cannot erase the shell.
        layer.enabled:true
        clip:true
        onRadiusChanged: win.maskNow()
        onWidthChanged: win.maskNow()
        onHeightChanged: win.maskNow()
        onXChanged: win.maskNow()
        onYChanged: win.maskNow()
        Component.onCompleted: win.maskNow()
        Mascot { anchors.centerIn:parent;width:26;height:26;visible:s.level===0;skin:s.skin;animate:false;mood:s.mood }
        Rectangle { visible:s.level===0&&s.wakeListening;x:parent.width-9;y:8;width:3;height:3;radius:1.5;color:win.ink }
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
                id:pill; layer.enabled:true;x:10; width:parent.width-20; height:44
                Mascot { x:0; y:7; width:30; height:30; skin:s.skin;mood:s.mood; accessory:s.accessory; bodyColor:s.mascotColor;gazeX:s.gazeX;gazeY:s.gazeY; animate:s.level>0&&!s.reduceMotion
                    TapHandler { onTapped:act("expand") }
                    DragHandler { id:drag; target:null; property real startY:0; onActiveChanged: { if(active) startY=win.y;else act("dock",{y:win.y}) } onTranslationChanged: { if(active) win.y=Math.max(Screen.virtualY,startY+translation.y) } }
                }
                TextArea {
                    id:input; x:36; y:5; width:parent.width-68; height:Math.min(64,34+Math.max(0,lineCount-1)*16)
                    color:ink; placeholderText:s.name ? (activeFocus||s.level===3?tr("ask_short"):"") : tr("name")
                    placeholderTextColor:muted; font.family:"Segoe UI Variable"; font.pixelSize:12
                    wrapMode:TextEdit.Wrap; selectByMouse:true; background:null
                    readOnly:s.busy
                    onActiveFocusChanged:win.act("input_active",{active:activeFocus&&text.length>0})
                    onTextChanged:win.act("input_active",{active:activeFocus&&text.length>0})
                    visible:!(s.level===1&&!activeFocus&&!text.length&&(s.activeLine||s.timerRunning))
                    Keys.onReturnPressed:function(event) { if(event.modifiers&Qt.ShiftModifier) { if(lineCount<3) insert(cursorPosition,"\n") } else { act("send",{text:text}); text="" };event.accepted=true }
                }
                Item { x:36;y:12;width:parent.width-70;height:28;visible:!input.visible
                    Text { text:s.activeLine||s.timerText;color:ink;font.pixelSize:12;width:parent.width;elide:Text.ElideRight }
                    Rectangle { y:26;height:2;width:parent.width;color:raised;Rectangle { height:2;width:parent.width*((s.selectedSession.step||0)+1)/4;color:accent } }
                    TapHandler { onTapped:input.forceActiveFocus() }
                }
                Item { x:parent.width-24; y:12; width:20; height:20
                    Icon { anchors.fill:parent; name:input.activeFocus ? input.text.length ? "paperclip":"mic" : "pen"; color:muted }
                    TapHandler { onTapped: { if(!input.activeFocus) input.forceActiveFocus();else if(input.text.length) files.open();else act("voice") } }
                    ToolTip.visible: hover.hovered; ToolTip.text:tr(input.text.length?"attach":"voice")
                    HoverHandler { id:hover }
                }
                Rectangle { visible:s.recording||s.wakeListening;x:30;y:5;width:4;height:4;radius:3;color:win.ink }
            }
            Item {
                id:body;x:14;y:76;width:parent.width-28;height:parent.height-y-(s.level===3?43:10)
                visible:s.level>1
                ColumnLayout { anchors.fill:parent;spacing:4
                    Loader { id:pageLoader; layer.enabled:true;Layout.fillWidth:true; Layout.fillHeight:true;Layout.minimumHeight:0;asynchronous:true
                        active:s.level>1
                        onLoaded: { if(!s.reduceMotion) pageEnter.restart() }
                        NumberAnimation { id:pageEnter;target:pageLoader;property:"opacity";from:0;to:1;duration:180 }
                        source: s.level===2 ? (s.approval.id?(s.approval.questions&&s.approval.questions.length?"Questions.qml":"Card.qml"):s.page==="voice"||s.page==="voice_download"?"Voice.qml":"Card.qml") : s.page==="addons" ? "Addons.qml" : s.page==="onboarding" ? "Onboarding.qml" : s.page==="settings" ? "Settings.qml" : s.page==="hooks" ? "Hooks.qml" : s.page==="permissions" ? "Permissions.qml" : s.page==="volume" ? "Volume.qml" : s.page==="notetaker"||s.page==="voice_review"?"Notetaker.qml":"Panel.qml"
                    }
                }
            }
            RowLayout {
                layer.enabled:true;x:14;y:43;width:parent.width-28;spacing:5;visible:s.level>1
                ActionButton { symbol:"home";text:tr("tab_home");width:26;height:26;onClicked:win.act("tab",{tab:"home"}) }
                Text { text:s.page?tr(s.page):tr("tab_"+s.tab);color:ink;font.pixelSize:12;font.weight:Font.DemiBold;Layout.fillWidth:true;Layout.minimumWidth:0;elide:Text.ElideRight }
                UsageBadge { agent:win.agentItems.length?win.agentItems[0]:({});onClicked:win.act("tab",{tab:"home"}) }
                ActionButton { symbol:"agents";text:tr("tab_agents");onClicked:win.act("agents") }
                ActionButton { symbol:"language";text:win.languageName(s.language);onClicked:{win.languageOpen=!win.languageOpen;win.menuOpen=false} }
                ActionButton { symbol:"settings";text:tr("settings");onClicked:{win.menuOpen=!win.menuOpen;win.languageOpen=false} }
                ActionButton { symbol:"down";text:tr("hide");onClicked:win.act("hide") }
            }
            Rectangle {
                id:tabs;height:34;width:parent.width-28;radius:17
                anchors.horizontalCenter:parent.horizontalCenter;y:parent.height-40;color:raised;border.color:line;border.width:1;visible:s.level===3
                Flickable { id:dockView;layer.enabled:true;anchors.fill:parent;anchors.margins:3;contentWidth:Math.max(width,tabRow.implicitWidth);contentHeight:28;clip:true;boundsBehavior:Flickable.StopAtBounds
                    Row { id:tabRow;x:Math.max(0,(dockView.width-implicitWidth)/2);spacing:3
                        Repeater { model:win.dockItems
                            ActionButton { required property string modelData;iconOnly:!primary;height:28;symbol:modelData;text:tr("tab_"+modelData);primary:s.tab===modelData&&!s.page;onClicked:win.act("tab",{tab:modelData}) }
                        }
                        ActionButton { width:26;height:28;symbol:"plus";text:tr("addons");onClicked:win.act("addons") }
                        ActionButton { width:26;height:28;symbol:"volume";text:tr("volume");onClicked:win.act("volume_panel") }
                    }
                }
            }
            Rectangle { visible:win.menuOpen;z:30;x:14;y:76;width:parent.width-28;height:150;color:raised;radius:18;border.color:line
                Grid { anchors.centerIn:parent;columns:2;spacing:7
                    Repeater { model:["settings","addons","screen_vision","permissions","audit","clear_chat","hide","quit"]
                        ActionButton { required property string modelData;iconOnly:false;width:185;text:tr(modelData);onClicked:{win.menuOpen=false;win.act(modelData)} }
                    }
                }
            }
            Rectangle { visible:win.languageOpen;z:31;x:14;y:76;width:parent.width-28;height:42;color:raised;radius:18;border.color:line
                Row { anchors.centerIn:parent;spacing:4
                    Repeater { model:["kk","en","ru"]
                        ActionButton { required property string modelData;iconOnly:false;symbol:"";width:112;text:win.languageName(modelData);primary:s.language===modelData;onClicked:{win.act("set_language",{language:modelData});win.languageOpen=false} }
                    }
                }
            }
        }
    }
}
