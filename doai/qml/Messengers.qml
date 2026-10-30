import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
ColumnLayout {
    id:root
    property bool showing:win.s.level===3&&win.s.tab==="messengers"&&!win.s.page&&!win.s.voiceOnly
    visible:showing
    RowLayout { Layout.fillWidth:true
        ActionButton { symbol:"back";text:win.tr("messenger_list")+" ("+win.s.messengerRows.length+")";onClicked:win.act("messenger_list") }
        Repeater { model:["whatsapp","telegram","instagram"]
            ActionButton { required property string modelData;iconOnly:false;symbol:"chat";text:({whatsapp:"WhatsApp",telegram:"Telegram",instagram:"Instagram"})[modelData];Layout.fillWidth:true;primary:win.s.messengerSelected===modelData;onClicked:win.act("messenger_open",{service:modelData}) }
        }
    }
    Item { Layout.fillWidth:true;Layout.fillHeight:true
        ColumnLayout { anchors.fill:parent;visible:!win.s.messengerSelected
            Label { visible:win.s.messengerRows.length===0;text:win.tr("messenger_empty");color:win.muted;wrapMode:Text.WordWrap;Layout.fillWidth:true }
            ListView { Layout.fillWidth:true;Layout.fillHeight:true;clip:true;spacing:5;model:win.s.messengerRows
                delegate:Rectangle { required property var modelData;width:ListView.view.width;height:65;radius:16;color:win.raised
                    Column { anchors.fill:parent;anchors.margins:10;spacing:3
                        Text { width:parent.width;text:modelData.service+" · "+modelData.title;color:win.ink;elide:Text.ElideRight;font.bold:true;textFormat:Text.PlainText }
                        Text { width:parent.width;text:modelData.body;color:win.muted;elide:Text.ElideRight;textFormat:Text.PlainText }
                    }
                    TapHandler { onTapped:win.act("messenger_reply",{id:modelData.id}) }
                }
            }
        }
        Repeater { model:["whatsapp","telegram","instagram"]
            Loader { required property string modelData;anchors.fill:parent;active:win.s.messengerEnabled.indexOf(modelData)>=0;visible:win.s.messengerSelected===modelData
                sourceComponent:Component { MessengerWeb { service:parent.modelData;displayed:root.showing&&win.s.messengerSelected===service } }
            }
        }
    }
}
