import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import QtQuick.Dialogs
ApplicationWindow {
    id:win
    width:Math.min(560,Screen.width);height:Math.min(360,Screen.height);
    readonly property bool messengerExpanded:s.level===3&&["messengers","whatsapp","telegram","instagram"].indexOf(s.tab)>=0&&!s.page&&!s.voiceOnly
    onWidthChanged:Qt.callLater(function(){B.placeWindow()});visible:true;color:"transparent";title:"Do AI"
    flags:Qt.FramelessWindowHint|Qt.WindowStaysOnTopHint|Qt.Tool
    readonly property var s:B.state
    readonly property var character:B.character
    readonly property string characterMood:character.expression||s.mood
    readonly property bool voiceSurface:s.voiceOnly&&!s.approval.id
    readonly property bool panelOpen:s.level>1&&!voiceSurface
    readonly property real shellWidth:voiceSurface?96:s.level===0?46:s.level===1?244:Math.min(520,win.width-12)
    readonly property real shellHeight:voiceSurface?94:s.level===0?30:s.level===1?44:Math.min(win.height-12,s.level===2?260:s.page?310:s.tab==="home"?214:s.tab==="chat"?Math.min(330,270+s.messageCount*20):300)
    property real panelWidth:Math.min(520,width-12)
    property real panelHeight:310
    property int panelLevel:3
    property string panelTab:"home"
    property string panelSource:""
    property bool panelMessenger:false
    property bool pageResident:false
    readonly property bool sensorsOn:B.camera.state.starting||B.conversation.state.active||s.recording||s.wakeListening||s.bargeListening
    font.family:"Segoe UI";font.pixelSize:13
    readonly property bool dark:s.theme==="system"?Application.styleHints.colorScheme===Qt.Dark:s.theme!=="light"
    readonly property color ink:dark?"#FFFFFF":"#000000"
    readonly property color surface:dark?"#000000":"#FFFFFF"
    readonly property color raised:dark?"#131313":"#F5F5F5"
    readonly property color muted:dark?"#A1A1A1":"#666666"
    readonly property color line:dark?"#292929":"#E2E2E2"
    readonly property color hoverFill:dark?"#272727":"#EAEAEA"
    readonly property color accent:ink
    property var dockItems:[]
    property var agentItems:[]
    property string dockSignature:""
    property string agentSignature:""
    property string draftText:""
    property string focusedAgentId:""
    property var chatEditor:null
    property bool focusPending:false
    property bool menuOpen:false
    property bool languageOpen:false
    property bool dialogOpen:false
    onDialogOpenChanged:{updateFormFocus();act("dialog_active",{active:dialogOpen})}
    onSChanged: {
        syncPanel()
        var d=JSON.stringify(s.dockTabs);if(d!==dockSignature){dockSignature=d;dockItems=s.dockTabs}
        var a=JSON.stringify(s.agents);if(a!==agentSignature){agentSignature=a;agentItems=s.agents}
        if(s.level===0||voiceSurface)Qt.callLater(function(){if(s.level===0||voiceSurface){input.focus=false;menuOpen=false;languageOpen=false}})
    }
    // The shell morphs around a stable layout. Keep the outgoing page until the
    // motion settles so teardown and text reflow cannot interrupt the exit.
    function syncPanel(){
        // Read the incoming state directly: derived bindings may still contain
        // the previous frame while onSChanged is being evaluated.
        if(s.level<=1||(s.voiceOnly&&!s.approval.id))return
        pageResident=true
        panelWidth=Math.min(520,win.width-12)
        panelHeight=Math.min(win.height-12,s.level===2?260:s.page?310:s.tab==="home"?214:s.tab==="chat"?Math.min(330,270+s.messageCount*20):300)
        panelLevel=s.level;panelTab=s.tab
        panelMessenger=s.level===3&&["messengers","whatsapp","telegram","instagram"].indexOf(s.tab)>=0&&!s.page
        panelSource=s.level===2?(s.approval.id?(s.approval.questions&&s.approval.questions.length?"Questions.qml":"Card.qml"):s.page==="voice"||s.page==="voice_download"?"Voice.qml":"Card.qml"):s.page==="dictionary"?"Dictionary.qml":s.page==="action_history"?"ActionHistory.qml":s.page==="study"?"Study.qml":s.page==="work"?"WorkSessions.qml":s.page==="phone"?"PhonePairing.qml":s.page==="guidance"?"Guidance.qml":s.page==="personal"?"Personal.qml":s.page==="routines"?"Routines.qml":s.page==="agent_style"?"AgentStyle.qml":s.page==="screen_help"?"ScreenHelp.qml":s.page==="plan"?"PlanUsage.qml":s.page==="catalog"?"Catalog.qml":s.page==="addons"?"Addons.qml":s.page==="onboarding"?"Onboarding.qml":s.page==="settings"?"Settings.qml":s.page==="hooks"?"Hooks.qml":s.page==="permissions"?"Permissions.qml":s.page==="volume"?"Volume.qml":s.page==="notetaker"||s.page==="voice_review"?"Notetaker.qml":"Panel.qml"
    }
    function releasePanel(){
        if((s.level<=1||(s.voiceOnly&&!s.approval.id))&&!island.morphing&&expandedContent.opacity===0)pageResident=false
    }
    onPanelOpenChanged:if(!panelOpen)Qt.callLater(releasePanel)
    onShellWidthChanged:syncPanel()
    onShellHeightChanged:syncPanel()
    Component.onCompleted:syncPanel()
    GuideOverlay {}
    background:null
    palette.window:surface;palette.windowText:ink;palette.text:ink;palette.base:raised;palette.button:raised;palette.buttonText:ink;palette.highlight:ink;palette.highlightedText:surface;palette.placeholderText:muted
    function tr(k){s.language;return B.text(k)}
    function act(k,data){
        var call=B.conversation.state
        if(k==="voice"&&call.active){if(call.phase==="call_listening")B.conversation.finish();else B.action("camera","");return}
        if(["voice_reference","voice_preview","voice_reset","tts_voice","voice_stop"].indexOf(k)>=0&&(call.active||call.pending||call.phase==="call_speaking"))B.conversation.stop()
        B.action(k,data?JSON.stringify(data):"")
    }
    function updateFormFocus(){act("form_active",{active:dialogOpen||(activeFocusItem!==null&&activeFocusItem!==input&&typeof activeFocusItem.cursorPosition==="number"&&!activeFocusItem.readOnly)})}
    function languageName(code){return ({kk:"Қазақша",en:"English",ru:"Русский"})[code]}
    function maskNow(){if(!maskFrame.running)maskFrame.start()}
    function sendDraft(){if(draftText.trim().length&&!s.busy){act("send",{text:draftText});draftText=""}}
    function focusComposer(){if(s.level<2)input.forceActiveFocus();else {focusPending=true;act("tab",{tab:"chat"});if(chatEditor){chatEditor.forceActiveFocus();focusPending=false}}}
    function agentSymbol(a){return a.catalogId==="codex"?"hexagon":a.id==="ollama"?"home":a.id==="claude_cli"?"claude":a.catalogId==="gemini"?"spark":"agents"}
    function duration(minutes){return minutes===10080?tr("quota_week"):minutes>=60&&minutes%60===0?(minutes/60)+" "+tr("hours_short"):minutes?minutes+" "+tr("minutes_short"):tr("quota_window")}
    function resetText(epoch){if(!epoch)return "—";if(epoch<=s.now)return tr("quota_stale");return new Date(epoch*1000).toLocaleString(Qt.locale(s.language),"ddd HH:mm")}
    function symbolFor(label) {
        var icons={camera:"camera",open_folder:"notes",jump_terminal:"claude",record_system:"screen",review_insert:"check",summary_save:"notes",stop_recording:"stop",model_download:"down",attach:"paperclip",cancel:"close",clear_chat:"trash",close:"close",save:"check",continue:"check",start:"play",resume:"play",pause:"pause",stop:"stop",connect:"link",disconnect:"close",refresh:"refresh",add_agent:"plus",activate:"check",open:"play",agent_login:"claude",remove:"trash",tab_agents:"agents",tab_chat:"chat",tab_claude:"claude",tab_notes:"notes",tab_timer:"timer",tab_mail:"mail",tab_music:"music",settings:"settings",skins:"more",allow:"check",deny:"close",always:"shield",copy:"clipboard",new_note:"plus",delete:"trash",notetaker:"mic",install_hooks:"link",uninstall_hooks:"close",check_updates:"refresh",about:"info",open_data:"notes",screen_vision:"screen",permissions:"shield",audit:"notes",hide:"down",quit:"power",addons:"plus",record:"mic",insert:"check",summarize:"notes"};
        for(var key in icons)if(label===tr(key))return icons[key];return "more"
    }

    onActiveFocusItemChanged:updateFormFocus()
    Timer { id:maskFrame;interval:16;running:true;onTriggered:B.mask(island.x,island.y,island.width,island.height,island.radius) }
    onClosing:function(close){close.accepted=false;act("hide")}
    Shortcut { sequence:"Escape";onActivated:act("collapse") }
    Shortcut { sequence:"Ctrl+Return";enabled:!win.messengerExpanded;onActivated:win.sendDraft() }
    Shortcut { sequence:"Ctrl+Right";onActivated:act("cycle_tab",{direction:1}) }
    Shortcut { sequence:"Ctrl+Left";onActivated:act("cycle_tab",{direction:-1}) }
    Shortcut { sequence:"Ctrl+,";onActivated:act("settings") }
    Shortcut { sequence:"Ctrl+P";onActivated:act("pin") }
    Shortcut { sequence:"Ctrl+K";onActivated:act("clear_chat") }
    Connections { target:B;function onFocusInput(){win.focusComposer()} function onReviewText(text){win.draftText=text;win.focusPending=true;if(win.chatEditor)win.chatEditor.forceActiveFocus()} }
    FileDialog { id:files;fileMode:FileDialog.OpenFile;onVisibleChanged:win.dialogOpen=visible;onAccepted:act("attach",{url:selectedFile.toString()}) }
    Rectangle {
        id:island;objectName:"islandSurface";anchors.horizontalCenter:parent.horizontalCenter
        y:0
        width:win.shellWidth
        height:win.shellHeight
        readonly property bool morphing:widthMotion.running||heightMotion.running||radiusMotion.running
        onMorphingChanged:if(!morphing)Qt.callLater(win.releasePanel)
        radius:voiceSurface?28:s.level===0?12:s.level===1?18:24;topLeftRadius:0;topRightRadius:0;color:surface;antialiasing:true
        clip:true
        Rectangle { anchors.fill:parent;anchors.margins:1.5;anchors.topMargin:-1;radius:parent.radius-1.5;topLeftRadius:0;topRightRadius:0;color:"transparent";border.color:voiceSurface?(dark?"#3C3C3C":"#C5C5C5"):line;border.width:1;antialiasing:true }
        onRadiusChanged:win.maskNow();onWidthChanged:win.maskNow();onHeightChanged:win.maskNow();onXChanged:win.maskNow();onYChanged:win.maskNow()
        Behavior on width { NumberAnimation { id:widthMotion;duration:s.reduceMotion?0:420;easing.type:Easing.InOutCubic } }
        Behavior on height { NumberAnimation { id:heightMotion;duration:s.reduceMotion?0:420;easing.type:Easing.InOutCubic } }
        Behavior on radius { NumberAnimation { id:radiusMotion;duration:s.reduceMotion?0:420;easing.type:Easing.InOutCubic } }


        Mascot { id:miniMascot;anchors.horizontalCenter:parent.horizontalCenter;y:2;width:26;height:26;visible:opacity>0;opacity:s.level===0&&!voiceSurface&&island.height<48?1:0;skin:s.skin;animate:!s.reduceMotion;mood:win.characterMood;gazeX:character.gazeX;gazeY:character.gazeY;speechLevel:character.speechLevel;reactionSerial:character.reactionSerial
            Behavior on opacity { NumberAnimation { duration:s.reduceMotion?0:120 } }
        }
        TapHandler { enabled:s.level===0&&!voiceSurface;onTapped:act("expand") }
        Rectangle { visible:s.level===0&&!voiceSurface&&win.sensorsOn;opacity:miniMascot.opacity;x:parent.width-9;y:8;width:5;height:5;radius:2;color:ink }
        Mascot { objectName:"voiceMascot";anchors.centerIn:parent;anchors.verticalCenterOffset:6;width:62;height:62;visible:voiceSurface;skin:s.skin;inkColor:win.ink;surfaceColor:win.surface;mood:win.characterMood;animate:!s.reduceMotion;gazeX:character.gazeX;gazeY:character.gazeY;speechLevel:character.speechLevel;reactionSerial:character.reactionSerial
            TapHandler { onTapped:act("poke");onLongPressed:act("pet") }
        }
        ActionButton { objectName:"voiceClose";visible:voiceSurface;anchors.right:parent.right;anchors.top:parent.top;anchors.rightMargin:5;anchors.topMargin:4;width:24;height:24;symbol:"close";text:tr("stop");onClicked:act("collapse") }
        DropArea { enabled:!voiceSurface; anchors.fill:parent;onDropped:function(drop){if(drop.hasUrls)act("attach",{url:drop.urls[0].toString()});drop.acceptProposedAction()} }
        Item {
            id:pill;objectName:"pillContent";visible:opacity>0;opacity:s.level===1&&!voiceSurface?1:0;enabled:s.level===1&&!voiceSurface;x:(parent.width-width)/2;width:224;height:44
            Behavior on opacity { NumberAnimation { duration:s.reduceMotion||voiceSurface?0:180;easing.type:Easing.OutCubic } }
            Mascot { x:0;y:7;width:30;height:30;skin:s.skin;mood:win.characterMood;gazeX:character.gazeX;gazeY:character.gazeY;speechLevel:character.speechLevel;reactionSerial:character.reactionSerial;animate:!s.reduceMotion
                TapHandler { onTapped:act("poke");onLongPressed:act("pet") }
                DragHandler { target:null;onActiveChanged:if(!active&&translation.y< -8)act("hide") }
            }
            TextField { id:input;x:38;y:6;width:parent.width-68;height:32;text:win.draftText;onTextChanged:win.draftText=text;color:ink;placeholderText:activeFocus?tr("ask_short"):"Do AI";placeholderTextColor:muted;background:null;font.pixelSize:12;readOnly:s.busy;onAccepted:win.sendDraft();onActiveFocusChanged:act("input_active",{active:activeFocus&&text.length>0}) }
            ActionButton { x:parent.width-28;y:8;width:28;height:28;symbol:input.text.length?"paperclip":input.activeFocus?"mic":"down";text:tr(input.text.length?"attach":input.activeFocus?"voice":"open");onClicked:{if(input.text.length)files.open();else if(input.activeFocus)act("voice");else act("expand")} }
            Rectangle { visible:win.sensorsOn;x:30;y:5;width:4;height:4;radius:2;color:ink }
        }
        Item {
            id:expandedContent;objectName:"expandedContent";x:(parent.width-width)/2;y:0;width:win.panelWidth;height:win.panelHeight
            visible:opacity>0;enabled:win.panelOpen;opacity:win.panelOpen?1:0
            onOpacityChanged:if(opacity===0)Qt.callLater(win.releasePanel)
            Behavior on opacity { NumberAnimation { duration:s.reduceMotion||voiceSurface?0:win.panelOpen?300:160;easing.type:Easing.InOutCubic } }
            RowLayout { id:header;objectName:"islandHeader";x:10;y:7;width:parent.width-20;height:26;spacing:3
                ActionButton { width:26;height:24;symbol:"home";text:tr("tab_home");primary:s.tab==="home"&&!s.page;onClicked:act("tab",{tab:"home"}) }
                ActionButton { width:26;height:24;symbol:"chat";text:tr("tab_chat");primary:s.tab==="chat"&&!s.page;onClicked:{act("tab",{tab:"chat"});win.focusComposer()} }
                ActionButton { width:26;height:24;symbol:"plus";text:tr("addons");onClicked:act("addons") }
                Item { Layout.fillWidth:true }
                UsageBadge { source:"claude";onClicked:act("plan",{source:"claude"}) }
                UsageBadge { source:"codex";onClicked:act("plan",{source:"codex"}) }
                ActionButton { width:24;height:24;symbol:"pin";text:tr("keep_open");primary:s.pinned;onClicked:act("pin") }
                ActionButton { width:24;height:24;symbol:"language";text:languageName(s.language);onClicked:{win.languageOpen=!win.languageOpen;win.menuOpen=false} }
                ActionButton { width:24;height:24;symbol:"settings";text:tr("settings");onClicked:act("settings") }
                ActionButton { visible:win.sensorsOn;width:24;height:24;symbol:"camera";text:tr("camera_live");primary:true;onClicked:act("camera") }
                ActionButton { width:24;height:24;symbol:"volume";text:tr("volume");onClicked:act("volume_panel") }
                ActionButton { width:24;height:24;symbol:"down";text:tr("hide");onClicked:act("hide") }
            }
            Rectangle { x:14;y:36;width:parent.width-28;height:1;color:line;opacity:0.55 }
            Item { id:body;x:10;y:42;width:parent.width-20;height:parent.height-y-(win.panelLevel===3?44:10)
                Loader { id:pageLoader;objectName:"islandPageLoader";anchors.fill:parent;asynchronous:true;active:win.pageResident&&!win.panelMessenger
                    onLoaded:if(!s.reduceMotion)pageEnter.restart()
                    NumberAnimation { id:pageEnter;target:pageLoader;property:"opacity";from:0;to:1;duration:130 }
                    source:win.panelSource
                }
            }
            Loader { anchors.fill:body;active:true;source:"Messengers.qml";visible:win.panelMessenger }
            Rectangle { id:tabs;x:10;y:parent.height-39;width:parent.width-20;height:34;radius:17;color:raised;border.color:line;border.width:0.7;visible:win.panelLevel===3
                Flickable { id:dockView;anchors.fill:parent;anchors.margins:3;contentWidth:Math.max(width,tabRow.implicitWidth);contentHeight:28;clip:true;boundsBehavior:Flickable.StopAtBounds
                    Row { id:tabRow;spacing:5;x:Math.max(0,(dockView.width-implicitWidth)/2)
                        Repeater { model:win.dockItems
                            ActionButton { required property string modelData;required property int index;iconOnly:true;width:["whatsapp","telegram","instagram"].indexOf(modelData)>=0?36:30;height:28;symbol:modelData==="messengers"?"chat":modelData;text:tr("tab_"+modelData);primary:s.tab===modelData&&!s.page;onClicked:act("tab",{tab:modelData})
                                Rectangle { visible:(s.messengerUnread[modelData]||0)>0;width:4;height:4;radius:2;color:win.ink;anchors.right:parent.right;anchors.top:parent.top }
                                Shortcut { sequence:"Ctrl+"+(index+1);onActivated:act("tab",{tab:modelData}) }
                            }
                        }
                        ActionButton { width:28;height:28;symbol:"more";text:tr("open");onClicked:{win.menuOpen=!win.menuOpen;win.languageOpen=false} }
                    }
                }
            }
            Rectangle { visible:win.menuOpen;z:30;x:10;y:38;width:208;height:110;color:raised;radius:18;border.color:line
                Grid { anchors.centerIn:parent;columns:4;spacing:8
                    Repeater { model:["settings","camera","screen_vision","permissions","audit","clear_chat","hide","quit"]
                        ActionButton { required property string modelData;iconOnly:true;width:40;height:40;text:tr(modelData);onClicked:{win.menuOpen=false;act(modelData)} }
                    }
                }
            }
            Rectangle { visible:win.languageOpen;z:31;x:10;y:38;width:parent.width-20;height:42;color:raised;radius:18;border.color:line
                Row { anchors.centerIn:parent;spacing:6
                    Repeater { model:["kk","en","ru"]
                        ActionButton { required property string modelData;iconOnly:false;symbol:"";width:120;text:languageName(modelData);primary:s.language===modelData;onClicked:{act("set_language",{language:modelData});win.languageOpen=false} }
                    }
                }
            }
        }
    }
}
