import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
ColumnLayout {
    id:root;property bool editing:false;spacing:5
    RowLayout { Layout.fillWidth:true
        RoundedField { id:search;visible:!root.editing;placeholderText:win.tr("search");Layout.fillWidth:true }
        RoundedField { id:title;visible:root.editing;placeholderText:win.tr("title");Layout.fillWidth:true }
        ActionButton { iconOnly:false;symbol:root.editing?"close":"plus";text:win.tr(root.editing?"cancel":"new_note");onClicked:root.editing=!root.editing }
        ActionButton { visible:root.editing;symbol:"check";iconOnly:false;text:win.tr("save");primary:true;onClicked:{win.act("save_note",{title:title.text,text:note.text});title.text="";note.text="";root.editing=false} }
    }
    ScrollView { visible:root.editing;Layout.fillWidth:true;Layout.fillHeight:true;Layout.minimumHeight:0;clip:true
        TextArea { id:note;color:win.ink;padding:12;placeholderTextColor:win.muted;placeholderText:win.tr("new_note");wrapMode:TextEdit.Wrap;background:Rectangle { radius:16;color:win.raised;border.color:parent.activeFocus?win.muted:win.line } }
    }
    ListView { id:list;visible:!root.editing;Layout.fillWidth:true;Layout.fillHeight:true;Layout.minimumHeight:0;clip:true;spacing:5;model:win.s.notes
        delegate:Rectangle { required property var modelData;width:list.width-4;visible:search.text.length===0||(modelData.title+modelData.text).toLowerCase().indexOf(search.text.toLowerCase())>=0;height:visible?content.implicitHeight+24:0;color:win.raised;radius:16;border.color:win.line
            ColumnLayout { id:content;x:12;y:12;width:parent.width-24;spacing:6
                Text { text:modelData.title;color:win.ink;font.pixelSize:12;font.bold:true;elide:Text.ElideRight;Layout.fillWidth:true }
                Text { text:modelData.text;textFormat:Text.PlainText;color:win.ink;font.pixelSize:12;wrapMode:Text.Wrap;Layout.fillWidth:true;maximumLineCount:4;elide:Text.ElideRight }
                Row { spacing:5
                    ActionButton { symbol:"notes";iconOnly:false;text:win.tr("summarize");onClicked:win.act("send",{text:win.tr("summarize")+":\n"+modelData.text}) }
                    ActionButton { symbol:"trash";iconOnly:false;text:win.tr("delete");onClicked:win.act("delete_note",{id:modelData.id,title:modelData.title}) }
                }
            }
        }
        ScrollBar.vertical:SlimScrollBar {}
    }
}
