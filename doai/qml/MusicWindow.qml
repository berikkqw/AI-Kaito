import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
Window {
    id:popup;objectName:"musicWindow";title:"Яндекс Музыка · Kaito"
    width:Math.min(300,(Screen.desktopAvailableHeight-24)*.75,Screen.desktopAvailableWidth-24)
    height:width*4/3
    color:"transparent";visible:false
    flags:Qt.Tool|Qt.FramelessWindowHint|Qt.WindowStaysOnTopHint
    transientParent:pinned?null:win
    property bool pinned:false
    property bool manualPosition:false
    onPinnedChanged:{if(pinned){hideMotion.stop();restoreWithKaito=false;opacity=1}else if(!kaitoExpanded&&visible){restoreWithKaito=true;hideMotion.restart()}}
    property bool initialized:false
    property bool restoreWithKaito:false
    readonly property bool kaitoExpanded:win.visible&&win.visibility!==Window.Minimized&&win.s.level>=2
    onKaitoExpandedChanged:{
        if(!kaitoExpanded&&!pinned){
            if(visible||placement.running){restoreWithKaito=true;placement.stop();hideMotion.restart()}
        } else if(restoreWithKaito){restoreWithKaito=false;placement.restart()}
    }
    function conceal(){restoreWithKaito=false;placement.stop();if(win.s.reduceMotion){hide();return;}hideMotion.restart()}
    NumberAnimation { id:showMotion;target:popup;property:"opacity";from:0;to:1;duration:220;easing.type:Easing.OutCubic }
    SequentialAnimation { id:hideMotion;NumberAnimation { target:popup;property:"opacity";to:0;duration:150;easing.type:Easing.InCubic } ScriptAction { script:popup.hide() } }
    function openBeside(){
        if(visible){conceal();return;}
        placement.restart();
    }
    Timer { id:placement;interval:180;onTriggered:popup.showBeside() }
    function showBeside(){
        if(!kaitoExpanded&&!pinned){restoreWithKaito=true;return;}
        hideMotion.stop();showMotion.stop();
        var left=win.screen.virtualX+12,top=win.screen.virtualY;
        var right=left+Screen.desktopAvailableWidth-24,bottom=top+Screen.desktopAvailableHeight-12;
        if(!manualPosition){x=win.x+win.width+12+width<=right?win.x+win.width+12:Math.max(left,win.x-width-12);
        y=Math.max(top,Math.min(bottom-height,win.y));}
        initialized=true;opacity=win.s.reduceMotion?1:0;show();raise();requestActivate();
        if(!win.s.reduceMotion)showMotion.start();
        win.act("yandex_browse",{action:"open"});
    }
    onVisibleChanged:win.act("music_window_visible",{visible:visible})
    HoverHandler { onHoveredChanged:win.act("music_window_hover",{active:hovered}) }
    onClosing:function(event){event.accepted=false;conceal()}
    Rectangle {
        anchors.fill:parent;radius:20;scale:.97+.03*popup.opacity;antialiasing:true
        color:win.dark?"#F01A202B":"#F0EDF1F7";border.color:win.line
        ColumnLayout {
            anchors.fill:parent;anchors.margins:12;spacing:8
            RowLayout {
                Layout.fillWidth:true
                Icon { name:"music";width:24;height:24;color:win.accent }
                Text { text:"Яндекс Музыка";color:win.ink;font.pixelSize:14;font.weight:Font.DemiBold }
                Item { Layout.fillWidth:true;Layout.fillHeight:true
                    MouseArea { anchors.fill:parent;onPressed:{popup.manualPosition=true;popup.startSystemMove()} }
                }
                ActionButton { symbol:"pin";primary:popup.pinned;text:win.t("Бекіту","Закрепить","Pin");onClicked:{popup.pinned=!popup.pinned;popup.restoreWithKaito=false;if(popup.pinned)popup.manualPosition=true} }
                ActionButton { symbol:"down";text:win.t("Жасыру","Скрыть","Hide");onClicked:popup.conceal() }
            }
            RowLayout {
                Layout.fillWidth:true;Layout.fillHeight:true;spacing:10
                Rectangle {
                    visible:popup.width>=550;Layout.preferredWidth:145;Layout.fillHeight:true
                    radius:18;color:win.raised
                    ColumnLayout {
                        anchors.fill:parent;anchors.margins:10;spacing:8
                        Item { Layout.fillWidth:true;Layout.preferredHeight:125
                            Image { anchors.fill:parent;source:B.yandexMedia.artwork||"";sourceSize:Qt.size(250,250);fillMode:Image.PreserveAspectFit;asynchronous:true }
                            Icon { anchors.centerIn:parent;width:64;height:64;name:"music";color:win.accent;visible:!B.yandexMedia.artwork }
                        }
                        Text { Layout.fillWidth:true;text:B.yandexMedia.title||win.t("Ән таңдаңыз","Выберите трек","Choose a track");color:win.ink;font.pixelSize:13;font.weight:Font.DemiBold;wrapMode:Text.Wrap;maximumLineCount:2;elide:Text.ElideRight }
                        Text { Layout.fillWidth:true;text:B.yandexMedia.artist||"Яндекс Музыка";color:win.muted;font.pixelSize:12;elide:Text.ElideRight }
                        Item { Layout.fillHeight:true }
                    }
                }
                Loader { id:content;Layout.fillWidth:true;Layout.fillHeight:true;active:popup.initialized;sourceComponent:Component { Music { expanded:true } } }
            }
        }
    }
}
