import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import QtMultimedia
Rectangle {
    id:root;radius:20;color:win.raised;border.color:win.line
    readonly property var camera:B.camera.state
    readonly property var call:B.conversation.state
    readonly property bool running:call.active||call.pending||call.phase==="call_speaking"
    ColumnLayout { anchors.fill:parent;anchors.margins:10;spacing:6
        RowLayout { Layout.fillWidth:true
            Text { text:win.tr("camera_local");color:win.ink;font.pixelSize:12;Layout.fillWidth:true;elide:Text.ElideRight }
            RoundedCombo { id:devices;model:root.camera.devices;textRole:"name";valueRole:"id";enabled:!root.camera.starting&&!root.call.active;Layout.preferredWidth:180;implicitHeight:28;font.pixelSize:12;visible:count>1 }
            ActionButton { symbol:root.camera.starting?"stop":"camera";text:win.tr(root.camera.starting?"camera_off":"camera_on");primary:root.camera.starting;enabled:!root.call.pending||root.camera.starting;onClicked:root.camera.starting?B.camera.stop():B.camera.start(devices.currentValue||"") }
        }
        Rectangle { Layout.fillWidth:true;Layout.fillHeight:true;Layout.minimumHeight:60;color:win.surface;radius:14
            VideoOutput { id:preview;anchors.fill:parent;anchors.margins:4;fillMode:VideoOutput.PreserveAspectFit;mirrored:true;endOfStreamPolicy:VideoOutput.ClearOutput
                Component.onCompleted:B.camera.attachPreview(videoSink)
                Component.onDestruction:B.camera.attachPreview(null)
            }
            Column { anchors.centerIn:parent;spacing:6;visible:!root.camera.active
                Icon { anchors.horizontalCenter:parent.horizontalCenter;name:"camera";width:26;height:26;color:win.muted }
                Text { text:win.tr(root.camera.error||"camera_hint");color:win.muted;font.pixelSize:12 }
            }
            Rectangle { visible:root.camera.active;anchors.left:parent.left;anchors.top:parent.top;anchors.margins:8;width:liveLabel.implicitWidth+14;height:22;radius:11;color:win.surface
                Text { id:liveLabel;anchors.centerIn:parent;text:win.tr("camera_live");font.pixelSize:12;color:win.ink }
            }
        }
        ScrollView { Layout.fillWidth:true;Layout.preferredHeight:root.call.answer.length?54:0;visible:root.call.answer.length>0;clip:true
            TextArea { text:root.call.answer;readOnly:true;selectByMouse:true;wrapMode:TextEdit.Wrap;textFormat:TextEdit.PlainText;color:win.ink;font.pixelSize:13;background:null }
        }
        Text { Layout.fillWidth:true;visible:root.call.error.length>0||root.call.active;text:win.tr(root.call.error||root.call.phase);font.pixelSize:12;color:win.ink;wrapMode:Text.Wrap }
        RowLayout { Layout.fillWidth:true;spacing:5
            TextField { id:question;Layout.fillWidth:true;Layout.minimumWidth:0;implicitHeight:32;font.pixelSize:13;leftPadding:12;color:win.ink;placeholderTextColor:win.muted;placeholderText:win.tr("camera_question");enabled:!root.call.active&&!root.call.pending;onAccepted:if(root.camera.active)B.conversation.askFrame(text)
                background:Rectangle { radius:16;color:win.hoverFill;border.width:question.activeFocus?1:0;border.color:win.muted }
            }
            ActionButton { symbol:"send";text:win.tr("send");enabled:root.camera.active&&!root.call.active&&!win.s.busy;onClicked:B.conversation.askFrame(question.text) }
            ActionButton { symbol:root.running?"stop":"call";text:win.tr(root.running?"call_end":"call_start");primary:true;enabled:root.running||!win.s.busy;onClicked:root.running?B.conversation.stop():B.conversation.start() }
            ActionButton { visible:root.call.active&&root.call.phase==="call_listening";symbol:"check";text:win.tr("send");onClicked:B.conversation.finish() }
        }
    }
}
