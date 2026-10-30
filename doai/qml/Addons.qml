import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
ScrollView {
    id:root;clip:true
    ColumnLayout { width:root.availableWidth;spacing:8
        Flow { Layout.fillWidth:true;spacing:6
            Repeater { model:["dictionary","action_history","study","work","phone"]
                ActionButton { required property string modelData;iconOnly:false;symbol:modelData;text:win.tr("tab_"+modelData);onClicked:win.act(modelData) }
            }
        }
        RowLayout { Layout.fillWidth:true
            ActionButton { iconOnly:false;symbol:"personal";text:win.tr("tab_personal");onClicked:win.act("personal") }
            ActionButton { iconOnly:false;symbol:"routines";text:win.tr("tab_routines");onClicked:win.act("routines") }
            ActionButton { iconOnly:false;symbol:"screen";text:win.tr("tab_screen_help");onClicked:win.act("screen_help") }
        }
        Flow { Layout.fillWidth:true;spacing:5
            Repeater { model:["dictionary","action_history","study","work","phone","personal","routines","screen_help","whatsapp","telegram","instagram","chat","camera","agents","music","timer","mail","home","notes","clipboard","inbox","claude"]
                ActionButton { required property string modelData;iconOnly:true;width:38;height:38;symbol:modelData==="messengers"?"chat":modelData;text:win.tr("tab_"+modelData);primary:win.s.dockTabs.indexOf(modelData)>=0;onClicked:win.act("dock_toggle",{tab:modelData}) }
            }
        }
        Flow { Layout.fillWidth:true;spacing:8
            Repeater { model:["orbit","seed","ribbon","cat","ghost","moth","nova"]
                ActionButton { id:skinButton;required property string modelData;width:78;height:54;text:modelData;symbol:"";primary:false
                    background:Rectangle { radius:18;color:win.surface;border.color:win.ink;border.width:win.s.skin===modelData?1.7:0.5 }
                    contentItem:Item { Mascot { anchors.centerIn:parent;width:38;height:38;skin:modelData;mood:"thinking";animate:skinButton.hovered&&!win.s.reduceMotion } }
                    onClicked:win.act("skin",{skin:modelData})
                }
            }
        }
    }
}
