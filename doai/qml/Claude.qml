import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
ColumnLayout {
    readonly property var session:win.s.selectedSession
    RowLayout { Layout.fillWidth:true
        Repeater { model:win.s.sessions
            ActionButton { required property var modelData; text:modelData.project; primary:modelData.id===win.s.selectedSession.id; onClicked:win.act("session",{id:modelData.id}) }
        }
    }
    Text { text:session.id?session.project:win.tr("no_sessions"); color:win.muted; wrapMode:Text.Wrap; Layout.fillWidth:true }
    RowLayout { Layout.fillWidth:true
        Text { text:win.s.elapsed; font.family:"Segoe UI Variable"; font.pixelSize:42; color:win.ink; font.weight:Font.Light }
        Text { text:session.status==="done"?win.tr("done_step"):session.action||""; color:win.muted; wrapMode:Text.Wrap; Layout.fillWidth:true }
    }
    RowLayout { Layout.fillWidth:true; spacing:6
        Repeater { model:["read_step","edit_step","test_step","done_step"]
            ColumnLayout { required property string modelData; required property int index; Layout.fillWidth:true
                Rectangle { Layout.fillWidth:true; height:4; radius:2; color:win.raised
                    Rectangle { width:parent.width*((session.step>=index)?1:0); height:4; radius:2; color:win.accent; Behavior on width { NumberAnimation { duration:win.s.reduceMotion?0:240; easing.type:Easing.OutCubic } } }
                }
                Text { text:win.tr(modelData);color:win.muted;font.pixelSize:10 }
            }
        }
    }
    Text { text:session.file||""; color:win.accent; font.pixelSize:11; elide:Text.ElideMiddle; Layout.fillWidth:true }
    ScrollView { Layout.fillWidth:true; Layout.fillHeight:true; clip:true
        TextArea { text:session.diff||session.message||win.tr("no_history");readOnly:true;selectByMouse:true;wrapMode:TextEdit.Wrap;font.family:session.diff?"Consolas":"Segoe UI Variable";font.pixelSize:12;color:win.ink;background:Rectangle{color:win.raised;radius:12} }
    }
    RowLayout { ActionButton { text:win.tr("open_folder");enabled:!!session.cwd;onClicked:win.act("open_project") } ActionButton { text:win.tr("jump_terminal");enabled:!!session.terminal&&!!session.terminal.window_id;onClicked:win.act("jump_terminal") } }
}
