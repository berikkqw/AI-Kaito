import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
ColumnLayout {
    readonly property var session:win.s.selectedSession
    ListView { Layout.fillWidth:true;Layout.preferredHeight:38;orientation:ListView.Horizontal;spacing:6;clip:true;model:win.s.sessions
        delegate:ActionButton { required property var modelData;text:modelData.project;primary:modelData.id===win.s.selectedSession.id;onClicked:win.act("session",{id:modelData.id}) }
    }
    Text { text:session.id?session.project:win.tr("no_sessions"); color:win.muted; wrapMode:Text.Wrap; Layout.fillWidth:true }
    RowLayout { Layout.fillWidth:true
        RollingTime { value:win.s.elapsed }
        Text { text:session.status==="done"?win.tr("done_step"):session.action||""; color:win.muted; wrapMode:Text.Wrap; Layout.fillWidth:true }
    }
    RowLayout { Layout.fillWidth:true; spacing:6
        Repeater { model:["read_step","edit_step","test_step","done_step"]
            ColumnLayout { required property string modelData; required property int index; Layout.fillWidth:true
                Rectangle { Layout.fillWidth:true; height:4; radius:2; color:win.raised
                    Rectangle { width:parent.width*((session.step>=index)?1:0); height:4; radius:2; color:win.accent; Behavior on width { NumberAnimation { duration:win.s.reduceMotion?0:240; easing.type:Easing.OutCubic } } }
                    clip:true
                    Rectangle { width:32;height:4;color:"#60FFFFFF";visible:!!session.active&&session.step===index
                        NumberAnimation on x { from:-32;to:180;duration:1200;loops:Animation.Infinite;running:!!session.active&&session.step===index&&!win.s.reduceMotion&&win.s.level===3 }
                    }
                }
                Text { text:win.tr(modelData);color:win.muted;font.pixelSize:10 }
            }
        }
    }
    Text { text:session.file||""; color:win.accent; font.pixelSize:11; elide:Text.ElideMiddle; Layout.fillWidth:true }
    Text { text:session.message||"";visible:!!session.diff&&text.length>0;color:win.ink;wrapMode:Text.Wrap;maximumLineCount:2;elide:Text.ElideRight;Layout.fillWidth:true }
    Text { text:"+"+(session.added||0)+"  −"+(session.removed||0);color:win.muted;font.pixelSize:11;visible:!!session.file }
    DiffView { Layout.fillWidth:true;Layout.fillHeight:true;text:session.diff||session.message||win.tr("no_history") }
    Text { text:Object.values(session.subagents||{}).map(a=>(a.active?"● ":"○ ")+(a.type||"agent")).join("   ");visible:text.length>0;color:win.muted;font.pixelSize:11;Layout.fillWidth:true;elide:Text.ElideRight }
    RowLayout { ActionButton { text:win.tr("open_folder");enabled:!!session.cwd;onClicked:win.act("open_project") } ActionButton { text:win.tr("jump_terminal");enabled:!!session.terminal&&!!session.terminal.window_id;onClicked:win.act("jump_terminal") } }
}
