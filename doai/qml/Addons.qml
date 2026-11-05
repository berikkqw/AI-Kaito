import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
ScrollView {
    id:root;clip:true
    ColumnLayout { width:root.availableWidth;spacing:8
        ActionButton { Layout.fillWidth:true;iconOnly:false;symbol:"work";text:win.t("Жұмыс орталығы","Рабочий центр","Work center");onClicked:win.act("business") }
        ActionButton { Layout.fillWidth:true;implicitHeight:43;iconOnly:false;symbol:"spark";text:win.t("Кейіпкер, түс және жарық","Персонаж, цвет и свечение","Character, color & illumination");accent:win.illuminationColor;primary:true;onClicked:win.act("appearance") }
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
            Repeater { model:["github","dictionary","action_history","study","work","phone","personal","routines","screen_help","whatsapp","telegram","instagram","chat","camera","agents","music","timer","mail","home","notes","clipboard","inbox","claude"]
                ActionButton { required property string modelData;iconOnly:true;width:38;height:38;symbol:modelData==="messengers"?"chat":modelData;text:win.tr("tab_"+modelData);primary:win.s.dockTabs.indexOf(modelData)>=0;onClicked:win.act("dock_toggle",{tab:modelData}) }
            }
        }
        Text { text:win.s.language==="kk"?"Кейіпкер":win.s.language==="ru"?"Персонаж":"Companion";color:win.ink;font.pixelSize:13;font.weight:Font.DemiBold;Layout.topMargin:5 }
        Flow { Layout.fillWidth:true;spacing:6
            Repeater { model:win.s.skinOptions||[{id:"agent",label:"Agent",primary:"#B7ADFF"},{id:"orbit",label:"Orbit",primary:"#B7ADFF"},{id:"cat",label:"Cat",primary:"#FFC98C"}]
                ActionButton { id:skinButton;required property var modelData;property color tint:modelData.primary;width:58;height:54;text:modelData.label;symbol:"";primary:false
                    background:Rectangle { radius:17;color:skinButton.hovered?Qt.rgba(skinButton.tint.r,skinButton.tint.g,skinButton.tint.b,0.14):win.raised;border.color:(win.s.skinChoice||win.s.skin)===skinButton.modelData.id?skinButton.tint:win.line;border.width:(win.s.skinChoice||win.s.skin)===skinButton.modelData.id?1.6:1
                        Behavior on color { ColorAnimation { duration:win.s.reduceMotion?0:130 } }
                    }
                    contentItem:Item { Mascot { anchors.centerIn:parent;width:41;height:41;skin:skinButton.modelData.id==="agent"?win.s.skin:skinButton.modelData.id;mood:skinButton.hovered?"happy":"idle";animate:skinButton.hovered&&!win.s.reduceMotion } }
                    onClicked:win.act("skin",{skin:modelData.id})
                }
            }
        }
    }
}
