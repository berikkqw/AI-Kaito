import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
ColumnLayout {
    Text { text:win.s.page==="voice_review"?win.s.voiceTarget:win.tr("recording_notice");color:win.muted;wrapMode:Text.Wrap;Layout.fillWidth:true }
    ScrollView { Layout.fillWidth:true;Layout.fillHeight:true;clip:true
        TextArea { id:transcript;Component.onCompleted:text=win.s.voiceText;wrapMode:TextEdit.Wrap;selectByMouse:true;color:win.ink;padding:12;font.pixelSize:12;placeholderTextColor:win.muted;background:Rectangle { color:win.raised;radius:16;border.color:transcript.activeFocus?win.muted:win.line;antialiasing:true } }
    }
    RowLayout {
        ActionButton { visible:win.s.page!=="voice_review";iconOnly:false;text:win.tr("record");onClicked:win.act("record_meeting",{system:false}) }
        ActionButton { visible:win.s.page!=="voice_review";text:win.tr("record_system");onClicked:win.act("record_meeting",{system:true}) }
        ActionButton { text:win.tr(win.s.page==="voice_review"?"review_insert":"summary_save");primary:true;enabled:transcript.text.length>0;onClicked:win.act(win.s.page==="voice_review"?"insert_dictation":"summarize_meeting",{text:transcript.text}) }
    }
}
