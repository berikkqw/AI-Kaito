import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
Window {
    id:popup;objectName:"claudeWindow";title:"Claude Code · Kaito"
    width:Math.min(640,Screen.desktopAvailableWidth-24)
    height:Math.min(440,Screen.desktopAvailableHeight-24)
    minimumWidth:Math.min(460,Screen.desktopAvailableWidth-24)
    minimumHeight:Math.min(320,Screen.desktopAvailableHeight-24)
    color:"transparent";visible:false
    flags:Qt.Tool|Qt.FramelessWindowHint|Qt.WindowStaysOnTopHint
    transientParent:pinned?null:win
    property bool pinned:false
    property bool initialized:false
    property bool manualPosition:false
    property bool restoreWithKaito:false
    property bool expanded:false
    property real normalWidth:640
    property real normalHeight:440
    readonly property bool kaitoExpanded:win.visible&&win.visibility!==Window.Minimized&&win.s.level>=2
    readonly property bool interacting:visible&&(active||hover.hovered)
    onInteractingChanged:win.act("claude_window_interacting",{active:interacting})
    onPinnedChanged:{
        if(pinned){restoreWithKaito=false;fadeOut.stop();opacity=1}
        else if(!kaitoExpanded&&visible){restoreWithKaito=true;fadeOut.restart()}
    }
    onKaitoExpandedChanged:{
        if(!kaitoExpanded&&!pinned&&visible){restoreWithKaito=true;fadeIn.stop();fadeOut.restart()}
        else if(kaitoExpanded&&restoreWithKaito){restoreWithKaito=false;openBeside()}
    }
    function conceal(){restoreWithKaito=false;fadeIn.stop();if(win.s.reduceMotion)hide();else fadeOut.restart()}
    function fitPosition(){
        var left=win.screen.virtualX+12,top=win.screen.virtualY+12;
        var right=left+Screen.desktopAvailableWidth-24,bottom=top+Screen.desktopAvailableHeight-24;
        if(!manualPosition){x=win.x+win.width+12+width<=right?win.x+win.width+12:win.x-width-12;y=win.y}
        x=Math.max(left,Math.min(x,right-width));y=Math.max(top,Math.min(y,bottom-height));
    }
    function openBeside(){
        if(!kaitoExpanded&&!pinned){restoreWithKaito=true;return}
        fadeOut.stop();restoreWithKaito=false;initialized=true;fitPosition();
        if(!visible){opacity=win.s.reduceMotion?1:0;show();if(!win.s.reduceMotion)fadeIn.restart()}
        raise();requestActivate();
    }
    function toggleSize(){
        if(!expanded){normalWidth=width;normalHeight=height;width=Math.min(880,Screen.desktopAvailableWidth-24);height=Math.min(620,Screen.desktopAvailableHeight-24)}
        else{width=Math.min(normalWidth,Screen.desktopAvailableWidth-24);height=Math.min(normalHeight,Screen.desktopAvailableHeight-24)}
        expanded=!expanded;fitPosition();
    }
    NumberAnimation { id:fadeIn;target:popup;property:"opacity";to:1;duration:180;easing.type:Easing.OutCubic }
    SequentialAnimation { id:fadeOut;NumberAnimation { target:popup;property:"opacity";to:0;duration:140 } ScriptAction { script:popup.hide() } }
    onClosing:function(event){event.accepted=false;conceal()}
    HoverHandler { id:hover }
    Rectangle {
        anchors.fill:parent;radius:18;antialiasing:true
        color:win.dark?"#17191E":"#F2F3F5";border.color:win.dark?"#484B53":"#BFC3CC"
        Rectangle {
            id:titlebar;objectName:"claudeTitlebar";x:1;y:1;width:parent.width-2;height:45;radius:17
            color:win.dark?"#272930":"#E4E6EB"
            Rectangle { anchors.bottom:parent.bottom;width:parent.width;height:17;color:parent.color }
            MouseArea { anchors.fill:parent;onPressed:{popup.manualPosition=true;popup.startSystemMove()} onDoubleClicked:popup.toggleSize() }
            Row { x:16;anchors.verticalCenter:parent.verticalCenter;spacing:8
                Repeater {
                    model:[{color:"#FF5F57",mark:"×",name:"close",tip:win.t("Жабу · сеанс жалғасады","Закрыть · сеанс продолжится","Close · session continues")},{color:"#FEBC2E",mark:"−",name:"hide",tip:win.t("Жасыру","Скрыть","Hide")},{color:"#28C840",mark:"+",name:"size",tip:win.t("Өлшемді өзгерту","Изменить размер","Toggle size")}]
                    delegate:AbstractButton {
                        required property var modelData
                        objectName:"claudeTraffic_"+modelData.name;width:14;height:14;hoverEnabled:true
                        Accessible.name:modelData.tip
                        background:Rectangle { radius:7;color:parent.modelData.color;border.color:Qt.darker(color,1.15) }
                        contentItem:Text { text:parent.hovered?parent.modelData.mark:"";color:"#502720";font.pixelSize:12;horizontalAlignment:Text.AlignHCenter;verticalAlignment:Text.AlignVCenter }
                        onClicked:if(modelData.name==="size")popup.toggleSize();else popup.conceal()
                        CompactTip { visible:parent.hovered;text:parent.modelData.tip }
                    }
                }
            }
            Text { anchors.centerIn:parent;width:parent.width-230;text:"Claude Code";horizontalAlignment:Text.AlignHCenter;elide:Text.ElideRight;color:win.ink;font.pixelSize:13;font.weight:Font.DemiBold }
            Row { anchors.right:parent.right;anchors.rightMargin:10;anchors.verticalCenter:parent.verticalCenter;spacing:3
                ActionButton { objectName:"claudePin";symbol:"pin";primary:popup.pinned;text:win.t("Бекіту","Закрепить","Pin");onClicked:popup.pinned=!popup.pinned }
                ActionButton { objectName:"claudeHide";symbol:"down";text:win.t("Жасыру","Скрыть","Hide");onClicked:popup.conceal() }
            }
        }
        Loader { id:content;anchors.left:parent.left;anchors.right:parent.right;anchors.top:titlebar.bottom;anchors.bottom:parent.bottom;anchors.margins:14;active:popup.initialized;source:"Claude.qml" }
        MouseArea { anchors.right:parent.right;anchors.bottom:parent.bottom;width:14;height:14;cursorShape:Qt.SizeFDiagCursor;onPressed:{popup.manualPosition=true;popup.startSystemResize(Qt.RightEdge|Qt.BottomEdge)} }
    }
}
