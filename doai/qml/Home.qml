import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
RowLayout {
    id:root;spacing:9
    readonly property var selected:win.agentItems.find(function(a){return a.id===(win.focusedAgentId||win.s.activeAgent)})||win.agentItems[0]||({})
    readonly property string planSource:selected.catalogId==="codex"?"codex":selected.id==="claude_cli"?"claude":""
    readonly property var plan:win.s.plans[planSource]||({buckets:[]})
    readonly property var windows:plan.buckets.length?plan.buckets[0].windows:[]
    readonly property var shortcuts:win.agentItems.filter(function(a){return a.id==="claude_cli"||a.id==="ollama"||a.id==="grok_web"||a.catalogId}).concat(win.agentItems.filter(function(a){return a.id!=="claude_cli"&&a.id!=="ollama"&&a.id!=="grok_web"&&!a.catalogId})).slice(0,4)
    Rectangle {
        Layout.fillWidth:true;Layout.preferredWidth:240;Layout.fillHeight:true;radius:22;color:win.raised;border.color:win.line
        Mascot { x:10;anchors.verticalCenter:parent.verticalCenter;width:46;height:46;skin:win.s.skin;mood:win.characterMood;animate:!win.s.reduceMotion;gazeX:win.character.gazeX;gazeY:win.character.gazeY;speechLevel:win.character.speechLevel;reactionSerial:win.character.reactionSerial
            TapHandler { onTapped:win.act("poke");onLongPressed:win.act("pet") }
        }
        ColumnLayout {
            x:66;y:12;width:parent.width-78;spacing:6
            RowLayout { Layout.fillWidth:true;spacing:4
                Text { text:root.selected.name||"Do AI";textFormat:Text.PlainText;color:win.ink;font.pixelSize:13;font.weight:Font.DemiBold;Layout.fillWidth:true;elide:Text.ElideRight }
                ActionButton { width:20;height:20;symbol:root.planSource?"info":"chat";text:win.tr(root.planSource?"usage_title":"open_chat");onClicked:root.planSource?win.act("plan",{source:root.planSource}):win.act("tab",{tab:"chat"}) }
            }
            Repeater { model:root.windows.slice(0,2)
                RowLayout { required property var modelData;Layout.fillWidth:true;spacing:6
                    readonly property bool stale:modelData.resets>0&&modelData.resets<=win.s.now
                    Text { text:win.duration(modelData.minutes);color:win.muted;font.pixelSize:12;Layout.preferredWidth:43;elide:Text.ElideRight }
                    Rectangle { Layout.fillWidth:true;height:4;radius:2;color:win.line
                        Rectangle { width:parent.width*(parent.parent.stale?0:modelData.remaining/100);height:4;radius:2;color:win.ink }
                    }
                    Text { text:parent.stale?"—":Math.round(modelData.remaining)+"%";color:win.ink;font.pixelSize:12;Layout.preferredWidth:36;horizontalAlignment:Text.AlignRight }
                }
            }
            Text { visible:!root.windows.length;text:win.tr(root.selected.id==="ollama"?"local_short":root.selected.kind==="launcher"?(root.selected.installed?"agent_installed":"agent_missing"):"quota_unreported");color:win.muted;font.pixelSize:12;Layout.fillWidth:true;elide:Text.ElideRight }
            Text { text:root.plan.updated?win.tr("updated_at")+" "+new Date(root.plan.updated*1000).toLocaleTimeString(Qt.locale(win.s.language),"HH:mm"):win.tr(root.selected.kind==="launcher"?"open_agent":root.selected.id===win.s.activeAgent?"active_short":"open_chat");color:win.muted;font.pixelSize:12;Layout.fillWidth:true;elide:Text.ElideRight }
        }
    }
    Rectangle {
        Layout.fillWidth:true;Layout.preferredWidth:242;Layout.fillHeight:true;radius:22;color:win.raised;border.color:win.line
        ColumnLayout {
            anchors.fill:parent;anchors.margins:10;spacing:7
            RowLayout { Layout.fillWidth:true
                Text { text:win.tr("choose_agent");color:win.muted;font.pixelSize:12;Layout.fillWidth:true;elide:Text.ElideRight }
                ActionButton { width:20;height:20;symbol:"plus";text:win.tr("agent_catalog");onClicked:win.act("catalog") }
                ActionButton { width:20;height:20;symbol:"agents";text:win.tr("tab_agents");onClicked:win.act("agents") }
            }
            GridLayout { columns:2;columnSpacing:5;rowSpacing:5;Layout.fillWidth:true
                Repeater { model:root.shortcuts
                    Button { id:agentButton;required property var modelData;Layout.fillWidth:true;Layout.preferredWidth:95;implicitHeight:30;leftPadding:9;rightPadding:9;Accessible.name:modelData.name
                        background:Rectangle { radius:15;color:agentButton.down||agentButton.hovered?win.hoverFill:win.surface;border.color:root.selected.id===modelData.id?win.muted:win.line
                            Behavior on color { ColorAnimation { duration:win.s.reduceMotion?0:120 } }
                        }
                        contentItem:RowLayout { spacing:5
                            BrandLogo { agent:modelData;Layout.preferredWidth:18;Layout.preferredHeight:18 }
                            Text { text:modelData.name.replace("Local · ","");textFormat:Text.PlainText;color:win.ink;font.pixelSize:12;elide:Text.ElideRight;Layout.fillWidth:true;Layout.minimumWidth:0 }
                        }
                        onClicked:{win.focusedAgentId=modelData.id;win.act(modelData.kind==="launcher"?"launch_agent":"select_agent",{id:modelData.id})}
                        CompactTip { visible:agentButton.hovered;text:modelData.name+" · "+win.tr(modelData.kind==="launcher"?"open":"activate") }
                    }
                }
            }
            Item { Layout.fillHeight:true }
        }
    }
}
