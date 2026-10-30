import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
ScrollView {
    id:root;clip:true;property bool adding:false
    ColumnLayout { width:root.availableWidth;spacing:8
        Row {
            spacing:6
            ActionButton { iconOnly:false;symbol:"agents";text:win.tr("agent_catalog");onClicked:win.act("catalog") }
            ActionButton { iconOnly:false;symbol:root.adding?"close":"plus";text:win.tr(root.adding?"cancel":"add_agent");onClicked:root.adding=!root.adding }
            ActionButton { iconOnly:false;symbol:"plus";text:"Grok API";onClicked:{root.adding=true;kind.currentIndex=0;name.text="Grok API";endpoint.text="https://api.x.ai/v1";modelName.text="grok-4.7"} }
            ActionButton { visible:!root.adding;symbol:"refresh";text:win.tr("fallback_hint");primary:win.s.autoFallback;onClicked:win.act("auto_fallback",{enabled:!win.s.autoFallback}) }
            ActionButton { visible:!root.adding;symbol:"claude";text:win.tr("tab_claude");onClicked:win.act("tab",{tab:"claude"}) }
        }
        Repeater { model:win.agentItems
            Rectangle { required property var modelData;visible:!root.adding;Layout.fillWidth:true;Layout.preferredHeight:48;radius:18;color:win.raised;border.color:win.s.activeAgent===modelData.id?win.muted:win.line;border.width:1
                RowLayout { anchors.fill:parent;anchors.margins:8;spacing:6
                    BrandLogo { agent:modelData;Layout.preferredWidth:18;Layout.preferredHeight:18 }
                    Mascot { Layout.preferredWidth:24;Layout.preferredHeight:24;skin:win.s.agentSkins[modelData.id]||"orbit";animate:false;mood:"idle" }
                    Text { text:modelData.name;textFormat:Text.PlainText;color:win.ink;font.pixelSize:13;font.weight:Font.Medium;elide:Text.ElideRight;Layout.fillWidth:true;Layout.minimumWidth:0 }
                    ActionButton { symbol:"settings";text:win.tr("agent_style");onClicked:{win.focusedAgentId=modelData.id;win.act("agent_style")} }
                    RoundedCombo { Layout.preferredWidth:80;model:["orbit","seed","ribbon","cat","ghost","moth","nova"];currentIndex:Math.max(0,model.indexOf(win.s.agentSkins[modelData.id]||"orbit"));onActivated:win.act("skin",{id:modelData.id,skin:currentText}) }
                    Text { text:modelData.limited?"!":modelData.usage<0?"—":Math.round(100-modelData.usage)+"%";color:win.ink;font.pixelSize:12
                        HoverHandler { id:quotaHover }
                        CompactTip { visible:quotaHover.hovered;text:modelData.limited?win.tr("quota_reached"):modelData.usage<0?win.tr("quota_unknown"):win.tr("remaining")+": "+Math.round(100-modelData.usage)+"%" }
                    }
                    ActionButton { width:32;height:32;symbol:modelData.kind==="launcher"?"play":"check";text:win.tr(modelData.kind==="launcher"?"open":"activate");primary:win.s.activeAgent===modelData.id;onClicked:win.act(modelData.kind==="launcher"?"launch_agent":"select_agent",{id:modelData.id}) }
                    ActionButton { visible:modelData.id==="claude_cli"||modelData.catalogId==="codex";symbol:"info";text:win.tr("usage_title");onClicked:win.act("plan",{source:modelData.catalogId==="codex"?"codex":"claude"}) }
                    ActionButton { visible:modelData.id==="claude_cli";symbol:"claude";text:win.tr("agent_login");onClicked:win.act("launch_agent",{id:modelData.id}) }
                    ActionButton { visible:modelData.kind!=="chat"&&!modelData.web;symbol:"trash";text:win.tr("remove");onClicked:win.act(modelData.catalogId?"catalog_toggle":"remove_agent",{id:modelData.catalogId||modelData.id}) }
                }
            }
        }
        Text { text:win.s.agentStatus;color:win.ink;font.pixelSize:12;wrapMode:Text.Wrap;Layout.fillWidth:true;visible:text.length>0 }
        RoundedField { visible:root.adding;id:name;placeholderText:win.tr("name");Layout.fillWidth:true }
        Text { visible:root.adding&&endpoint.text.indexOf("api.x.ai")>=0;text:win.tr("grok_api_hint");color:win.muted;font.pixelSize:12;wrapMode:Text.Wrap;Layout.fillWidth:true }
        RoundedCombo { visible:root.adding;id:kind;textRole:"label";valueRole:"value";model:[{label:win.tr("agent_api"),value:"compatible"},{label:win.tr("agent_app"),value:"launcher"}];Layout.fillWidth:true }
        RoundedField { id:endpoint;visible:root.adding&&kind.currentValue==="compatible";placeholderText:"https://…/v1";Layout.fillWidth:true }
        RoundedField { id:modelName;visible:root.adding&&kind.currentValue==="compatible";placeholderText:win.tr("model");Layout.fillWidth:true }
        RoundedField { id:key;visible:root.adding&&kind.currentValue==="compatible";placeholderText:win.tr("api_key");echoMode:TextInput.Password;Layout.fillWidth:true }
        RoundedField { id:executable;visible:root.adding&&kind.currentValue==="launcher";placeholderText:win.tr("agent_executable");Layout.fillWidth:true }
        ActionButton { visible:root.adding;symbol:"check";iconOnly:false;text:win.tr("save");primary:true;onClicked:{win.act("add_agent",{name:name.text,kind:kind.currentValue,endpoint:endpoint.text,model:modelName.text,key:key.text,executable:executable.text});key.text=""} }
    }
}
