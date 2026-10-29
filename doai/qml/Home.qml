import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
ColumnLayout {
    id:root;spacing:6
    readonly property var selected:win.agentItems.find(function(a){return a.id===win.s.activeAgent})||win.agentItems[0]||({})
    RowLayout {
        Layout.fillWidth:true;Layout.fillHeight:true;spacing:9
        Rectangle {
            Layout.fillWidth:true;Layout.preferredWidth:210;Layout.fillHeight:true;radius:20;color:win.raised;border.color:win.line
            Mascot { x:10;anchors.verticalCenter:parent.verticalCenter;width:45;height:45;skin:win.s.skin;mood:win.s.mood;animate:!win.s.reduceMotion }
            ColumnLayout {
                x:64;y:12;width:parent.width-76;spacing:7
                Text { text:root.selected.name||"Do AI";textFormat:Text.PlainText;color:win.ink;font.pixelSize:12;font.weight:Font.DemiBold;Layout.fillWidth:true;elide:Text.ElideRight }
                Text { text:win.tr(root.selected.id==="ollama"?"local_short":"usage_title")+" · "+win.tr("remaining");color:win.muted;font.pixelSize:9;Layout.fillWidth:true;elide:Text.ElideRight }
                Repeater {
                    model:[{label:win.tr("quota_five"),used:root.selected.usage},{label:win.tr("quota_week"),used:root.selected.weekly}]
                    RowLayout {
                        required property var modelData;Layout.fillWidth:true;spacing:5
                        Text { text:modelData.label;color:win.muted;font.pixelSize:10;Layout.preferredWidth:40 }
                        Rectangle { Layout.fillWidth:true;height:4;radius:2;color:win.line
                            Rectangle { width:parent.width*(modelData.used>=0?Math.max(0,100-modelData.used)/100:0);height:4;radius:2;color:win.ink }
                        }
                        Text { text:modelData.used>=0?Math.round(100-modelData.used)+"%":"—";color:win.ink;font.pixelSize:10;Layout.preferredWidth:29;horizontalAlignment:Text.AlignRight }
                    }
                }
                Text { visible:root.selected.usage<0;text:win.tr(root.selected.id==="ollama"?"local_short":"quota_unreported");color:win.muted;font.pixelSize:9;Layout.fillWidth:true;elide:Text.ElideRight }
            }
        }
        Rectangle {
            Layout.fillWidth:true;Layout.preferredWidth:213;Layout.fillHeight:true;radius:20;color:win.raised;border.color:win.line
            ColumnLayout {
                anchors.fill:parent;anchors.margins:10;spacing:7
                RowLayout { Layout.fillWidth:true
                    Text { text:win.tr("choose_agent");color:win.muted;font.pixelSize:10;Layout.fillWidth:true;elide:Text.ElideRight }
                    ActionButton { width:20;height:20;symbol:"agents";text:win.tr("tab_agents");onClicked:win.act("agents") }
                }
                GridLayout {
                    columns:2;columnSpacing:5;rowSpacing:5;Layout.fillWidth:true
                    Repeater {
                        model:win.agentItems.slice(0,4)
                        Button {
                            id:agentButton;required property var modelData
                            Layout.fillWidth:true;Layout.preferredWidth:90;implicitHeight:29
                            Accessible.name:modelData.name
                            background:Rectangle { radius:14;color:agentButton.hovered?win.hoverFill:win.surface;border.color:win.s.activeAgent===modelData.id?win.muted:win.line }
                            contentItem:RowLayout { spacing:4
                                Icon { name:modelData.id==="ollama"?"home":modelData.id==="claude_cli"?"claude":"agents";width:14;height:14;Layout.preferredWidth:14;Layout.preferredHeight:14;color:win.ink }
                                Text { text:modelData.name.replace("Local · ","");textFormat:Text.PlainText;color:win.ink;font.pixelSize:10;elide:Text.ElideRight;Layout.fillWidth:true;Layout.minimumWidth:0 }
                            }
                            onClicked:win.act(modelData.kind==="launcher"?"launch_agent":"select_agent",{id:modelData.id})
                            CompactTip { visible:agentButton.hovered;text:modelData.name+" · "+win.tr(modelData.kind==="launcher"?"open":"activate") }
                        }
                    }
                    ActionButton { visible:win.agentItems.length<4;Layout.fillWidth:true;Layout.preferredWidth:90;iconOnly:false;symbol:"plus";text:win.tr("add_short");onClicked:win.act("agents") }
                }
                Item { Layout.fillHeight:true }
            }
        }
    }
}
