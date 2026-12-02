import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import QtQuick.Dialogs
ApplicationWindow {
    id:win
    MusicWindow { id:musicPopup }
    ClaudeWindow { id:claudePopup }
    function openClaudeWindow(){claudePopup.openBeside()}
    Connections { target:B;function onClaudeWindowRequested(){win.openClaudeWindow()} }
    Connections { target:B;function onMusicWindowRequested(){musicPopup.openBeside()} }
    // Keep the native host compact; the desktop backdrop has its own GPU clip.
    readonly property real availablePanelWidth:Math.min(420,Screen.width-12)
    readonly property real availablePanelHeight:Math.min(468,Screen.height-12)
    property real hostWidth:availablePanelWidth
    property real hostHeight:Math.min(225,availablePanelHeight)
    width:Math.max(1,Math.ceil(hostWidth));height:Math.max(1,Math.ceil(hostHeight))
    readonly property bool messengerExpanded:s.level===3&&["messengers","whatsapp","telegram","instagram"].indexOf(s.tab)>=0&&!s.page&&!s.voiceOnly
    onWidthChanged:Qt.callLater(function(){B.placeWindow()});visible:true;color:"transparent";title:"Do AI"
    flags:Qt.FramelessWindowHint|Qt.WindowStaysOnTopHint|Qt.Tool
    readonly property var s:B.state
    readonly property var character:B.character
    readonly property string characterMood:s.mood==="speaking"||s.mood==="listening"?s.mood:character.expression||s.mood
    readonly property bool voiceSurface:s.voiceOnly&&!s.approval.id
    readonly property var nowPlaying:B.mediaState.session&&(B.mediaState.playing||!B.music.state.playing)?B.mediaState:B.music.state
    readonly property bool musicActive:!!nowPlaying.playing
    property double lastPageWheel:0
    property real wheelTravel:0
    property int pageDirection:1
    property bool dashboardPending:false
    Timer { id:dashboardDelay;interval:150;onTriggered:{
        if(s.level!==3||win.voiceSurface||win.dialogOpen||s.approval.id)return;
        if(win.dashboardPending?(s.page||s.tab!=="home"):(s.page!=="quick_panel"))return;
        win.act(win.dashboardPending?"quick_panel":"tab",win.dashboardPending?{}:{tab:"home"});
    } }
    function switchDashboard(open) {
        if(dialogOpen||s.approval.id||s.level!==3)return;
        pageDirection=open?1:-1;
        if(s.reduceMotion){act(open?"quick_panel":"tab",open?{}:{tab:"home"});return;}
        dashboardPending=open;pageExit.restart();dashboardDelay.restart();
    }
    function pageWheel(event) {
        if(dialogOpen||s.approval.id||s.level!==3 || !(s.page==="quick_panel"||(!s.page&&s.tab==="home"))) { event.accepted=false;return; }
        var dy=event.pixelDelta.y!==0?event.pixelDelta.y:event.angleDelta.y;
        if(!dy){event.accepted=false;return;}
        if(Date.now()-lastPageWheel<650){event.accepted=true;return;}
        wheelTravel=(wheelTravel*dy<0?0:wheelTravel)+dy;
        if(Math.abs(wheelTravel)>=60){var down=wheelTravel<0;wheelTravel=0;if(down!== (s.page==="quick_panel")){lastPageWheel=Date.now();switchDashboard(down);}}
        event.accepted=true;
    }
    property bool dropping:false
    readonly property bool panelOpen:s.level>1&&!voiceSurface
    readonly property real shellWidth:voiceSurface?96:s.level===0?(musicActive?70:46):s.level===1?244:availablePanelWidth
    readonly property real expandedHeight:Math.min(s.level===3&&((s.tab==="chat"&&!s.page)||s.page==="translator"||s.page==="academic")?440:225,availablePanelHeight)
    readonly property real shellHeight:voiceSurface?94:s.level===0?30:s.level===1?44:expandedHeight
    property real panelWidth:availablePanelWidth
    property real panelHeight:225
    property int panelLevel:3
    property string panelTab:"home"
    property string panelSource:""
    readonly property bool homeDockVisible:panelLevel===3&&panelTab==="home"&&panelSource==="Panel.qml"
    property bool panelMessenger:false
    property bool pageResident:false
    readonly property bool monitorOn:!!(s.screenMonitor&&s.screenMonitor.enabled)
    readonly property color monitorColor:s.screenMonitor&&s.screenMonitor.error?negative:sectionColor("screen_help")
    readonly property int phoneOnline:(B.phone.state.onlineCount||0)+(B.iphone.state.connected?1:0)
    readonly property bool sensorsOn:monitorOn||B.camera.state.starting||B.conversation.state.active||s.recording||s.wakeListening||s.bargeListening
    font.family:"Segoe UI Variable Text";font.pixelSize:13
    readonly property bool dark:s.theme==="system"?Application.styleHints.colorScheme===Qt.Dark:s.theme==="dark"||s.theme==="glass"
    readonly property color ink:dark?"#F6F8FF":"#172B46"
    readonly property bool glass:s.theme==="glass"
    readonly property real corner:s.panelRadius||16
    readonly property real glassDensity:typeof s.glassOpacity==="number"?s.glassOpacity:.82
    readonly property color surface:glass?Qt.rgba(.08,.10,.14,(s.glassBlur===0||s.glassAvailable)?(.08+.42*glassDensity):.96):dark?"#1C1E24":"#F4F4F6"
    readonly property color raised:glass?Qt.rgba(.92,.95,1,.055+.065*glassDensity):dark?"#292C33":"#FFFFFF"
    readonly property color muted:glass?"#CCD4E2":dark?"#A4A8B3":"#52647C"
    readonly property color line:glass?"#32E4EFFF":dark?"#48515B":"#D8DAE0"
    readonly property color hoverFill:glass?"#30E5EEFF":dark?"#252832":"#E9ECF3"
    readonly property var activeAgentRow:agentItems.find(function(a){return a.id===s.activeAgent})||({id:s.activeAgent})
    readonly property color accent:sectionColor(s.page||s.tab)
    readonly property real lightStrength:typeof s.glowStrength==="number"?Math.max(0,Math.min(1,s.glowStrength)):.75
    property real micEnergy:Math.min(1,Math.max(0,s.micLevel||0))
    Behavior on micEnergy { NumberAnimation { duration:s.reduceMotion?0:100;easing.type:Easing.OutSine } }
    property real spectrumHue:.53
    readonly property var characterStyle:(s.skinOptions||[]).find(function(row){return row.id===s.skin})||({})
    readonly property color illuminationColor:(characterStyle.primary||accent)
    NumberAnimation on spectrumHue { from:0;to:1;duration:24000;loops:Animation.Infinite;running:false }
    readonly property color positive:dark?"#5BDBA1":"#178554"
    readonly property color caution:dark?"#F4BE62":"#A56C10"
    readonly property color negative:dark?"#F47786":"#C13750"
    property var dockItems:[]
    property var agentItems:[]
    property string dockSignature:""
    property string agentSignature:""
    property string draftText:""
    property var chatDrafts:({})
    property string draftChatId:""
    property string focusedAgentId:""
    property bool agentPickerOpen:false
    property var chatEditor:null
    property bool focusPending:false
    property bool menuOpen:false
    property bool languageOpen:false
    property bool dialogOpen:false
    onDialogOpenChanged:{updateFormFocus();act("dialog_active",{active:dialogOpen})}
    onSChanged: {
        if(s.level<=1||voiceSurface){dashboardDelay.stop();pageExit.stop();pageLoader.opacity=1;pageLoader.slide=0}
        syncPanel()
        syncDock()
        syncChatDraft()
        var a=JSON.stringify(s.agents);if(a!==agentSignature){agentSignature=a;agentItems=s.agents}
        if(s.level===0||voiceSurface)Qt.callLater(function(){if(s.level===0||voiceSurface){input.focus=false;menuOpen=false;languageOpen=false}})
    }
    onPhoneOnlineChanged:syncDock()
    function syncChatDraft(){var id=s.currentChat||"";if(id===draftChatId)return;if(draftChatId)chatDrafts[draftChatId]=draftText;draftChatId=id;draftText=chatDrafts[id]||""}
    function syncDock(){var rows=(s.dockTabs||[]).slice();if(rows.indexOf("translator")<0)rows.push("translator");var d=JSON.stringify(rows);if(d!==dockSignature){dockSignature=d;dockItems=rows}}
    function t(kk,ru,en){return s.language==="kk"?kk:s.language==="ru"?ru:en}
    function tint(c,a){var v=Qt.lighter(c,1);return Qt.rgba(v.r,v.g,v.b,a)}
    function brandKey(a){var id=String(a.brand||a.catalogId||a.id||a||"").replace("catalog_",""),n=String(a.name||id).toLowerCase();if(id==="anthropic"||id==="claude_cli"||n.indexOf("claude")>=0)return "claude";if(id==="grok_web"||n.indexOf("grok")>=0)return "grok";if(id==="codex"||n.indexOf("openai")>=0)return "openai";if(id==="copilot"||id==="github")return "githubcopilot";if(id==="hermes")return "hermesagent";return id}
    function brandColor(a){var key=brandKey(a),colors={claude:dark?"#E6A085":"#AC5334",openai:dark?"#63D4AA":"#158463",gemini:dark?"#92A9FF":"#526AD0",githubcopilot:dark?"#B5A1FF":"#7655C0",hermesagent:dark?"#F6C87A":"#A36B14",amp:dark?"#F99AA7":"#BC4A60",lmstudio:dark?"#C0A2FF":"#7853B3",mistral:dark?"#FFAC62":"#AD5B15",deepseek:dark?"#93AEFF":"#4C69CD"};return colors[key]||((key==="grok"||key==="ollama"||key==="cursor"||key==="opencode")?ink:(dark?"#A9B9F9":"#586BA9"))}
    function sectionColor(section){var colors={whatsapp:dark?"#25F58D":"#087F46",telegram:dark?"#26BCFF":"#0078B8",instagram:dark?"#FF48AE":"#B51C73",binance:"#F0B90B"};return colors[section]||ink}

    function statusColor(a){var status=a.status||(a.limited?"limited":a.kind==="launcher"?(a.installed?"ready":"offline"):"unknown");return status==="ready"?positive:status==="offline"||status==="limited"?negative:caution}
    function statusText(a){if(a.web)return t("Сайт ашылады · аккаунт пен лимит тексерілмеген","Сайт доступен · аккаунт и лимит не проверены","Website launcher · account and quota unverified");if(a.limited||a.status==="limited")return tr("quota_reached");if(a.kind==="launcher")return tr(a.installed?"agent_installed":"agent_missing");return a.status==="ready"?t("Қосылған","Подключён","Connected"):a.status==="offline"?t("Қосылмаған","Не подключён","Not connected"):t("Қосылым тексерілмеген","Соединение не проверено","Connection unverified")}
    function remaining(a){if(a.limited)return 0;var values=[];if(a.usage>=0)values.push(100-a.usage);if(a.weekly>=0)values.push(100-a.weekly);return values.length?Math.max(0,Math.min(100,Math.min.apply(Math,values))):-1}
    function quotaColor(value){return value<0?muted:value>40?positive:value>15?caution:negative}
    function quotaText(a){var value=remaining(a);return value<0?(a.id==="ollama"?"∞":"—"):Math.round(value)+"%"}
    // The shell morphs around a stable layout. Keep the outgoing page until the
    // motion settles so teardown and text reflow cannot interrupt the exit.
    function syncPanel(){
        // Read the incoming state directly: derived bindings may still contain
        // the previous frame while onSChanged is being evaluated.
        if(s.level<=1||(s.voiceOnly&&!s.approval.id))return
        pageUnload.stop();pageResident=true
        panelWidth=availablePanelWidth
        panelHeight=Math.min(s.level===3&&((s.tab==="chat"&&!s.page)||s.page==="translator"||s.page==="academic")?440:225,availablePanelHeight)
        panelLevel=s.level;panelTab=s.tab
        panelMessenger=s.level===3&&["messengers","whatsapp","telegram","instagram"].indexOf(s.tab)>=0&&!s.page
        panelSource=s.level===2?(s.approval.id?(s.approval.questions&&s.approval.questions.length?"Questions.qml":"Card.qml"):s.page==="voice"||s.page==="voice_download"?"Voice.qml":"Card.qml"):s.page==="account"?"Account.qml":s.page==="academic"?"Academic.qml":s.page==="translator"?"Translator.qml":s.page==="alarms"?"Alarms.qml":s.page==="business"?"BusinessHub.qml":s.page==="quick_panel"?"QuickPanel.qml":s.page==="home_agents"?"HomeAgents.qml":s.page==="binance"?"Binance.qml":s.page==="workspace"?"Workspace.qml":s.page==="dictionary"?"Dictionary.qml":s.page==="action_history"?"ActionHistory.qml":s.page==="study"?"Study.qml":s.page==="work"?"WorkSessions.qml":s.page==="phone"?"PhonePairing.qml":s.page==="guidance"?"Guidance.qml":s.page==="personal"?"Personal.qml":s.page==="routines"?"Routines.qml":s.page==="agent_style"?"AgentStyle.qml":s.page==="screen_help"?"ScreenHelp.qml":s.page==="plan"?"PlanUsage.qml":s.page==="catalog"?"Catalog.qml":s.page==="appearance"?"Appearance.qml":s.page==="addons"?"Addons.qml":s.page==="onboarding"?"Onboarding.qml":s.page==="settings"?"Settings.qml":s.page==="hooks"?"Hooks.qml":s.page==="permissions"?"Permissions.qml":s.page==="volume"?"Volume.qml":s.page==="notetaker"||s.page==="voice_review"?"Notetaker.qml":"Panel.qml"
    }
    Timer { id:pageUnload;interval:1400;onTriggered:if(!win.panelOpen&&!island.morphing)win.pageResident=false }
    function releasePanel(){if(!panelOpen&&!island.morphing&&expandedContent.opacity===0)pageUnload.restart()}
    function prepareMorph(){
        B.surfaceAnimating(true)
        hostWidth=Math.max(hostWidth,shellWidth);hostHeight=Math.max(hostHeight,shellHeight)
        syncPanel()
        Qt.callLater(function(){if(!island.morphing)settleMorph()})
    }
    function settleMorph(){
        hostWidth=shellWidth;hostHeight=shellHeight
        Qt.callLater(function(){if(!island.morphing){B.surfaceAnimating(false);maskNow();releasePanel()}})
    }
    onPanelOpenChanged:if(!panelOpen)Qt.callLater(releasePanel)
    onShellWidthChanged:prepareMorph()
    onShellHeightChanged:prepareMorph()
    Component.onCompleted:{syncPanel();settleMorph()}
    GuideOverlay {}
    background:null
    palette.window:surface;palette.windowText:ink;palette.text:ink;palette.base:raised;palette.button:raised;palette.buttonText:ink;palette.highlight:accent;palette.highlightedText:surface;palette.placeholderText:muted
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
        var icons={camera:"camera",open_folder:"notes",jump_terminal:"claude",record_system:"screen",review_insert:"check",summary_save:"notes",stop_recording:"stop",model_download:"down",attach:"paperclip",cancel:"close",clear_chat:"trash",close:"close",save:"check",continue:"check",start:"play",resume:"play",pause:"pause",stop:"stop",connect:"link",disconnect:"close",refresh:"refresh",add_agent:"plus",activate:"check",open:"play",agent_login:"claude",remove:"trash",tab_agents:"agents",tab_chat:"chat",tab_claude:"claude",tab_notes:"notes",tab_timer:"timer",tab_mail:"mail",tab_music:"music",settings:"settings",skins:"more",allow:"check",deny:"close",always:"shield",copy:"clipboard",new_note:"plus",delete:"trash",notetaker:"mic",install_hooks:"link",uninstall_hooks:"close",check_updates:"refresh",about:"info",open_data:"notes",screen_vision:"screen",permissions:"shield",audit:"notes",hide:"down",quit:"power",addons:"plus",record:"mic",insert:"check",summarize:"notes",clear_all:"trash",pin:"pin",translate:"language",fix_text:"pen",apply_diff:"check"};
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
        id:island;objectName:"islandSurface";x:(win.width-width)/2
        y:0
        width:win.shellWidth
        height:win.shellHeight
        readonly property bool morphing:widthMotion.running||heightMotion.running||radiusMotion.running
        onMorphingChanged:{if(morphing)B.surfaceAnimating(true);else Qt.callLater(win.settleMorph)}
        radius:voiceSurface?28:s.level===0?12:s.level===1?18:win.corner;topLeftRadius:0;topRightRadius:0;color:surface;antialiasing:true
        clip:true
        Rectangle { anchors.left:parent.left;anchors.right:parent.right;anchors.top:parent.top;height:voiceSurface?62:win.panelOpen?140:40;opacity:win.lightStrength*(dark?.22:.16);visible:s.level>0;gradient:Gradient { GradientStop { position:0;color:win.illuminationColor } GradientStop { position:.6;color:win.tint(win.illuminationColor,.2) } GradientStop { position:1;color:"transparent" } } }
        LiquidGlass { anchors.fill:parent;visible:win.glass;radius:island.radius;strength:typeof s.glassSheen==="number"?s.glassSheen:.65;tilt:win.character.gazeX||0 }
        GlowFrame { anchors.fill:parent;radius:island.radius;topFlat:true;light:win.illuminationColor;strength:win.lightStrength*(voiceSurface?.3+.7*win.micEnergy:.65) }
        Rectangle { anchors.fill:parent;anchors.margins:1.5;anchors.topMargin:-1;radius:parent.radius-1.5;topLeftRadius:0;topRightRadius:0;color:"transparent";border.color:voiceSurface?(dark?"#3C3C3C":"#C5C5C5"):line;border.width:1;antialiasing:true }
        VoiceNeon { anchors.fill:parent;z:45;radius:island.radius;topFlat:true
            active:win.voiceSurface||s.recording||s.mood==="listening"||s.mood==="speaking"
            level:Math.max(s.micLevel||0,character.speechLevel||0)
            light:win.illuminationColor;reduceMotion:s.reduceMotion;intensity:Math.max(.65,win.lightStrength)
        }
        onRadiusChanged:win.maskNow();onWidthChanged:win.maskNow();onHeightChanged:win.maskNow();onXChanged:win.maskNow();onYChanged:win.maskNow()
        Behavior on width { NumberAnimation { id:widthMotion;duration:s.reduceMotion?0:420;easing.type:Easing.OutCubic } }
        Behavior on height { NumberAnimation { id:heightMotion;duration:s.reduceMotion?0:420;easing.type:Easing.OutCubic } }
        Behavior on radius { NumberAnimation { id:radiusMotion;duration:s.reduceMotion?0:420;easing.type:Easing.OutCubic } }


        Mascot { id:miniMascot;objectName:"musicMascot";anchors.horizontalCenter:parent.horizontalCenter;anchors.horizontalCenterOffset:win.musicActive?-10:0;y:2;width:26;height:26;visible:opacity>0;opacity:s.level===0&&!voiceSurface&&island.height<48?1:0;skin:s.skin;animate:!s.reduceMotion;mood:win.characterMood;gazeX:character.gazeX;gazeY:character.gazeY;speechLevel:character.speechLevel;speechMouth:character.speechMouth;speechRound:character.speechRound;speechWide:character.speechWide;reactionSerial:character.reactionSerial
            Behavior on opacity { NumberAnimation { duration:s.reduceMotion?0:120 } }
        }
        TapHandler { enabled:s.level===0&&!voiceSurface;onTapped:act("expand") }
        Rectangle { visible:s.companionFocus===true&&s.focusAlert===true;x:parent.width-16;y:3;width:5;height:5;radius:3;color:"#F2BB62"
            TapHandler { onTapped:win.act("focus_alert_clear") }
        }
        Rectangle { visible:s.level===0&&!voiceSurface&&win.sensorsOn;opacity:miniMascot.opacity;x:parent.width-9;y:8;width:5;height:5;radius:2.5;color:monitorOn?monitorColor:win.positive }
        Mascot { objectName:"voiceMascot";anchors.centerIn:parent;anchors.verticalCenterOffset:6;width:62;height:62;visible:voiceSurface;skin:s.skin;inkColor:win.ink;surfaceColor:win.surface;mood:win.characterMood;animate:!s.reduceMotion;gazeX:character.gazeX;gazeY:character.gazeY;speechLevel:character.speechLevel;speechMouth:character.speechMouth;speechRound:character.speechRound;speechWide:character.speechWide;reactionSerial:character.reactionSerial
            TapHandler { onTapped:act("poke");onLongPressed:act("pet") }
        }
        ActionButton { objectName:"voiceClose";visible:voiceSurface;anchors.right:parent.right;anchors.top:parent.top;anchors.rightMargin:5;anchors.topMargin:4;width:24;height:24;symbol:"close";text:tr("stop");onClicked:act("collapse") }
        Rectangle { visible:voiceSurface&&monitorOn;x:8;y:11;width:6;height:6;radius:3;color:monitorColor }
        DropArea { enabled:!voiceSurface; anchors.fill:parent
            onEntered:function(drag){if(drag.hasUrls){win.dropping=true;if(s.tab!=="github"||s.page)act("tab",{tab:"chat"})}else drag.accepted=false}
            onExited:win.dropping=false
            onDropped:function(drop){win.dropping=false;if(drop.hasUrls&&drop.urls.length){act(s.tab==="github"&&!s.page?"github_select":"attach",{url:drop.urls[0].toString()});drop.acceptProposedAction()}}
        }
        FileBasket { z:50;anchors.fill:parent;anchors.topMargin:40;anchors.bottomMargin:8;visible:win.dropping||files.visible }
        Row { objectName:"musicIndicator";visible:win.musicActive&&s.level===0&&!voiceSurface;anchors.right:parent.right;anchors.rightMargin:s.level===0?8:40;y:s.level===0?10:16;spacing:2
            Repeater { model:3;Rectangle { required property int index;width:2;height:4+index*2;color:win.ink;radius:1;SequentialAnimation on height { running:win.musicActive&&!s.reduceMotion;loops:Animation.Infinite;NumberAnimation { to:12;duration:280+index*90 } NumberAnimation { to:3;duration:330+index*50 } } } }
        }
        Item {
            id:pill;objectName:"pillContent";visible:opacity>0;opacity:s.level===1&&!voiceSurface?1:0;enabled:s.level===1&&!voiceSurface;x:(parent.width-width)/2;width:224;height:44
            Behavior on opacity { NumberAnimation { duration:s.reduceMotion||voiceSurface?0:180;easing.type:Easing.OutCubic } }
            Mascot { x:0;y:7;width:30;height:30;skin:s.skin;mood:win.characterMood;gazeX:character.gazeX;gazeY:character.gazeY;speechLevel:character.speechLevel;speechMouth:character.speechMouth;speechRound:character.speechRound;speechWide:character.speechWide;reactionSerial:character.reactionSerial;animate:!s.reduceMotion
                TapHandler { onTapped:act("poke");onLongPressed:act("pet") }
                DragHandler { target:null;onActiveChanged:if(!active&&translation.y< -8)act("hide") }
            }
            TextField { id:input;x:38;y:6;width:parent.width-68;height:32;text:win.draftText;onTextChanged:win.draftText=text;color:ink;placeholderText:activeFocus?tr("ask_short"):win.musicActive?(win.nowPlaying.title||"Do AI"):"Do AI";placeholderTextColor:muted;background:null;font.pixelSize:12;readOnly:s.busy;onAccepted:win.sendDraft();onActiveFocusChanged:act("input_active",{active:activeFocus&&text.length>0}) }
            ActionButton { x:parent.width-28;y:8;width:28;height:28;symbol:input.text.length?"paperclip":input.activeFocus?"mic":"down";text:tr(input.text.length?"attach":input.activeFocus?"voice":"open");onClicked:{if(input.text.length)files.open();else if(input.activeFocus)act("voice");else act("expand")} }
            Rectangle { visible:win.sensorsOn;x:30;y:5;width:4;height:4;radius:2;color:monitorOn?monitorColor:win.positive }
        }
        Item {
            id:expandedContent;objectName:"expandedContent";x:(parent.width-width)/2;y:0;width:win.panelWidth;height:win.panelHeight
            visible:opacity>0;enabled:win.panelOpen;opacity:win.panelOpen?1:0
            onOpacityChanged:if(opacity===0)Qt.callLater(win.releasePanel)
            Behavior on opacity { NumberAnimation { duration:s.reduceMotion||voiceSurface?0:win.panelOpen?300:360;easing.type:Easing.InOutCubic } }
            MouseArea { anchors.fill:parent;acceptedButtons:Qt.NoButton;onWheel:function(wheel){win.pageWheel(wheel)} }
            RowLayout { id:header;objectName:"islandHeader";x:10;y:7;width:parent.width-20;height:26;spacing:3
                ActionButton { width:26;height:24;symbol:"home";text:tr("tab_home");primary:s.tab==="home"&&!s.page;onClicked:act("tab",{tab:"home"}) }
                ActionButton { width:26;height:24;symbol:"chat";text:tr("tab_chat");primary:s.tab==="chat"&&!s.page;onClicked:{act("tab",{tab:"chat"});win.focusComposer()} }
                ActionButton { width:26;height:24;symbol:"plus";text:tr("addons");onClicked:act("addons") }
                ActionButton { width:26;height:24;symbol:"spark";text:win.t("Кейіпкерлер","Персонажи","Characters");accent:win.ink;tinted:true;primary:s.page==="appearance";onClicked:act("appearance") }
                ActionButton { width:26;height:24;symbol:s.page==="quick_panel"?"up":"down";text:win.t("Құралдар","Инструменты","Tools");onClicked:win.switchDashboard(s.page!=="quick_panel") }
                Item { Layout.fillWidth:true }
                ActionButton { objectName:"accountProfileButton";width:24;height:24;symbol:"personal";text:win.t("Менің профилім","Мой профиль","My profile");onClicked:act("account") }
                ActionButton { objectName:"screenMonitorIndicator";visible:monitorOn;width:26;height:24;symbol:"screen";accent:win.monitorColor;primary:true;text:win.t("Экран бақылауы · тоқтату","Наблюдение за экраном · остановить","Screen watching · stop");onClicked:act("screen_monitor_stop") }
                ActionButton { width:24;height:24;symbol:"pin";text:tr("keep_open");primary:s.pinned;onClicked:act("pin") }
                ActionButton { width:24;height:24;symbol:"language";text:languageName(s.language);onClicked:{win.languageOpen=!win.languageOpen;win.menuOpen=false} }
                ActionButton { visible:B.camera.state.starting||B.camera.state.active||B.conversation.state.active;width:24;height:24;symbol:"camera";text:tr("camera_live");primary:true;onClicked:act("camera") }
                ActionButton { width:24;height:24;symbol:"down";text:tr("hide");onClicked:act("hide") }
            }
            Rectangle { x:14;y:36;width:parent.width-28;height:1;opacity:.18+win.lightStrength*.45;gradient:Gradient { orientation:Gradient.Horizontal;GradientStop { position:0;color:"transparent" } GradientStop { position:.22;color:win.illuminationColor } GradientStop { position:.78;color:win.illuminationColor } GradientStop { position:1;color:"transparent" } } }
            Item { id:body;clip:true;x:10;y:42;width:parent.width-20;height:parent.height-y-(win.homeDockVisible?44:10)
                BusyIndicator { anchors.centerIn:parent;width:24;height:24;visible:pageLoader.status===Loader.Loading;running:visible }
                Loader { id:pageLoader;objectName:"islandPageLoader";anchors.fill:parent;asynchronous:true;active:win.pageResident&&!win.panelMessenger
                    onLoaded:{if(!s.reduceMotion)pageEnter.restart();else{pageEnter.stop();opacity=1;slide=0}}
                    NumberAnimation { id:pageExit;target:pageLoader;property:"opacity";to:0;duration:140;easing.type:Easing.InOutQuad }
                    ParallelAnimation { id:pageEnter
                        NumberAnimation { target:pageLoader;property:"opacity";from:0;to:1;duration:280 }
                        NumberAnimation { target:pageLoader;property:"slide";from:win.pageDirection*16;to:0;duration:420;easing.type:Easing.OutCubic }
                    }
                    property real slide:0
                    transform:Translate { y:pageLoader.slide }
                    source:win.panelSource
                }
            }
            Loader { anchors.fill:body;active:true;source:"Messengers.qml";visible:win.panelMessenger }
            Rectangle { id:tabs;objectName:"homeDock";visible:win.homeDockVisible;x:10;y:parent.height-39;width:parent.width-20;height:32;radius:12;color:win.raised;border.color:win.line
                HoverHandler { id:dockHover }
                Rectangle { x:12;y:1;width:parent.width-24;height:1;color:win.tint(win.ink,.12) }
                Row { id:dockRow;anchors.centerIn:parent;spacing:2
                    Repeater { model:win.dockItems
                        DockButton { required property string modelData;width:Math.min(34,(tabs.width-8)/(win.dockItems.length+1)-2);height:28;symbol:modelData;text:win.tr("tab_"+modelData);accent:win.sectionColor(modelData);primary:win.s.tab===modelData;onClicked:win.act("tab",{tab:modelData})
                            objectName:"dock-"+modelData
                            magnification:!win.s.reduceMotion&&dockHover.hovered?1+.28*Math.max(0,1-Math.abs(dockHover.point.position.x-(dockRow.x+x+width/2))/52):1
                            unread:(win.s.messengerUnread[modelData]||0)>0
                        }
                    }
                    DockButton { width:26;height:28;symbol:"plus";magnification:hovered&&!win.s.reduceMotion?1.18:1;text:win.t("Панельді баптау","Настроить панель","Customize dock");onClicked:win.act("addons") }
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
