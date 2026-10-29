import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
ColumnLayout {
    spacing:14
    Text { text:win.tr("spotify_hint");color:win.ink;wrapMode:Text.Wrap;Layout.fillWidth:true }
    ActionButton { text:"Spotify";primary:true;onClicked:win.act("spotify") }
    Text { text:win.s.musicEnabled?(win.s.media.available?win.s.media.title||win.tr("no_media"):win.tr("unavailable")):win.tr("enable_music");color:win.ink;font.pixelSize:20;wrapMode:Text.Wrap;Layout.fillWidth:true }
    Image { source:win.s.media.artwork||"";visible:false;Layout.preferredWidth:120;Layout.preferredHeight:120;Layout.alignment:Qt.AlignHCenter;fillMode:Image.PreserveAspectFit }
    Text { text:win.s.media.artist||"";color:win.muted;Layout.alignment:Qt.AlignHCenter }
    ProgressBar { from:0;to:Math.max(1,win.s.media.duration);value:win.s.media.position;Layout.fillWidth:true }
    RowLayout { Layout.alignment:Qt.AlignHCenter
        Repeater { model:["previous","toggle","next"]
            ActionButton { required property string modelData; text:"";implicitWidth:60;enabled:win.s.musicEnabled&&win.s.media.available
                Icon { anchors.centerIn:parent;name:modelData==="toggle"?(win.s.media.playing?"pause":"play"):modelData }
                onClicked:win.act("media",{action:modelData})
            }
        }
    }
    ActionButton { visible:!win.s.musicEnabled;text:win.tr("settings");onClicked:win.act("settings") }
    Item { Layout.fillHeight:true }
}
