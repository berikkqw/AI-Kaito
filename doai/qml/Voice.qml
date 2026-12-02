import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
ColumnLayout {
    spacing:6
    Mascot { Layout.alignment:Qt.AlignHCenter;width:44;height:44;skin:win.s.skin;mood:win.s.recording?"listening":"thinking";animate:!win.s.reduceMotion }
    Text { text:win.s.page==="voice_download"?win.tr("model_download"):win.s.recording?win.tr("recording"):win.tr("wake_ack");color:win.ink;font.pixelSize:12;wrapMode:Text.Wrap;Layout.fillWidth:true;horizontalAlignment:Text.AlignHCenter }
    ProgressBar { id:progress;visible:win.s.page==="voice_download";Layout.fillWidth:true;from:0;to:100;value:win.s.downloadPercent
        background:Rectangle { implicitWidth:200;implicitHeight:5;radius:2.5;color:win.line }
        contentItem:Item { implicitWidth:200;implicitHeight:5
            Rectangle { width:progress.visualPosition*parent.width;height:parent.height;radius:2.5;color:win.ink;antialiasing:true
                Behavior on width { NumberAnimation { duration:win.s.reduceMotion?0:180;easing.type:Easing.OutCubic } }
            }
        }
    }
    Row { Layout.alignment:Qt.AlignHCenter;spacing:8
        ActionButton { symbol:win.s.page==="voice_download"?"down":"stop";text:win.tr(win.s.page==="voice_download"?"model_download":"stop_recording");primary:true;onClicked:win.act(win.s.page==="voice_download"?"download_voice":win.s.recording?"voice_stop":"collapse") }
        ActionButton { symbol:"close";text:win.tr("cancel");onClicked:win.act("collapse") }
    }
    Item { Layout.fillHeight:true }
}
