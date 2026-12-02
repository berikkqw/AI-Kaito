import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
ColumnLayout {
    id:root;objectName:"actionHistoryPage";spacing:7
    function t(kk,ru,en){return win.s.language==="kk"?kk:win.s.language==="ru"?ru:en}
    readonly property var rows:win.s.actionHistory||[]
    RowLayout { Layout.fillWidth:true
        Text { text:root.t("Әрекеттер тарихы","История действий","Action history");color:win.ink;font.pixelSize:14;font.weight:Font.DemiBold;Layout.fillWidth:true }
        ActionButton { symbol:"refresh";text:root.t("Жаңарту","Обновить","Refresh");onClicked:win.act("history_action",{action:"refresh"}) }
    }
    Text { visible:root.rows.length===0;text:root.t("Орындалған әрекеттер осында көрінеді.","Здесь появятся выполненные действия.","Completed actions will appear here.");color:win.muted;font.pixelSize:12;wrapMode:Text.Wrap;Layout.fillWidth:true }
    ListView { id:list;Layout.fillWidth:true;Layout.fillHeight:true;Layout.minimumHeight:0;clip:true;spacing:6;model:root.rows
        delegate:Rectangle { required property var modelData;width:list.width-5;height:content.implicitHeight+16;radius:16;color:win.raised;border.color:win.line
            ColumnLayout { id:content;x:10;y:8;width:parent.width-20;spacing:4
                RowLayout { Layout.fillWidth:true
                    Text { text:modelData.title;textFormat:Text.PlainText;color:win.ink;font.pixelSize:12;font.weight:Font.DemiBold;elide:Text.ElideRight;Layout.fillWidth:true }
                    Text { text:modelData.time;color:win.muted;font.pixelSize:10 }
                    ActionButton { objectName:"undoAction_"+modelData.id;symbol:modelData.status==="undone"?"check":"back";text:root.t("Кері қайтар","Отменить","Undo");enabled:modelData.undoable&&!win.s.busy;visible:modelData.undoable||modelData.status==="undone";onClicked:win.act("history_action",{action:"undo",id:modelData.id}) }
                }
                Text { visible:modelData.detail.length>0;text:modelData.detail;textFormat:Text.PlainText;color:win.muted;font.pixelSize:11;wrapMode:Text.WrapAnywhere;maximumLineCount:3;elide:Text.ElideRight;Layout.fillWidth:true }
                Text { text:modelData.status==="undone"?root.t("Қайтарылды","Отменено","Undone"):modelData.status==="undoing"?root.t("Қайтарылуда…","Отмена…","Undoing…"):modelData.reason;visible:text.length>0;textFormat:Text.PlainText;color:win.muted;font.pixelSize:10;wrapMode:Text.Wrap;Layout.fillWidth:true }
            }
        }
        ScrollBar.vertical:SlimScrollBar {}
    }
    Text { visible:(win.s.historyStatus||"").length>0;text:win.s.historyStatus||"";color:win.ink;font.pixelSize:11;wrapMode:Text.Wrap;Layout.fillWidth:true }
}
