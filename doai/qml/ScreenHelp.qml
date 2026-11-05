import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
ColumnLayout {
    id:root;spacing:7
    function t(kk,ru,en){return win.s.language==="kk"?kk:win.s.language==="ru"?ru:en}
    RowLayout { Layout.fillWidth:true
        Text { text:root.t("Экран көмекшісі","Помощь по экрану","Screen help");color:win.ink;font.pixelSize:14;font.weight:Font.DemiBold;Layout.fillWidth:true }
        ActionButton { symbol:"screen";text:root.t("Жаңа сурет","Новый снимок","New capture");onClicked:win.act("screen_vision") }
        ActionButton { symbol:"close";text:win.tr("cancel");onClicked:win.act("screen_discard") }
    }
    Rectangle { visible:!win.s.screenPreview;Layout.fillWidth:true;implicitHeight:contextRow.implicitHeight+16;radius:14;color:win.tint("#28c8b2",0.09);border.color:win.tint("#28c8b2",0.2)
        RowLayout { id:contextRow;anchors.fill:parent;anchors.margins:8;spacing:8
            Rectangle { width:7;height:7;radius:3.5;color:win.s.screenMonitor.enabled?(win.s.screenMonitor.error?"#ec6b73":"#28c8b2"):win.muted }
            Text { text:win.s.screenMonitor.enabled?root.t("Экран контексті · жергілікті","Контекст экрана · локально","Screen context · local"):root.t("Экран контекстін баптаудан қосыңыз","Включите контекст экрана в настройках","Enable screen context in settings");color:win.ink;font.pixelSize:11;Layout.fillWidth:true;wrapMode:Text.Wrap }
            ActionButton { symbol:"chat";text:root.t("Экранды түсіндір","Объясни экран","Explain screen");visible:win.s.screenMonitor.enabled;enabled:!win.s.busy;accent:"#28c8b2";tinted:true;onClicked:win.act("screen_monitor_ask") }
            ActionButton { symbol:win.s.screenMonitor.enabled?"stop":"settings";text:win.s.screenMonitor.enabled?win.tr("stop"):win.tr("settings");onClicked:win.act(win.s.screenMonitor.enabled?"screen_monitor_stop":"settings") }
        }
    }
    Text { text:root.t("Қажетті бөлікті тышқанмен белгілеңіз","Выделите нужную область мышью","Drag to select an area");color:win.muted;font.pixelSize:12;visible:win.s.screenPreview.length>0 }
    Rectangle { Layout.fillWidth:true;Layout.fillHeight:true;Layout.minimumHeight:win.s.screenPreview?80:42;radius:14;color:win.raised;clip:true
        Image { id:preview;anchors.fill:parent;anchors.margins:3;source:win.s.screenPreview;fillMode:Image.PreserveAspectFit;cache:false
            Item { id:canvas;x:(preview.width-preview.paintedWidth)/2;y:(preview.height-preview.paintedHeight)/2;width:preview.paintedWidth;height:preview.paintedHeight
                property real selectionLeft:0;property real selectionTop:0;property real selectionRight:1;property real selectionBottom:1
                Rectangle { x:canvas.selectionLeft*canvas.width;y:canvas.selectionTop*canvas.height;width:(canvas.selectionRight-canvas.selectionLeft)*canvas.width;height:(canvas.selectionBottom-canvas.selectionTop)*canvas.height;color:"#18000000";border.color:"white";border.width:2
                    Rectangle { anchors.fill:parent;anchors.margins:2;color:"transparent";border.color:"black";border.width:1 }
                }
                MouseArea { anchors.fill:parent;enabled:width>0&&height>0;cursorShape:Qt.CrossCursor;property real startX:0;property real startY:0
                    function select(mouse){var ex=Math.max(0,Math.min(1,mouse.x/width));var ey=Math.max(0,Math.min(1,mouse.y/height));canvas.selectionLeft=Math.min(startX,ex);canvas.selectionRight=Math.max(startX,ex);canvas.selectionTop=Math.min(startY,ey);canvas.selectionBottom=Math.max(startY,ey)}
                    onPressed:function(mouse){startX=mouse.x/width;startY=mouse.y/height;select(mouse)}
                    onPositionChanged:function(mouse){if(pressed)select(mouse)}
                    onReleased:function(mouse){select(mouse);if(canvas.selectionRight-canvas.selectionLeft<0.02||canvas.selectionBottom-canvas.selectionTop<0.02){canvas.selectionLeft=0;canvas.selectionTop=0;canvas.selectionRight=1;canvas.selectionBottom=1}}
                }
            }
            onSourceChanged:{canvas.selectionLeft=0;canvas.selectionTop=0;canvas.selectionRight=1;canvas.selectionBottom=1}
        }
        Text { anchors.centerIn:parent;visible:!win.s.screenPreview;text:root.t("Экранды түсіру үшін жоғарғы белгішені басыңыз","Нажмите значок снимка сверху","Use the capture icon above");color:win.muted;font.pixelSize:12 }
    }
    RoundedField { id:goal;Layout.fillWidth:true;placeholderText:root.t("Нені табу керек?","Что нужно найти?","What should I point out?");maximumLength:1500 }
    RowLayout { Layout.fillWidth:true
        Repeater { model:[{id:"guide",label:root.t("Көрсет","Покажи","Guide"),icon:"screen"},{id:"explain",label:root.t("Түсіндір","Объясни","Explain"),icon:"chat"},{id:"translate",label:root.t("Аудар","Переведи","Translate"),icon:"language"},{id:"help",label:root.t("Көмектес","Помоги","Help"),icon:"spark"}]
            ActionButton { required property var modelData;Layout.fillWidth:true;iconOnly:false;symbol:modelData.icon;text:modelData.label;enabled:win.s.screenPreview.length>0&&!win.s.busy;onClicked:win.act("screen_analyze",{operation:modelData.id,goal:goal.text,x:canvas.selectionLeft,y:canvas.selectionTop,width:canvas.selectionRight-canvas.selectionLeft,height:canvas.selectionBottom-canvas.selectionTop}) }
        }
    }
}
