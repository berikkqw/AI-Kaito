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
            Rectangle { required property var modelData;readonly property color brand:win.brandColor(modelData);Layout.fillWidth:true;implicitHeight:52;radius:17;color:win.raised;border.color:win.s.catalogEnabled.indexOf(modelData.id)>=0?win.tint(brand,0.35):win.line
                RowLayout { anchors.fill:parent;anchors.margins:10;spacing:10
                    Rectangle { Layout.preferredWidth:32;Layout.preferredHeight:32;radius:10;color:win.tint(brand,0.1)
                        BrandLogo { agent:modelData;anchors.centerIn:parent;width:23;height:23 }
                    }
                    Text { Layout.fillWidth:true;text:modelData.name;color:win.ink;font.pixelSize:12;font.weight:Font.DemiBold;elide:Text.ElideRight }
                    Rectangle { width:6;height:6;radius:3;color:modelData.installed?win.positive:win.negative
                        HoverHandler { id:statusHover }
                        CompactTip { visible:statusHover.hovered;text:win.tr(modelData.installed?"agent_installed":"agent_missing") }
                    }
                    ActionButton { symbol:"play";text:win.tr("open");enabled:modelData.installed;onClicked:win.act("launch_agent",{id:"catalog_"+modelData.id}) }
                    ActionButton { iconOnly:false;symbol:win.s.catalogEnabled.indexOf(modelData.id)>=0?"check":"plus";text:win.tr(win.s.catalogEnabled.indexOf(modelData.id)>=0?"added_short":"add_short");accent:brand;primary:win.s.catalogEnabled.indexOf(modelData.id)>=0;onClicked:win.act("catalog_toggle",{id:modelData.id}) }
                }
            }
        }
    }
}
