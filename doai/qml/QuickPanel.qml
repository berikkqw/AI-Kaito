import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
GridLayout {
    id:dashboard;columns:10;columnSpacing:7;rowSpacing:7
    function label(id) {
        var keys={phone:"tab_phone",clipboard:"tab_clipboard",camera:"camera",screen_vision:"screen_vision",quit:"quit",pin:"keep_open",notes:"tab_notes",volume_panel:"volume",permissions:"permissions",notetaker:"notetaker",settings:"settings"}
        return id==="binance"?"Binance":win.tr(keys[id]||id)
    }
    function open(id) {
        if(id==="clipboard"||id==="notes")win.act("tab",{tab:id})
        else win.act(id)
    }
    Rectangle { Layout.columnSpan:2;Layout.fillWidth:true;Layout.fillHeight:true;Layout.preferredWidth:70;Layout.preferredHeight:118;radius:Math.min(win.corner,16);color:win.raised;border.color:win.line
        ColumnLayout { anchors.fill:parent;anchors.margins:8;spacing:3
            Item { Layout.fillWidth:true;Layout.fillHeight:true;implicitHeight:67
                Rectangle { anchors.centerIn:parent;width:56;height:56;radius:28;color:"transparent";border.width:3;border.color:win.s.timerRunning?win.illuminationColor:win.tint(win.ink,.14);Behavior on border.color { ColorAnimation { duration:win.s.reduceMotion?0:250 } } }
                Text { anchors.centerIn:parent;text:win.s.timerText;color:win.ink;font.pixelSize:15;font.weight:Font.Medium }
                HoverHandler { id:timerHover }
                CompactTip { visible:timerHover.hovered;text:win.tr("tab_timer") }
            }
            RowLayout { Layout.alignment:Qt.AlignHCenter;spacing:0
                ActionButton { Layout.preferredWidth:20;Layout.preferredHeight:24;symbol:"alarms";text:win.t("Будильник","Будильник","Alarms");onClicked:win.act("alarms") }
                ActionButton { Layout.preferredWidth:20;Layout.preferredHeight:24;symbol:win.s.timerRunning?"pause":"play";text:win.tr("start");onClicked:win.act(win.s.timerRunning?"timer_pause":win.s.timer.seconds===0?"timer_start":"timer_resume",{seconds:1500}) }
                ActionButton { Layout.preferredWidth:20;Layout.preferredHeight:24;symbol:"plus";text:win.tr("tab_timer");onClicked:win.act("tab",{tab:"timer"}) }
            }
        }
    }
    NowPlaying { compact:true;Layout.columnSpan:4;Layout.fillWidth:true;Layout.fillHeight:true;Layout.preferredWidth:150;Layout.preferredHeight:118 }
    GridLayout { columns:2;columnSpacing:7;rowSpacing:7;Layout.columnSpan:4;Layout.fillWidth:true;Layout.fillHeight:true;Layout.preferredWidth:136
        Repeater { model:[{id:"clipboard",icon:"clipboard"},{id:"phone",icon:"phone"},{id:"screen_vision",icon:"screen"},{id:"camera",icon:"camera"}]
            DashboardTile { required property var modelData;Layout.fillWidth:true;Layout.fillHeight:true;symbol:modelData.icon;text:dashboard.label(modelData.id)
                subtitle:modelData.id==="clipboard"&&win.s.clipboardEnabled&&win.s.clipboard.length?(win.s.clipboard[0].text||""):""
                onClicked:dashboard.open(modelData.id)
            }
        }
    }
    GridLayout { Layout.columnSpan:10;Layout.fillWidth:true;columns:7;columnSpacing:7;rowSpacing:7
        Repeater { model:[{id:"notes",icon:"notes"},{id:"notetaker",icon:"mic"},{id:"volume_panel",icon:"volume"},{id:"pin",icon:"pin"},{id:"permissions",icon:"shield"},{id:"settings",icon:"settings"},{id:"quit",icon:"power"}]
            DashboardTile { required property var modelData;Layout.fillWidth:true;Layout.preferredHeight:46;symbol:modelData.icon;text:dashboard.label(modelData.id);active:modelData.id==="pin"&&win.s.pinned;onClicked:dashboard.open(modelData.id) }
        }
    }
}
