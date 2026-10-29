import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
ColumnLayout {
    spacing:6
    Text { text:win.s.media.title||"Spotify";color:win.ink;font.pixelSize:14;elide:Text.ElideRight;Layout.fillWidth:true }
    Text { text:win.s.media.artist||"";visible:text.length>0;color:win.ink;font.pixelSize:11;elide:Text.ElideRight;Layout.fillWidth:true }
    ProgressBar { visible:win.s.media.available;from:0;to:Math.max(1,win.s.media.duration);value:win.s.media.position;Layout.fillWidth:true }
    Row { spacing:6;Layout.alignment:Qt.AlignHCenter
        ActionButton { iconOnly:false;symbol:"music";text:"Spotify";onClicked:win.act("spotify") }
        Repeater { model:["previous","toggle","next"]
            ActionButton { required property string modelData;symbol:modelData==="toggle"?(win.s.media.playing?"pause":"play"):modelData;text:win.tr(symbol);enabled:win.s.musicEnabled&&win.s.media.available;onClicked:win.act("media",{action:modelData}) }
        }
    }
    Item { Layout.fillHeight:true }
}
