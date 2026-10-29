import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
ScrollView {
    id:root;clip:true
    property bool adding:false
    ColumnLayout { width:root.availableWidth;spacing:12
        Text { text:win.tr("agents_hint");color:win.ink;wrapMode:Text.Wrap;Layout.fillWidth:true }
        ActionButton { text:win.tr(root.adding?"cancel":"add_agent");onClicked:root.adding=!root.adding }
        RoundedCheck { visible:!root.adding;id:fallback;text:win.tr("fallback_hint");checked:win.s.autoFallback;onToggled:win.act("auto_fallback",{enabled:checked});Layout.fillWidth:true
            contentItem:Text { text:fallback.text;color:win.ink;wrapMode:Text.Wrap;leftPadding:38;font.pixelSize:12;verticalAlignment:Text.AlignVCenter }
        }
        Repeater { model:win.agentItems
            Rectangle { required property var modelData;visible:!root.adding;Layout.fillWidth:true;Layout.preferredHeight:86;radius:24;color:win.surface;border.color:win.ink;border.width:win.s.activeAgent===modelData.id?1.5:0.5
                Column { x:18;y:14;width:parent.width-160;spacing:7
                    Text { width:parent.width;elide:Text.ElideRight;textFormat:Text.PlainText;text:modelData.name;color:win.ink;font.pixelSize:17;font.bold:true }
                    Text { text:modelData.limited?win.tr("quota_reached"):win.tr("remaining")+": "+(modelData.usage<0?"—":Math.round(100-modelData.usage)+"%")+" / 5h   ·   "+(modelData.weekly<0?"—":Math.round(100-modelData.weekly)+"%")+" / 7d";color:win.ink;font.pixelSize:11 }
                    Text { text:modelData.usage<0?win.tr("quota_unknown"):"";color:win.ink;opacity:0.6;font.pixelSize:10 }
                }
                Column { anchors.right:parent.right;anchors.rightMargin:14;y:12;spacing:5
                    ActionButton { text:win.tr(modelData.kind==="launcher"?"open":"activate");primary:win.s.activeAgent===modelData.id;onClicked:win.act(modelData.kind==="launcher"?"launch_agent":"select_agent",{id:modelData.id}) }
                    ActionButton { height:28;visible:modelData.id==="claude_cli";text:win.tr("agent_login");onClicked:win.act("launch_agent",{id:modelData.id}) }
                    ActionButton { height:28;visible:modelData.kind!=="chat";text:win.tr("remove");onClicked:win.act("remove_agent",{id:modelData.id}) }
                }
            }
        }
        Text { text:win.s.agentStatus;color:win.ink;wrapMode:Text.Wrap;Layout.fillWidth:true;visible:text.length>0 }
        Text { visible:root.adding;text:win.tr("add_agent");color:win.ink;font.pixelSize:20 }
        RoundedField { visible:root.adding;id:name;placeholderText:win.tr("name");Layout.fillWidth:true }
        RoundedCombo { visible:root.adding;id:kind;textRole:"label";valueRole:"value";model:[{label:win.tr("agent_api"),value:"compatible"},{label:win.tr("agent_app"),value:"launcher"}];Layout.fillWidth:true }
        RoundedField { id:endpoint;visible:root.adding&&kind.currentValue==="compatible";placeholderText:"https://…/v1";Layout.fillWidth:true }
        RoundedField { id:modelName;visible:root.adding&&kind.currentValue==="compatible";placeholderText:win.tr("model");Layout.fillWidth:true }
        RoundedField { id:key;visible:root.adding&&kind.currentValue==="compatible";placeholderText:win.tr("api_key");echoMode:TextInput.Password;Layout.fillWidth:true }
        RoundedField { id:executable;visible:root.adding&&kind.currentValue==="launcher";placeholderText:win.tr("agent_executable");Layout.fillWidth:true }
        ActionButton { visible:root.adding;text:win.tr("add_agent");onClicked:{win.act("add_agent",{name:name.text,kind:kind.currentValue,endpoint:endpoint.text,model:modelName.text,key:key.text,executable:executable.text});key.text=""} }
        ActionButton { visible:!root.adding;text:win.tr("tab_claude");onClicked:win.act("tab",{tab:"claude"}) }
    }
}
