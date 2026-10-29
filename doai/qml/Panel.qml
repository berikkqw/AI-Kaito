import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
Item {
    id:root
    Loader { anchors.fill:parent;asynchronous:true;visible:win.s.tab!=="home"; source:({agents:"Agents.qml",mail:"Mail.qml",chat:"Chat.qml",notes:"Notes.qml",claude:"Claude.qml",timer:"TimerTab.qml",music:"Music.qml",inbox:"Inbox.qml",clipboard:"Clipboard.qml"})[win.s.tab]||"" }
    ColumnLayout { anchors.fill:parent; visible:win.s.tab==="home"; spacing:14
        Text { text:win.s.name; color:win.ink; font.pixelSize:28; font.bold:true }
        Text { text:win.tr("home_hint"); color:win.muted; wrapMode:Text.Wrap; Layout.fillWidth:true }
        RowLayout { ActionButton { text:win.tr("tab_chat"); onClicked:win.act("tab",{tab:"chat"}) } ActionButton { text:win.tr("tab_notes"); onClicked:win.act("tab",{tab:"notes"}) } ActionButton { text:win.tr("tab_timer"); onClicked:win.act("tab",{tab:"timer"}) } }
        Text { text:win.tr("sessions")+": "+win.s.sessions.filter(x=>x.active).length+"    "+win.tr("tab_inbox")+": "+win.s.inbox.length+"    "+win.tr("tab_timer")+": "+win.s.timerText;color:win.muted;Layout.fillWidth:true }
        Rectangle { Layout.fillWidth:true;Layout.preferredHeight:96;radius:20;color:win.raised
            Column { anchors.fill:parent;anchors.margins:16;spacing:10
                Text { text:win.tr("weekly_recap");color:win.ink;font.bold:true }
                Text { text:win.tr("sessions")+": "+(win.s.recap.sessions||0)+"   "+win.tr("files")+": "+(win.s.recap.files||0)+"   "+win.tr("lines")+": "+(win.s.recap.lines||0);color:win.muted }
                Text { text:Math.round((win.s.recap.seconds||0)/60)+" "+win.tr("minutes")+" · "+(win.s.recap.topProject||"—");color:win.accent }
            }
        }
        Item { Layout.fillHeight:true }
    }
}
