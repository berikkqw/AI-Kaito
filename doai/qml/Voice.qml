import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
ColumnLayout {
    spacing:12
    Mascot { Layout.alignment:Qt.AlignHCenter;width:70;height:70;mood:win.s.recording?"listening":"thinking";animate:!win.s.reduceMotion;accessory:win.s.accessory }
    Text { text:win.s.page==="voice_download"?win.tr("model_download"):win.s.recording?win.tr("recording"):win.tr("working");color:win.ink;font.pixelSize:18;wrapMode:Text.Wrap;Layout.fillWidth:true;horizontalAlignment:Text.AlignHCenter }
    Text { text:win.s.recording?win.tr("voice_local_hint"):win.s.downloadPercent+"%";color:win.muted;font.pixelSize:11;wrapMode:Text.Wrap;Layout.fillWidth:true }
    ActionButton { text:win.tr(win.s.page==="voice_download"?"model_download":"stop_recording");Layout.fillWidth:true;primary:true;onClicked:win.act(win.s.page==="voice_download"?"download_voice":"voice_stop") }
    ActionButton { text:win.tr("cancel");Layout.fillWidth:true;onClicked:win.act("collapse") }
}
