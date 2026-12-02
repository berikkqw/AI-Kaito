import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
ScrollView {
    id:root;objectName:"agentsPage";clip:true;property bool adding:false
    property string editingId:""
    property string editingBrand:""
    property var modelItems:[]
    readonly property string modelKey:JSON.stringify(win.s.agentModels||[])
    onModelKeyChanged:modelItems=win.s.agentModels||[]
    readonly property string setupKey:JSON.stringify(win.s.agentSetup||{})
    onSetupKeyChanged:if(win.s.agentSetup&&win.s.agentSetup.id)loadSetup(win.s.agentSetup)
    Component.onCompleted:if(win.s.agentSetup&&win.s.agentSetup.id)loadSetup(win.s.agentSetup)
    function loadSetup(row){editingId=row.id||"";editingBrand=row.brand||"";name.text=row.name||"";endpoint.text=row.endpoint||"";modelName.editText=row.model||"";protocol.currentIndex=row.protocol==="responses"?1:0;kind.currentIndex=0;key.text="";adding=true}

    readonly property var selected:win.agentItems.find(function(a){return a.id===(win.focusedAgentId||win.s.activeAgent)})||win.activeAgentRow
    function quotaHint(a){var rows=[a.name,win.statusText(a)];if(!a.limited){if(a.usage>=0)rows.push(win.duration(300)+": "+Math.round(100-a.usage)+"%");if(a.weekly>=0)rows.push(win.duration(10080)+": "+Math.round(100-a.weekly)+"%");if(a.usage<0&&a.weekly<0)rows.push(a.id==="ollama"?win.t("Жергілікті модель · API лимиті жоқ","Локальная модель · без API-лимита","Local model · no API quota"):win.tr("quota_unknown"))}return rows.join(" · ")}
    ColumnLayout { width:root.availableWidth;spacing:9
        RowLayout { Layout.fillWidth:true;spacing:5
            BrandLogo { agent:root.selected;Layout.preferredWidth:23;Layout.preferredHeight:23 }
            Text { text:root.selected.name||"";color:win.ink;font.pixelSize:12;elide:Text.ElideRight;Layout.fillWidth:true;visible:!root.adding }
            Rectangle { width:6;height:6;radius:3;color:win.statusColor(root.selected) }
            ActionButton { visible:!root.adding&&root.selected.kind!=="launcher"&&root.selected.kind!=="setup";symbol:"link";text:win.t("Байланысты тексеру","Проверить подключение","Test connection");enabled:!win.s.agentChecking;onClicked:win.act("agent_check",{id:root.selected.id}) }
            ActionButton { visible:!root.adding&&(root.selected.kind==="compatible"||root.selected.kind==="setup");symbol:"pen";text:win.t("Байланысты өзгерту","Изменить подключение","Edit connection");onClicked:win.act("agent_configure",{id:root.selected.id}) }
            ActionButton { visible:!root.adding&&root.selected.id==="anthropic";symbol:"link";text:win.tr("connect");onClicked:win.act("settings") }
            ActionButton { visible:!root.adding;symbol:"settings";text:win.tr("agent_style");onClicked:{win.focusedAgentId=root.selected.id;win.act("agent_style")} }
            ActionButton { visible:!root.adding;symbol:"chat";text:win.t("Жаңа чат","Новый чат","New chat");enabled:root.selected.kind!=="launcher"&&root.selected.kind!=="setup";onClicked:win.act("chat_new",{agent:root.selected.id,mode:"general"}) }
            ActionButton { visible:!root.adding&&(root.selected.id==="claude_cli"||root.selected.catalogId==="codex");symbol:"info";text:win.tr("usage_title");onClicked:win.act("plan",{source:root.selected.catalogId==="codex"?"codex":"claude"}) }
            ActionButton { visible:!root.adding&&root.selected.id==="claude_cli";symbol:"external";text:win.tr("agent_login");onClicked:win.act("launch_agent",{id:root.selected.id}) }
            ActionButton { visible:!root.adding&&root.selected.kind!=="chat"&&root.selected.kind!=="setup"&&!root.selected.web;symbol:"trash";text:win.tr("remove");onClicked:win.act(root.selected.catalogId?"catalog_toggle":"remove_agent",{id:root.selected.catalogId||root.selected.id}) }
            Item { Layout.fillWidth:true }
            ActionButton { visible:!root.adding;symbol:"refresh";text:win.tr("fallback_hint");primary:win.s.autoFallback;onClicked:win.act("auto_fallback",{enabled:!win.s.autoFallback}) }
            ActionButton { symbol:"agents";text:win.tr("agent_catalog");onClicked:win.act("catalog") }
            ActionButton { symbol:root.adding?"close":"plus";text:win.tr(root.adding?"cancel":"add_agent");primary:root.adding;onClicked:{if(root.adding)root.adding=false;else root.loadSetup({})} }
        }
        RoundedCombo { id:agentFilter;Layout.fillWidth:true;model:[win.t("Барлығы · A–Z","Все · A–Z","All · A–Z"),win.t("Дайын","Готовы","Ready"),win.t("Жергілікті","Локальные","Local")] }
        GridLayout { visible:!root.adding;Layout.fillWidth:true;columns:4;columnSpacing:7;rowSpacing:7
            Repeater { model:win.agentItems.filter(function(a){return a.kind!=="launcher"&&(agentFilter.currentIndex!==1||a.status==="ready")&&(agentFilter.currentIndex!==2||a.id==="ollama")}).sort(function(a,b){return (a.name||a.id).localeCompare(b.name||b.id)})
                Button { id:agentTile;required property var modelData;Layout.fillWidth:true;Layout.preferredWidth:110;implicitHeight:88;enabled:!win.s.busy;hoverEnabled:true
                    readonly property real remaining:win.remaining(modelData)
                    readonly property color brand:win.brandColor(modelData)
                    readonly property bool selected:win.s.activeAgent===modelData.id
                    Accessible.name:root.quotaHint(modelData)
                    background:Rectangle { radius:19;color:win.raised;border.width:agentTile.activeFocus||agentTile.selected?1.5:1;border.color:agentTile.activeFocus||agentTile.selected?win.tint(agentTile.brand,0.7):win.line
                        Rectangle { anchors.fill:parent;radius:parent.radius;opacity:agentTile.down?.28:agentTile.hovered?.2:agentTile.selected?.15:.07
                            gradient:Gradient { GradientStop { position:0;color:agentTile.brand } GradientStop { position:1;color:"transparent" } }
                            Behavior on opacity { NumberAnimation { duration:win.s.reduceMotion?0:160 } }
                        }
                        GlowFrame { anchors.fill:parent;radius:19;light:agentTile.brand;strength:win.lightStrength*(agentTile.selected?.7:agentTile.hovered?.3:0) }
                    }
                    contentItem:Item {
                        BrandLogo { agent:modelData;anchors.horizontalCenter:parent.horizontalCenter;y:9;width:29;height:29;scale:agentTile.down?0.92:1
                            Behavior on scale { NumberAnimation { duration:win.s.reduceMotion?0:140;easing.type:Easing.OutCubic } }
                        }
                        Rectangle { x:parent.width-13;y:9;width:6;height:6;radius:3;color:win.statusColor(modelData) }
                        RowLayout { anchors.left:parent.left;anchors.right:parent.right;anchors.bottom:parent.bottom;anchors.margins:10;spacing:6
                            Rectangle { Layout.fillWidth:true;height:4;radius:2;color:win.line
                                Rectangle { width:parent.width*Math.max(0,agentTile.remaining)/100;height:4;radius:2;color:win.quotaColor(agentTile.remaining)
                                    Behavior on width { NumberAnimation { duration:win.s.reduceMotion?0:240;easing.type:Easing.OutCubic } }
                                    Behavior on color { ColorAnimation { duration:win.s.reduceMotion?0:200 } }
                                }
                            }
                            Text { text:modelData.kind==="setup"?"+":win.quotaText(modelData);color:win.quotaColor(agentTile.remaining);font.pixelSize:11;font.weight:Font.DemiBold;Layout.minimumWidth:26;horizontalAlignment:Text.AlignRight }
                        }
                    }
                    onClicked:{win.focusedAgentId=modelData.id;win.act(modelData.kind==="launcher"?"launch_agent":"select_agent",{id:modelData.id})}
                    CompactTip { visible:agentTile.hovered;text:root.quotaHint(modelData) }
                }
            }
        }
        Text { visible:!root.adding;text:win.t("Таңдалған агент чат, дауыс және оқу бөлімдеріне қолданылады. Сыртқы қолданбалар бөлек ашылады.","Выбранный агент работает в чате, голосе и учёбе. Внешние приложения открываются отдельно.","Selection applies to chat, voice and study. External apps open separately.");color:win.muted;font.pixelSize:11;wrapMode:Text.Wrap;Layout.fillWidth:true }
        Text { text:win.s.agentStatus;color:win.muted;font.pixelSize:12;wrapMode:Text.Wrap;Layout.fillWidth:true;visible:text.length>0 }
        RowLayout { visible:root.adding;Layout.fillWidth:true
            Text { text:win.tr("add_agent");color:win.ink;font.pixelSize:14;font.weight:Font.DemiBold;Layout.fillWidth:true }
            Button { id:grokPreset;implicitWidth:35;implicitHeight:30;hoverEnabled:true;Accessible.name:"Grok API"
                background:Rectangle { radius:12;color:grokPreset.hovered?win.hoverFill:win.raised;border.color:win.line }
                contentItem:Item { BrandLogo { agent:({id:"grok_web"});anchors.centerIn:parent;width:19;height:19 } }
                onClicked:root.loadSetup({id:"grok_api",name:"Grok API",brand:"grok",endpoint:"https://api.x.ai/v1"})
                CompactTip { visible:grokPreset.hovered;text:"Grok API" }
            }
        }
        RoundedField { visible:root.adding;id:name;placeholderText:win.tr("name");Layout.fillWidth:true }
        Text { visible:root.adding&&endpoint.text.indexOf("api.x.ai")>=0;text:win.tr("grok_api_hint");color:win.muted;font.pixelSize:12;wrapMode:Text.Wrap;Layout.fillWidth:true }
        RoundedCombo { visible:root.adding;id:kind;textRole:"label";valueRole:"value";model:[{label:win.tr("agent_api"),value:"compatible"},{label:win.tr("agent_app"),value:"launcher"}];Layout.fillWidth:true }
        RoundedField { id:endpoint;visible:root.adding&&kind.currentValue==="compatible";placeholderText:"https://…/v1";Layout.fillWidth:true }
        RoundedCombo { id:protocol;visible:root.adding&&kind.currentValue==="compatible";Layout.fillWidth:true;model:["Chat Completions API","OpenAI Responses API"] }
        RowLayout { visible:root.adding&&kind.currentValue==="compatible";Layout.fillWidth:true
            RoundedCombo { id:modelName;objectName:"agentModelField";editable:true;Layout.fillWidth:true;model:root.modelItems;displayText:editText||win.tr("model")
                contentItem:TextInput { text:modelName.editText;color:win.ink;font.pixelSize:12;selectByMouse:true;verticalAlignment:TextInput.AlignVCenter;clip:true;onTextEdited:modelName.editText=text
                    Text { anchors.fill:parent;visible:!parent.text;text:win.tr("model");color:win.muted;font.pixelSize:12;verticalAlignment:Text.AlignVCenter }
                }
                onActivated:editText=textAt(currentIndex)
            }
            ActionButton { symbol:"refresh";text:win.t("Модельдер","Модели","Models");enabled:!win.s.agentChecking&&endpoint.text.length>0;onClicked:win.act("agent_models",{id:root.editingId,endpoint:endpoint.text,key:key.text}) }
        }
        RoundedField { id:key;visible:root.adding&&kind.currentValue==="compatible";placeholderText:win.tr("api_key");echoMode:TextInput.Password;Layout.fillWidth:true }
        RoundedField { id:executable;visible:root.adding&&kind.currentValue==="launcher";placeholderText:win.tr("agent_executable");Layout.fillWidth:true }
        ActionButton { visible:root.adding;symbol:"check";iconOnly:false;text:win.tr("save");primary:true;enabled:name.text.trim().length>0&&(kind.currentValue!=="compatible"||modelName.editText.trim().length>0);onClicked:{win.act("add_agent",{id:root.editingId,brand:root.editingBrand,protocol:protocol.currentIndex===1?"responses":"compatible",name:name.text,kind:kind.currentValue,endpoint:endpoint.text,model:modelName.editText,key:key.text,executable:executable.text});key.text=""} }
    }
}
