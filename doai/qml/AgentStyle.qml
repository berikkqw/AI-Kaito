import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
ColumnLayout {
    id:root;objectName:"agentStylePage";spacing:7
    property string selectedId:""
    property string selectedSkin:"agent"
    property bool resetting:false
    property bool remoteAgent:false
    property string selectedEndpoint:""
    readonly property var storedStyles:win.s.agentPreferences||({})
    readonly property var skinOptions:win.s.skinOptions||[{id:"agent",label:"Agent",primary:"#B7ADFF"},{id:"orbit",label:"Orbit",primary:"#B7ADFF"},{id:"cat",label:"Cat",primary:"#FFC98C"}]
    readonly property var skinChoice:skinOptions.find(function(row){return row.id===selectedSkin})||skinOptions[0]
    readonly property color skinAccent:skinChoice?skinChoice.primary:"#B7ADFF"
    onStoredStylesChanged:if(resetting&&!storedStyles[selectedId]){resetting=false;load(selectedId)}
    function say(kk,ru,en){return win.s.language==="kk"?kk:win.s.language==="ru"?ru:en}
    function previewSkin(value){
        if(value!=="agent")return value
        var row=win.agentItems.find(function(item){return item.id===selectedId})||{}
        var brand=row.brand||row.catalogId||row.id||""
        if(["anthropic","claude_cli"].indexOf(brand)>=0)return "claude"
        if(["codex","codex_cli","chatgpt"].indexOf(brand)>=0)return "openai"
        if(["grok_web","xai"].indexOf(brand)>=0)return "grok"
        if(["githubcopilot","copilot"].indexOf(brand)>=0)return "github"
        return ["claude","grok","openai","gemini","github","mistral","deepseek","ollama"].indexOf(brand)>=0?brand:"orbit"
    }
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
        selectedSkin=(win.s.agentSkins||{})[identifier]||style.skin||win.s.skinChoice||"agent"
        if(!skinOptions.some(function(row){return row.id===selectedSkin}))selectedSkin="gojo"
    }
    Component.onCompleted:{var id=win.focusedAgentId||win.s.activeAgent;var ix=win.agentItems.findIndex(function(a){return a.id===id});agent.currentIndex=Math.max(0,ix);if(win.agentItems.length)load(win.agentItems[agent.currentIndex].id)}
    RowLayout { Layout.fillWidth:true
        RoundedCombo { id:agent;objectName:"styleAgentSelector";Layout.fillWidth:true;model:win.agentItems;textRole:"name";valueRole:"id";onActivated:root.load(currentValue) }
        ActionButton { symbol:"check";iconOnly:false;text:win.tr("save");primary:true;enabled:root.selectedId.length>0;onClicked:win.act("agent_style_save",{id:root.selectedId,personality:personality.text,voice:voice.modes[voice.currentIndex],gender:gender.currentIndex===1?"male":"female",skin:root.selectedSkin,share_memory:shareMemory.checked}) }
        ActionButton { symbol:"refresh";text:root.say("Әдепкі баптау","Сбросить стиль","Reset style");enabled:root.selectedId.length>0;onClicked:{root.resetting=true;win.act("agent_style_reset",{id:root.selectedId})} }
        ActionButton { symbol:"spark";accent:win.illuminationColor;tinted:true;text:root.say("Кейіпкерлер","Персонажи","Characters");onClicked:win.act("appearance") }
    }
    ScrollView { id:scroll;objectName:"agentStyleScroll";Layout.fillWidth:true;Layout.fillHeight:true;Layout.minimumHeight:0;clip:true;ScrollBar.horizontal.policy:ScrollBar.AlwaysOff
        ColumnLayout { width:scroll.availableWidth-5;spacing:9
            Rectangle { Layout.fillWidth:true;Layout.preferredHeight:78;radius:20;color:Qt.rgba(root.skinAccent.r,root.skinAccent.g,root.skinAccent.b,0.08);border.color:Qt.rgba(root.skinAccent.r,root.skinAccent.g,root.skinAccent.b,0.24)
                RowLayout { anchors.fill:parent;anchors.margins:10;spacing:12
                    Mascot { Layout.preferredWidth:58;Layout.preferredHeight:58;skin:root.previewSkin(root.selectedSkin);mood:"happy";animate:!win.s.reduceMotion }
                    ColumnLayout { Layout.fillWidth:true;spacing:4
                        Text { text:root.skinChoice?root.skinChoice.label:"";color:win.ink;font.pixelSize:14;font.weight:Font.DemiBold }
                        Text { text:root.selectedSkin==="agent"?root.say("Фирмалық кейіпкер","Фирменный персонаж","Branded companion"):root.say("Курсорға қарайды · сөйлегенде қимылдайды","Следит за курсором · оживает с голосом","Follows your cursor · responds to voice");color:win.muted;font.pixelSize:11;wrapMode:Text.Wrap;Layout.fillWidth:true }
                    }
                }
            }
            Flow { Layout.fillWidth:true;spacing:5
                Repeater { model:root.skinOptions
                    ActionButton { id:skinButton;required property var modelData;property color tint:modelData.primary;width:46;height:45;text:modelData.label;primary:root.selectedSkin===modelData.id
                        background:Rectangle { radius:15;color:skinButton.hovered?Qt.rgba(skinButton.tint.r,skinButton.tint.g,skinButton.tint.b,0.15):win.raised;border.color:root.selectedSkin===skinButton.modelData.id?skinButton.tint:win.line;border.width:root.selectedSkin===skinButton.modelData.id?1.6:1
                            Behavior on color { ColorAnimation { duration:win.s.reduceMotion?0:130 } }
                        }
                        contentItem:Item { Mascot { anchors.centerIn:parent;width:34;height:34;skin:root.previewSkin(skinButton.modelData.id);mood:skinButton.hovered?"happy":"idle";animate:skinButton.hovered&&!win.s.reduceMotion } }
                        onClicked:root.selectedSkin=modelData.id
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
