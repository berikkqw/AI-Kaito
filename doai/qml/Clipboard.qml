import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
ColumnLayout {
    spacing:7
    Text { text:win.tr("clipboard_hint");color:win.muted;font.pixelSize:11;wrapMode:Text.Wrap;Layout.fillWidth:true }
    RowLayout { Layout.fillWidth:true;spacing:5
        RoundedField { id:query;placeholderText:win.tr("search");Layout.fillWidth:true }
        ActionButton { text:win.tr("clear_all");onClicked:win.act("clear_clipboard") }
        ActionButton { text:win.tr("settings");onClicked:win.act("settings") }
    }
    ListView { id:list;Layout.fillWidth:true;Layout.fillHeight:true;Layout.minimumHeight:0;clip:true;spacing:6;model:win.s.clipboard
        delegate:Rectangle { id:entry;required property var modelData;width:list.width-6;visible:!query.text||(modelData.text||"").toLowerCase().indexOf(query.text.toLowerCase())>=0;height:visible?content.implicitHeight+20:0;radius:16;color:entryHover.hovered?win.hoverFill:win.raised;border.color:entry.modelData.pinned?win.muted:win.line
            HoverHandler { id:entryHover }
            Behavior on color { ColorAnimation { duration:win.s.reduceMotion?0:120 } }
            ColumnLayout { id:content;x:10;y:10;width:parent.width-20
                Text { text:entry.modelData.text||"";textFormat:Text.PlainText;color:win.ink;font.pixelSize:12;wrapMode:Text.Wrap;maximumLineCount:3;elide:Text.ElideRight;Layout.fillWidth:true }
                Image { source:entry.modelData.url||"";visible:entry.modelData.type==="image";Layout.preferredHeight:100;Layout.fillWidth:true;fillMode:Image.PreserveAspectFit }
                RowLayout { spacing:3
                    ActionButton { text:win.tr("copy");onClicked:win.act("clipboard_copy",{id:entry.modelData.id}) }
                    ActionButton { text:win.tr("pin");primary:!!entry.modelData.pinned;onClicked:win.act("clipboard_pin",{id:entry.modelData.id}) }
                    Repeater { model:["summarize","translate","fix_text"]
                        ActionButton { required property string modelData;text:win.tr(modelData);onClicked:win.act("clipboard_ai",{id:entry.modelData.id,operation:modelData}) }
                    }
                }
            }
        }
        ScrollBar.vertical:SlimScrollBar {}
    }
}
