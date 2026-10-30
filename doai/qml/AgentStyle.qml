import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
ColumnLayout {
    id:root;objectName:"agentStylePage";spacing:7
    property string selectedId:""
    property string selectedSkin:"orbit"
    property bool resetting:false
    property bool remoteAgent:false
    property string selectedEndpoint:""
    readonly property var storedStyles:win.s.agentPreferences||({})
    onStoredStylesChanged:if(resetting&&!storedStyles[selectedId]){resetting=false;load(selectedId)}
    function say(kk,ru,en){return win.s.language==="kk"?kk:win.s.language==="ru"?ru:en}
    function load(identifier){
        selectedId=identifier
        var style=(win.s.agentPreferences||{})[identifier]||{}
        var row=win.agentItems.find(function(item){return item.id===identifier})||{}
        selectedEndpoint=row.endpoint||""
        remoteAgent=row.kind==="compatible"&&!/^https?:\/\/(localhost|127\.0\.0\.1|\[::1\])(:[0-9]+)?(\/|$)/i.test(selectedEndpoint)
        shareMemory.checked=style.share_memory===true
        personality.text=style.personality||""
        voice.currentIndex=Math.max(0,voice.modes.indexOf(style.voice||"inherit"))
        gender.currentIndex=style.gender==="male"?1:0
        selectedSkin=style.skin||(win.s.agentSkins||{})[identifier]||win.s.skin||"orbit"
    }
    Component.onCompleted:{var id=win.focusedAgentId||win.s.activeAgent;var ix=win.agentItems.findIndex(function(a){return a.id===id});agent.currentIndex=Math.max(0,ix);if(win.agentItems.length)load(win.agentItems[agent.currentIndex].id)}
    RowLayout { Layout.fillWidth:true
        RoundedCombo { id:agent;objectName:"styleAgentSelector";Layout.fillWidth:true;model:win.agentItems;textRole:"name";valueRole:"id";onActivated:root.load(currentValue) }
        ActionButton { symbol:"check";iconOnly:false;text:win.tr("save");primary:true;enabled:root.selectedId.length>0;onClicked:win.act("agent_style_save",{id:root.selectedId,personality:personality.text,voice:voice.modes[voice.currentIndex],gender:gender.currentIndex===1?"male":"female",skin:root.selectedSkin,share_memory:shareMemory.checked}) }
        ActionButton { symbol:"refresh";text:root.say("Әдепкі баптау","Сбросить стиль","Reset style");enabled:root.selectedId.length>0;onClicked:{root.resetting=true;win.act("agent_style_reset",{id:root.selectedId})} }
    }
    ScrollView { id:scroll;objectName:"agentStyleScroll";Layout.fillWidth:true;Layout.fillHeight:true;Layout.minimumHeight:0;clip:true;ScrollBar.horizontal.policy:ScrollBar.AlwaysOff
        ColumnLayout { width:scroll.availableWidth-5;spacing:9
            RowLayout { Layout.fillWidth:true;spacing:10
                Mascot { Layout.preferredWidth:58;Layout.preferredHeight:58;skin:root.selectedSkin;mood:"happy";animate:!win.s.reduceMotion }
                Flow { Layout.fillWidth:true;spacing:3
                    Repeater { model:["orbit","seed","ribbon","cat","ghost","moth","nova"]
                        ActionButton { required property string modelData;width:43;height:42;text:modelData;primary:root.selectedSkin===modelData
                            background:Rectangle { radius:14;color:win.raised;border.color:root.selectedSkin===modelData?win.ink:win.line;border.width:root.selectedSkin===modelData?1.5:1 }
                            contentItem:Item { Mascot { anchors.centerIn:parent;width:29;height:29;skin:modelData;mood:"idle";animate:false } }
                            onClicked:root.selectedSkin=modelData
                        }
                    }
                }
            }
            Text { text:root.say("Мінезі","Характер","Personality");color:win.ink;font.pixelSize:12 }
            TextArea { id:personality;Layout.fillWidth:true;Layout.preferredHeight:66;color:win.ink;padding:10;font.pixelSize:12;wrapMode:TextEdit.Wrap;selectByMouse:true;placeholderTextColor:win.muted;placeholderText:root.say("Мысалы: сабырлы, қысқа сөйлейді, жеңіл әзілдейді. Бос қалса — жалпы мінез.","Например: спокойный, отвечает кратко, с лёгким юмором. Пусто — общий характер.","For example: calm, concise, gently funny. Leave empty to inherit.");onTextChanged:if(text.length>1200)text=text.slice(0,1200);background:Rectangle { radius:15;color:win.raised;border.color:personality.activeFocus?win.muted:win.line } }
            RowLayout { Layout.fillWidth:true
                RoundedCombo { id:voice;property var modes:["inherit","system","natural","clone"];model:[root.say("Жалпы дауыс","Общий голос","Default voice"),win.tr("voice_system"),win.tr("voice_natural"),win.tr("voice_cloned")];Layout.fillWidth:true }
                RoundedCombo { id:gender;visible:voice.currentIndex===2||(voice.currentIndex===0&&win.s.ttsVoice==="natural");model:[root.say("Әйел","Женский","Female"),root.say("Ер","Мужской","Male")];Layout.preferredWidth:105 }
            }
            Text { visible:voice.currentIndex===2&&!win.s.naturalConsent;text:root.say("Табиғи дауыс үшін Дауыс баптауында интернет сервисіне рұқсат беріңіз. Әзірге жүйелік дауыс қолданылады.","Для естественного голоса разрешите интернет-сервис в настройках голоса. Пока используется системный голос.","Allow the online service in Voice settings for a natural voice. System voice is used until then.");color:win.muted;font.pixelSize:11;wrapMode:Text.Wrap;Layout.fillWidth:true }
            Text { visible:voice.currentIndex===3&&!win.s.voiceReference;text:root.say("Дауыс баптауында үлгі қосыңыз. Әзірге жүйелік дауыс қолданылады.","Добавьте образец в настройках голоса. Пока используется системный голос.","Add a reference in Voice settings. System voice is used until then.");color:win.muted;font.pixelSize:11;wrapMode:Text.Wrap;Layout.fillWidth:true }
            Text { text:root.say("Бұл стиль тек таңдалған агентке қолданылады.","Стиль применяется только к выбранному агенту.","This style applies only to the selected agent.");color:win.muted;font.pixelSize:11;wrapMode:Text.Wrap;Layout.fillWidth:true }
            RoundedCheck { id:shareMemory;objectName:"styleShareMemory";visible:root.remoteAgent;Layout.fillWidth:true;text:root.say("Жеке жад пен жоспарды осы AI-ға жіберу","Передавать память и план этому AI","Send personal memory and plan to this AI") }
            Text { visible:root.remoteAgent;text:root.selectedEndpoint;textFormat:Text.PlainText;color:win.muted;font.pixelSize:11;wrapMode:Text.WrapAnywhere;Layout.fillWidth:true }
            Text { visible:root.remoteAgent;text:win.s.sharePersonalContext?root.say("Қоссаңыз, осы агентке және оған автоматты ауысқанда жад пен жоспар сұраумен бірге жіберіледі.","При включении память и план передаются с запросами, в том числе при автоматическом переключении на этого агента.","When enabled, memory and plan are included in requests, including automatic fallback to this agent."):root.say("Жад бөлімінде жалпы бөлісу өшірулі. Осы рұқсат оны өздігінен қоспайды.","Общая передача отключена в разделе памяти. Это разрешение не включает её автоматически.","Global sharing is off in Memory. This permission does not turn it on.");color:win.muted;font.pixelSize:11;wrapMode:Text.Wrap;Layout.fillWidth:true }
        }
    }
    Text { visible:win.s.error.length>0;text:win.s.error;color:win.ink;font.pixelSize:11;wrapMode:Text.Wrap;Layout.fillWidth:true }
}
