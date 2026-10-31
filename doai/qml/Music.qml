import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import QtQuick.Dialogs
ColumnLayout {
    id:root;spacing:7
    property string section:"library"
    readonly property color accent:win.sectionColor("music")
    readonly property var playback:B.music.state
    readonly property var library:B.musicLibrary
    readonly property var rows:library.filter(function(r){return (section==="favorites"?r.favorite:section==="radio"?r.kind==="radio":r.kind==="file")&&r.title.toLowerCase().indexOf(search.text.toLowerCase())>=0})
    function clock(seconds){return Math.floor(seconds/60)+":"+("0"+Math.floor(seconds%60)).slice(-2)}
    FileDialog { id:audioFiles;fileMode:FileDialog.OpenFiles;nameFilters:["Audio (*.mp3 *.flac *.wav *.ogg *.opus *.m4a *.aac *.wma)"];onVisibleChanged:win.dialogOpen=visible;onAccepted:win.act("music_import",{urls:selectedFiles.map(function(u){return u.toString()})}) }
    RowLayout { Layout.fillWidth:true;spacing:4
        Repeater { model:[{id:"library",icon:"music",label:"music_library"},{id:"favorites",icon:"heart",label:"music_favorites"},{id:"radio",icon:"radio",label:"music_radio"},{id:"spotify",icon:"link",label:"Spotify"}]
            ActionButton { required property var modelData;symbol:modelData.icon;text:modelData.label==="Spotify"?"Spotify":win.tr(modelData.label);accent:root.accent;primary:root.section===modelData.id;onClicked:root.section=modelData.id }
        }
        Text { text:root.section==="spotify"?"Spotify Free":win.tr("music_"+root.section);color:win.ink;font.pixelSize:12;Layout.fillWidth:true;elide:Text.ElideRight }
        ActionButton { symbol:"plus";text:win.tr("music_add");onClicked:audioFiles.open() }
    }
    ColumnLayout { visible:root.section==="spotify";Layout.fillWidth:true;Layout.fillHeight:true
        Text { text:win.tr("spotify_free_info");color:win.muted;font.pixelSize:12;Layout.fillWidth:true;wrapMode:Text.Wrap }
        ActionButton { iconOnly:false;symbol:"external";text:win.tr("spotify_web");onClicked:win.act("spotify") }
        Item { Layout.fillHeight:true }
    }
    Rectangle { visible:root.section!=="spotify";Layout.fillWidth:true;implicitHeight:32;radius:16;color:win.raised;border.color:search.activeFocus?win.tint(root.accent,0.6):win.line
        RowLayout { anchors.fill:parent;anchors.leftMargin:12;anchors.rightMargin:10;spacing:7
            Icon { name:"search";color:win.muted;Layout.preferredWidth:15;Layout.preferredHeight:15 }
            TextField { id:search;Layout.fillWidth:true;implicitHeight:30;leftPadding:0;rightPadding:0;color:win.ink;placeholderText:win.tr("music_search");placeholderTextColor:win.muted;font.pixelSize:12;background:null }
        }
    }
    Item { visible:root.section!=="spotify";Layout.fillWidth:true;Layout.fillHeight:true;Layout.minimumHeight:36
        ListView { id:tracks;anchors.fill:parent;clip:true;spacing:4;model:root.rows
            delegate:Rectangle { required property var modelData;width:tracks.width-4;height:38;radius:15;color:root.playback.id===modelData.id?win.tint(root.accent,0.15):trackHover.hovered?win.hoverFill:win.raised
                HoverHandler { id:trackHover }
                Behavior on color { ColorAnimation { duration:win.s.reduceMotion?0:120 } }
                RowLayout { anchors.fill:parent;anchors.margins:4;spacing:5
                    ActionButton { width:26;height:26;symbol:root.playback.id===modelData.id&&root.playback.playing?"pause":"play";text:win.tr("play");accent:root.accent;tinted:root.playback.id===modelData.id;onClicked:root.playback.id===modelData.id?win.act("music_control",{action:"toggle"}):win.act("music_play",{id:modelData.id,queue:root.rows.map(function(r){return r.id})}) }
                    Text { text:modelData.title;color:win.ink;font.pixelSize:12;elide:Text.ElideRight;Layout.fillWidth:true }
                    ActionButton { width:26;height:26;symbol:"heart";text:win.tr("music_favorites");primary:modelData.favorite;onClicked:win.act("music_favorite",{id:modelData.id}) }
                    ActionButton { visible:modelData.kind==="file";width:26;height:26;symbol:"close";text:win.tr("music_remove");onClicked:win.act("music_remove",{id:modelData.id}) }
                }
            }
            ScrollBar.vertical:ScrollBar {}
        }
        Text { anchors.centerIn:parent;visible:root.rows.length===0;width:parent.width;text:win.tr(root.section==="favorites"?"music_no_favorites":"music_empty");color:win.muted;font.pixelSize:12;wrapMode:Text.Wrap;horizontalAlignment:Text.AlignHCenter }
    }
    Rectangle { Layout.fillWidth:true;implicitHeight:86;radius:20;color:win.raised;border.color:win.tint(root.accent,0.24)
        Rectangle { anchors.fill:parent;anchors.margins:1;radius:19;gradient:Gradient { GradientStop { position:0;color:win.tint(root.accent,0.08) } GradientStop { position:1;color:"transparent" } } }
        ColumnLayout { anchors.fill:parent;anchors.margins:10;spacing:1
            RowLayout { Layout.fillWidth:true
                Icon { name:root.playback.kind==="radio"?"radio":"music";color:root.accent;Layout.preferredWidth:17;Layout.preferredHeight:17 }
                Text { text:root.playback.error?win.tr(root.playback.error):root.playback.loading?win.tr("working"):root.playback.title||win.tr("music_select");color:win.ink;font.pixelSize:12;elide:Text.ElideRight;Layout.fillWidth:true }
                Text { text:root.playback.kind==="radio"?"SomaFM":root.clock(root.playback.position)+" / "+root.clock(root.playback.duration);color:win.muted;font.pixelSize:12 }
            }
            SlimSlider { Layout.fillWidth:true;implicitHeight:13;from:0;to:Math.max(1,root.playback.duration);value:root.playback.position;enabled:root.playback.seekable;onMoved:win.act("music_control",{action:"seek",value:value}) }
            RowLayout { Layout.fillWidth:true;spacing:3
                ActionButton { width:26;height:26;symbol:"shuffle";text:win.tr("music_shuffle");primary:root.playback.shuffle;onClicked:win.act("music_control",{action:"shuffle"}) }
                ActionButton { width:26;height:26;symbol:"previous";text:win.tr("previous");enabled:root.playback.id.length>0;onClicked:win.act("music_control",{action:"previous"}) }
                ActionButton { width:32;height:28;symbol:root.playback.playing?"pause":"play";text:win.tr(root.playback.playing?"pause":"play");primary:true;enabled:root.playback.id.length>0;onClicked:win.act("music_control",{action:"toggle"}) }
                ActionButton { width:26;height:26;symbol:"next";text:win.tr("next");enabled:root.playback.id.length>0;onClicked:win.act("music_control",{action:"next"}) }
                ActionButton { width:26;height:26;symbol:"stop";text:win.tr("stop");onClicked:win.act("music_control",{action:"stop"}) }
                ActionButton { width:26;height:26;symbol:"repeat";text:win.tr("music_repeat");primary:root.playback.repeat;onClicked:win.act("music_control",{action:"repeat"}) }
                Item { Layout.fillWidth:true }
                Icon { name:"volume";color:win.muted;Layout.preferredWidth:15;Layout.preferredHeight:15 }
                SlimSlider { Layout.preferredWidth:80;implicitHeight:24;from:0;to:100;value:root.playback.volume;onMoved:win.act("music_control",{action:"volume",value:value}) }
            }
        }
    }
}
