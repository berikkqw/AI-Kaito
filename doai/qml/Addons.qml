import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
ScrollView {
    id:root;clip:true
    ColumnLayout { width:root.availableWidth;spacing:16
        Text { text:win.tr("dock_hint");color:win.ink;wrapMode:Text.Wrap;Layout.fillWidth:true }
        Flow { Layout.fillWidth:true;spacing:8
            Repeater { model:["chat","agents","music","timer","mail","home","notes","clipboard","inbox","claude"]
                ActionButton { required property string modelData;text:win.tr("tab_"+modelData);primary:win.s.dockTabs.indexOf(modelData)>=0;onClicked:win.act("dock_toggle",{tab:modelData}) }
            }
        }
        Text { text:win.tr("skins");color:win.ink;font.pixelSize:20 }
        RowLayout { spacing:12
            Repeater { model:["orbit","seed","ribbon"]
                Rectangle { required property string modelData;width:160;height:126;radius:28;color:win.surface;border.color:win.ink;border.width:win.s.skin===modelData?2:0.5
                    Mascot { x:50;y:14;width:60;height:60;skin:modelData;mood:"thinking";animate:!win.s.reduceMotion }
                    Text { anchors.horizontalCenter:parent.horizontalCenter;y:91;text:modelData;color:win.ink;font.pixelSize:14 }
                    TapHandler { onTapped:win.act("skin",{skin:modelData}) }
                }
            }
        }
    }
}
