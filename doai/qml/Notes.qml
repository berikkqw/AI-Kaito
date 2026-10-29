import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
ColumnLayout {
    RoundedField { id:search; placeholderText:win.tr("search"); Layout.fillWidth:true }
    RowLayout {
        RoundedField { id:title; placeholderText:win.tr("title"); Layout.fillWidth:true }
        ActionButton { text:win.tr("save"); primary:true; onClicked: { win.act("save_note",{title:title.text,text:note.text});title.text="";note.text="" } }
    }
    TextArea { id:note;color:win.ink;background:Rectangle { radius:18;color:win.surface;border.color:win.ink;border.width:0.5 } placeholderText:win.tr("new_note"); wrapMode:TextEdit.Wrap; Layout.fillWidth:true; Layout.preferredHeight:65 }
    ListView { id:list; Layout.fillWidth:true; Layout.fillHeight:true; clip:true; spacing:8; model:win.s.notes
        delegate:Rectangle { required property var modelData; width:list.width-6; visible:search.text.length===0||(modelData.title+modelData.text).toLowerCase().indexOf(search.text.toLowerCase())>=0; height:visible?content.implicitHeight+24:0; color:win.raised; radius:15
            ColumnLayout { id:content; x:12;y:12;width:parent.width-24; spacing:6
                Text { text:modelData.title; font.bold:true;color:win.ink;wrapMode:Text.Wrap;Layout.fillWidth:true }
                Text { text:modelData.text;textFormat:Text.MarkdownText;color:win.ink;wrapMode:Text.Wrap;Layout.fillWidth:true;maximumLineCount:8;elide:Text.ElideRight }
                RowLayout { ActionButton { text:win.tr("summarize"); onClicked:win.act("send",{text:win.tr("summarize")+":\n"+modelData.text}) } ActionButton { text:win.tr("delete"); onClicked:win.act("delete_note",{id:modelData.id,title:modelData.title}) } }
            }
        }
        ScrollBar.vertical:ScrollBar {}
    }
}
