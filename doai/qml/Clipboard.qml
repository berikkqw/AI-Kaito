import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
ColumnLayout {
    Text { text:win.tr("clipboard_hint");color:win.muted;wrapMode:Text.Wrap;Layout.fillWidth:true }
    RowLayout {
        RoundedField { id:query;placeholderText:win.tr("search");Layout.fillWidth:true }
        ActionButton { text:win.tr("clear_all");onClicked:win.act("clear_clipboard") }
        ActionButton { text:win.tr("settings");onClicked:win.act("settings") }
    }
    ListView { id:list;Layout.fillWidth:true;Layout.fillHeight:true;clip:true;spacing:8;model:win.s.clipboard
        delegate:Rectangle { id:entry;required property var modelData;width:list.width-6;visible:!query.text||(modelData.text||"").toLowerCase().indexOf(query.text.toLowerCase())>=0;height:visible?content.implicitHeight+20:0;radius:14;color:win.raised
            ColumnLayout { id:content;x:10;y:10;width:parent.width-20
                Text { text:entry.modelData.text||"";color:win.ink;wrapMode:Text.Wrap;maximumLineCount:3;elide:Text.ElideRight;Layout.fillWidth:true }
                Image { source:entry.modelData.url||"";visible:entry.modelData.type==="image";Layout.preferredHeight:100;Layout.fillWidth:true;fillMode:Image.PreserveAspectFit }
                RowLayout {
                    ActionButton { text:win.tr("copy");onClicked:win.act("clipboard_copy",{id:entry.modelData.id}) }
                    ActionButton { text:win.tr("pin");primary:!!entry.modelData.pinned;onClicked:win.act("clipboard_pin",{id:entry.modelData.id}) }
                    Repeater { model:["summarize","translate","fix_text"]
                        ActionButton { required property string modelData;text:win.tr(modelData);onClicked:win.act("clipboard_ai",{id:entry.modelData.id,operation:modelData}) }
                    }
                }
            }
        }
        ScrollBar.vertical:ScrollBar {}
    }
}
