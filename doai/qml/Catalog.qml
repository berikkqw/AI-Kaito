import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
ScrollView {
    id:root;clip:true
    ColumnLayout { width:root.availableWidth;spacing:8
        RowLayout { Layout.fillWidth:true
            Text { text:win.tr("agent_catalog");color:win.ink;font.pixelSize:14;font.weight:Font.DemiBold;Layout.fillWidth:true }
            ActionButton { iconOnly:false;symbol:"plus";text:win.tr("custom_agent");onClicked:win.act("agents") }
            ActionButton { symbol:"refresh";text:win.tr("refresh");enabled:!win.s.catalogLoading;onClicked:win.act("catalog") }
        }
        Text { text:win.tr("catalog_hint");color:win.muted;font.pixelSize:12;wrapMode:Text.Wrap;Layout.fillWidth:true }
        Repeater { model:win.s.catalog
            Rectangle { required property var modelData;Layout.fillWidth:true;implicitHeight:54;radius:16;color:win.raised;border.color:win.line
                RowLayout { anchors.fill:parent;anchors.margins:10;spacing:10
                    Icon { name:modelData.id==="codex"?"hexagon":modelData.id==="gemini"?"spark":"agents";color:win.ink;Layout.preferredWidth:22;Layout.preferredHeight:22 }
                    ColumnLayout { Layout.fillWidth:true;spacing:3
                        Text { text:modelData.name;color:win.ink;font.pixelSize:12 }
                        Text { text:win.tr(modelData.installed?"agent_installed":"agent_missing");color:win.muted;font.pixelSize:12 }
                    }
                    ActionButton { symbol:"play";text:win.tr("open");enabled:modelData.installed;onClicked:win.act("launch_agent",{id:"catalog_"+modelData.id}) }
                    ActionButton { iconOnly:false;symbol:win.s.catalogEnabled.indexOf(modelData.id)>=0?"check":"plus";text:win.tr(win.s.catalogEnabled.indexOf(modelData.id)>=0?"added_short":"add_short");primary:win.s.catalogEnabled.indexOf(modelData.id)>=0;onClicked:win.act("catalog_toggle",{id:modelData.id}) }
                }
            }
        }
    }
}
