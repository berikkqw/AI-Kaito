import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
ColumnLayout {
    id:root;readonly property var session:win.s.selectedSession;spacing:4
    RowLayout { Layout.fillWidth:true
        ListView { Layout.fillWidth:true;Layout.minimumWidth:0;Layout.preferredHeight:28;orientation:ListView.Horizontal;spacing:5;clip:true;model:win.s.sessions
            delegate:ActionButton { required property var modelData;iconOnly:false;height:28;symbol:"claude";text:modelData.project;primary:modelData.id===win.s.selectedSession.id;onClicked:win.act("session",{id:modelData.id}) }
        }
        Text { text:win.s.elapsed;color:win.ink;font.pixelSize:12 }
        ActionButton { symbol:"notes";text:win.tr("open_folder");enabled:!!session.cwd;onClicked:win.act("open_project") }
        ActionButton { symbol:"claude";text:win.tr("jump_terminal");enabled:!!session.terminal&&!!session.terminal.window_id;onClicked:win.act("jump_terminal") }
    }
    Row { spacing:5
        Repeater { model:["read_step","edit_step","test_step","done_step"]
            ActionButton { required property string modelData;required property int index;iconOnly:false;height:24;symbol:["notes","pen","check","check"][index];text:win.tr(modelData);primary:session.step>=index;onClicked:{} }
        }
    }
    DiffView { Layout.fillWidth:true;Layout.fillHeight:true;Layout.minimumHeight:0;text:session.diff||session.message||"" }
}
