import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
ColumnLayout {
    id:root;objectName:"musicSection";spacing:3
    property bool expanded:false
    property string section:"yandex"
    readonly property var online:B.yandexState
    readonly property var playing:B.yandexMedia
    function clock(seconds){var s=Math.max(0,Math.floor(seconds||0));return Math.floor(s/60)+":"+(s%60<10?"0":"")+(s%60)}
    function browse(action,data){var args=data||{};args.action=action;win.act("yandex_browse",args)}
    Component.onCompleted:browse("open")
    RowLayout { Layout.fillWidth:true;spacing:3
        ActionButton { symbol:"back";text:win.t("Артқа","Назад","Back");onClicked:root.browse("back") }
        ActionButton { symbol:"music";text:"Яндекс Музыка";primary:section==="yandex";onClicked:{root.section="yandex";root.browse("home")} }
        ActionButton { symbol:"heart";text:win.t("Менің коллекциям","Моя коллекция","My collection");onClicked:{root.section="yandex";root.browse("collection")} }
        ActionButton { symbol:"screen";text:win.t("Басқа қолданбалар","Другие приложения","Other apps");primary:section==="system";onClicked:root.section="system" }
        ActionButton { symbol:"folder";text:win.tr("music_library");primary:section==="files";onClicked:root.section="files" }
        Text { Layout.fillWidth:true;text:online.title||"Яндекс Музыка";color:win.ink;font.pixelSize:11;elide:Text.ElideRight }
        ActionButton { symbol:"refresh";text:win.tr("refresh");onClicked:root.browse("refresh") }
    }
    RowLayout { visible:section==="yandex";Layout.fillWidth:true
        RoundedField { id:search;Layout.fillWidth:true;implicitHeight:25;placeholderText:win.t("Ән, орындаушы немесе плейлист","Трек, исполнитель или плейлист","Track, artist or playlist");onAccepted:root.browse("search",{query:text}) }
        ActionButton { symbol:"search";text:win.tr("search");onClicked:root.browse("search",{query:search.text}) }
    }
    Text { visible:section==="yandex"&&!!online.error&&online.notice!=="subscription";Layout.fillWidth:true;wrapMode:Text.Wrap;color:win.muted;font.pixelSize:10;text:online.error==="playback"?win.t("Ән қосылмады. Қайталап көріңіз немесе басқа ән таңдаңыз.","Трек не запустился. Повторите или выберите другой.","Track did not start. Retry or choose another."):win.t("Плеер жүктелмеді. Жаңарту батырмасын басыңыз.","Плеер не загрузился. Нажмите обновление.","Player failed to load. Press refresh.") }
    Text { visible:section==="yandex"&&online.notice==="subscription";Layout.fillWidth:true;wrapMode:Text.Wrap;color:win.muted;font.pixelSize:10;text:win.t("Яндекс толық коллекция үшін Плюс сұрайды","Яндекс запрашивает Плюс для полной коллекции","Yandex requests Plus for the full collection") }
    Item { visible:section==="yandex";Layout.fillWidth:true;Layout.fillHeight:true;Layout.minimumHeight:35
        ListView { id:list;anchors.fill:parent;clip:true;spacing:3;model:online.rows||[]
            delegate:ItemDelegate { required property var modelData;width:list.width;height:root.expanded?54:34;padding:3
                background:Rectangle { radius:9;color:parent.hovered?win.hoverFill:win.raised }
                contentItem:RowLayout { spacing:6
                    Image { source:modelData.cover;sourceSize:Qt.size(84,84);Layout.preferredWidth:root.expanded?42:26;Layout.preferredHeight:root.expanded?42:26;fillMode:Image.PreserveAspectFit;asynchronous:true }
                    Text { Layout.fillWidth:true;text:modelData.title+(modelData.artist?" · "+modelData.artist:"");color:win.ink;font.pixelSize:root.expanded?13:11;elide:Text.ElideRight }
                    Icon { name:modelData.kind==="playlist"?"forward":"play";width:16;height:16;color:win.ink }
                }
                onClicked:root.browse("select",{id:modelData.id})
            }
            footer:ActionButton { width:list.width;height:24;iconOnly:false;symbol:"down";text:win.t("Тағы көрсету","Показать ещё","Show more");visible:list.count>0;onClicked:root.browse("more") }
            ScrollBar.vertical:SlimScrollBar {}
        }
        Text { anchors.centerIn:parent;width:parent.width;visible:list.count===0;horizontalAlignment:Text.AlignHCenter;wrapMode:Text.Wrap;font.pixelSize:10;color:win.muted;text:online.error?win.t("Жүктеу қатесі. Қайта жаңартыңыз.","Ошибка загрузки. Обновите список.","Load failed. Refresh the list."):online.loading||!online.ready?win.tr("working"):win.t("Әнді іздеңіз немесе коллекцияны ашыңыз","Найдите трек или откройте коллекцию","Search for a track or open your collection") }
    }
    Rectangle { visible:section==="yandex";Layout.fillWidth:true;implicitHeight:49;radius:10;color:win.raised;border.color:win.line
        ColumnLayout { anchors.fill:parent;anchors.margins:4;spacing:0
            RowLayout { Layout.fillWidth:true;spacing:3
                Image { source:root.playing.artwork||"";sourceSize:Qt.size(48,48);Layout.preferredWidth:22;Layout.preferredHeight:22;asynchronous:true;fillMode:Image.PreserveAspectFit }
                Text { Layout.fillWidth:true;text:root.playing.title||win.t("Ән таңдаңыз","Выберите трек","Choose a track");color:win.ink;font.pixelSize:11;elide:Text.ElideRight }
                ActionButton { width:24;height:24;symbol:"previous";text:win.tr("previous");onClicked:win.act("yandex_control",{action:"previous"}) }
                ActionButton { width:24;height:24;symbol:root.playing.playing?"pause":"play";text:win.tr("play");onClicked:win.act("yandex_control",{action:root.playing.playing?"pause":"play"}) }
                ActionButton { width:24;height:24;symbol:"next";text:win.tr("next");onClicked:win.act("yandex_control",{action:"next"}) }
            }
            RowLayout { Layout.fillWidth:true;spacing:5
            Text { text:root.clock(root.playing.position);color:win.muted;font.pixelSize:9 }
            SlimSlider { id:seek;Layout.fillWidth:true;implicitHeight:10;from:0;to:Math.max(1,root.playing.duration||0);enabled:!!root.playing.seekable;onMoved:win.act("yandex_control",{action:"seek",value:value,source:root.playing.source,title:root.playing.title})
                Binding { target:seek;property:"value";value:root.playing.position||0;when:!seek.pressed }
            }
            Text { text:root.clock(root.playing.duration);color:win.muted;font.pixelSize:9 }
            }
        }
    }
    NowPlaying { visible:section==="system";Layout.fillWidth:true;Layout.fillHeight:true;Layout.minimumHeight:88;openLibrary:function(){root.section="files"} }
    ScrollView { visible:section==="files";Layout.fillWidth:true;Layout.fillHeight:true;clip:true
        MusicLibrary { width:parent.width;implicitHeight:310 }
    }
}
