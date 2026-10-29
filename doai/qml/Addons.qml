import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
ScrollView {
    id:root;clip:true
    ColumnLayout { width:root.availableWidth;spacing:8
        Flow { Layout.fillWidth:true;spacing:5
            Repeater { model:["chat","agents","music","timer","mail","home","notes","clipboard","inbox","claude"]
                ActionButton { required property string modelData;iconOnly:false;symbol:modelData;text:win.tr("tab_"+modelData);primary:win.s.dockTabs.indexOf(modelData)>=0;onClicked:win.act("dock_toggle",{tab:modelData}) }
            }
        }
        Row { spacing:8
            Repeater { model:["orbit","seed","ribbon"]
                ActionButton { required property string modelData;width:78;height:54;text:modelData;symbol:"";primary:false
                    background:Rectangle { radius:18;color:win.surface;border.color:win.ink;border.width:win.s.skin===modelData?1.7:0.5 }
                    contentItem:Item { Mascot { anchors.centerIn:parent;width:38;height:38;skin:modelData;mood:"thinking";animate:!win.s.reduceMotion } }
                    onClicked:win.act("skin",{skin:modelData})
                }
            }
        }
    }
}
