import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
Rectangle {
    id:root;radius:16;color:win.raised;border.color:track.playing?"#70618E":win.line
    Behavior on border.color { ColorAnimation { duration:win.s.reduceMotion?0:250 } }
    property bool compact:false
    property var openLibrary:null
    readonly property var track:win.nowPlaying
    property string lastTrackKey:""
    NumberAnimation { id:trackReveal;target:musicContent;property:"opacity";from:.35;to:1;duration:240;easing.type:Easing.OutCubic }
    property double now:Date.now()
    property real pendingSeek:-1
    property string pendingTitle:""
    property string pendingSource:""
    onTrackChanged:{var key=(track.source||"")+"|"+(track.title||"")+"|"+(track.artist||"");if(key!==lastTrackKey){lastTrackKey=key;if(!win.s.reduceMotion)trackReveal.restart()}now=Date.now();if(pendingSeek>=0&&(track.title!==pendingTitle||(track.source||"")!==pendingSource||Math.abs((track.position||0)-pendingSeek)<2)){pendingSeek=-1;seekSettle.stop()}}
    function commitSeek(value,title,source){
        if(title!==(track.title||"")||source!==(track.source||""))return;
        pendingSeek=value;pendingTitle=title;pendingSource=source;seekSettle.restart();
        win.act("now_playing_control",{action:"seek",value:value,title:title,source:source});
    }
    Timer { id:seekSettle;interval:1500;onTriggered:root.pendingSeek=-1 }
    readonly property real elapsed:track.sampledAt&&track.playing?Math.max(0,(now-track.sampledAt)/1000):0
    readonly property real position:Math.min(track.duration||1e9,(track.position||0)+elapsed)
    Timer { interval:250;repeat:true;running:root.visible&&root.track.playing;onTriggered:root.now=Date.now() }
    function clock(n){return Math.floor((n||0)/60)+":"+("0"+Math.floor((n||0)%60)).slice(-2)}
    ColumnLayout { id:musicContent;anchors.fill:parent;anchors.margins:8;spacing:2
        RowLayout { Layout.fillWidth:true;spacing:8
            Rectangle { width:32;height:32;radius:10;color:win.surface
                Image { anchors.fill:parent;source:root.track.artwork||"";sourceSize:Qt.size(96,96);asynchronous:true;visible:status===Image.Ready;fillMode:Image.PreserveAspectFit;smooth:true }
                Icon { anchors.centerIn:parent;width:22;height:22;name:"music";color:win.ink;visible:!root.track.artwork }
            }
            ColumnLayout { Layout.fillWidth:true;spacing:2
                Item { Layout.fillWidth:true;implicitHeight:18;clip:true
                    Text { id:trackTitle;property real travel:0;x:-travel;text:root.track.title||win.t("Музыка ойнатылмай тұр","Музыка не играет","Nothing playing");color:win.ink;font.pixelSize:12;onTextChanged:travel=0
                        SequentialAnimation on travel { running:root.visible&&trackTitle.implicitWidth>trackTitle.parent.width&&!win.s.reduceMotion;loops:Animation.Infinite
                            PauseAnimation { duration:1300 }
                            NumberAnimation { from:0;to:Math.max(0,trackTitle.implicitWidth-trackTitle.parent.width);duration:Math.max(1800,(trackTitle.implicitWidth-trackTitle.parent.width)*35) }
                            PauseAnimation { duration:1200 }
                            NumberAnimation { to:0;duration:400 }
                        }
                    }
                }
                Text { Layout.fillWidth:true;elide:Text.ElideRight;text:root.track.artist||root.track.source||win.t("Файлдар немесе басқа қолданба","Файлы или другое приложение","Files or another app");color:win.muted;font.pixelSize:10 }
            }
            ActionButton { visible:!root.compact;symbol:"folder";text:win.tr("music_library");onClicked:root.openLibrary?root.openLibrary():win.act("tab",{tab:"music"}) }
        }
        SlimSlider { id:seekSlider;objectName:"mediaSeek";Layout.fillWidth:true;from:0;to:Math.max(1,root.track.duration||0);visible:root.track.duration>0;implicitHeight:14;enabled:!!root.track.seekable&&!B.mediaBusy
            property string dragTitle:""
            property string dragSource:""
            property bool movedWhilePressed:false
            property real dragValue:0
            Accessible.name:win.t("Әннің уақыты","Позиция трека","Track position")
            Binding { target:seekSlider;property:"value";value:root.pendingSeek>=0?root.pendingSeek:root.position;when:!seekSlider.pressed;restoreMode:Binding.RestoreNone }
            onPressedChanged:{
                if(pressed){dragTitle=root.track.title||"";dragSource=root.track.source||"";movedWhilePressed=false}
                else if(movedWhilePressed){root.commitSeek(dragValue,dragTitle,dragSource);movedWhilePressed=false}
            }
            onMoved:{if(pressed){dragValue=value;movedWhilePressed=true}else root.commitSeek(value,root.track.title||"",root.track.source||"")}
        }
        Text { visible:root.compact;text:root.clock(root.pendingSeek>=0?root.pendingSeek:root.position)+" / "+root.clock(root.track.duration);color:win.muted;font.pixelSize:9 }
        RowLayout { Layout.fillWidth:true;spacing:2
            Text { visible:!root.compact;text:root.track.duration>0?root.clock(seekSlider.pressed?seekSlider.value:root.pendingSeek>=0?root.pendingSeek:root.position)+" / "+root.clock(root.track.duration):"—";color:win.muted;font.pixelSize:10 }
            Item { Layout.fillWidth:true }
            ActionButton { Layout.preferredWidth:root.compact?24:30;enabled:!B.mediaBusy;symbol:"previous";text:win.tr("previous");onClicked:win.act("now_playing_control",{action:"previous"}) }
            ActionButton { Layout.preferredWidth:root.compact?24:30;enabled:!B.mediaBusy;symbol:root.track.playing?"pause":"play";text:win.tr(root.track.playing?"pause":"play");onClicked:win.act("now_playing_control",{action:root.track.playing?"pause":"play"}) }
            ActionButton { Layout.preferredWidth:root.compact?24:30;enabled:!B.mediaBusy;symbol:"next";text:win.tr("next");onClicked:win.act("now_playing_control",{action:"next"}) }
            Item { visible:root.compact;Layout.fillWidth:true }
            Icon { name:"volume";width:14;height:14;color:win.ink;visible:!root.compact&&root.width>310 }
            SlimSlider { id:volumeSlider;visible:!root.compact;Layout.preferredWidth:Math.max(32,Math.min(65,root.width-230));from:0;to:100;onMoved:win.act("volume_set",{value:value})
                Binding { target:volumeSlider;property:"value";value:B.volumeState.value;when:!volumeSlider.pressed;restoreMode:Binding.RestoreNone }
            }
        }
    }
}
