import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
GridLayout {
 id:dashboard;columns:10;columnSpacing:6;rowSpacing:6
 Rectangle { Layout.columnSpan:2;Layout.fillWidth:true;Layout.fillHeight:true;Layout.preferredWidth:70;Layout.preferredHeight:118;radius:16;color:win.raised;border.color:win.line
  ColumnLayout { anchors.fill:parent;anchors.margins:8;spacing:3
   Text { text:win.tr("tab_timer");color:win.ink;font.pixelSize:11 }
   Item { Layout.fillWidth:true;Layout.fillHeight:true;implicitHeight:58
    Rectangle { anchors.centerIn:parent;width:56;height:56;radius:28;color:"transparent";border.width:3;border.color:win.s.timerRunning?"#B5A1E8":"#554B6B";Behavior on border.color { ColorAnimation { duration:win.s.reduceMotion?0:250 } } }
    Text { anchors.centerIn:parent;text:win.s.timerText;color:win.ink;font.pixelSize:16 }
   }
   RowLayout { Layout.alignment:Qt.AlignHCenter;spacing:0
    ActionButton { Layout.preferredWidth:20;Layout.preferredHeight:24;symbol:"stop";text:win.tr("stop");onClicked:win.act("timer_stop") }
    ActionButton { Layout.preferredWidth:20;Layout.preferredHeight:24;symbol:win.s.timerRunning?"pause":"play";text:win.tr("start");onClicked:win.act(win.s.timerRunning?"timer_pause":win.s.timer.seconds===0?"timer_start":"timer_resume",{seconds:1500}) }
    ActionButton { Layout.preferredWidth:20;Layout.preferredHeight:24;symbol:"plus";text:win.tr("tab_timer");onClicked:win.act("tab",{tab:"timer"}) }
   }
  }
 }
 NowPlaying { compact:true;Layout.columnSpan:3;Layout.fillWidth:true;Layout.fillHeight:true;Layout.preferredWidth:112;Layout.preferredHeight:118 }
 DashboardTile { Layout.columnSpan:3;Layout.fillWidth:true;Layout.fillHeight:true;Layout.preferredWidth:100;text:win.tr("tab_clipboard");symbol:"clipboard";subtitle:win.s.clipboardEnabled&&win.s.clipboard.length?(win.s.clipboard[0].text||win.tr("clipboard_hint")):win.t("Мәтінді көшіріңіз","Скопируйте текст","Copy some text");onClicked:win.act("tab",{tab:"clipboard"}) }
 GridLayout { columns:2;columnSpacing:7;rowSpacing:7;Layout.columnSpan:2;Layout.fillWidth:true;Layout.fillHeight:true;Layout.preferredWidth:82
  Repeater { model:[{id:"phone",icon:"phone"},{id:"screen_vision",icon:"screen"},{id:"camera",icon:"camera"},{id:"quit",icon:"power"}]
   DashboardTile { required property var modelData;Layout.fillWidth:true;Layout.fillHeight:true;symbol:modelData.icon;onClicked:win.act(modelData.id);Accessible.name:win.tr(modelData.id);CompactTip { visible:parent.hovered;text:win.tr(modelData.id) } }
  }
 }
 DashboardTile { Layout.columnSpan:2;Layout.fillWidth:true;Layout.preferredHeight:48;symbol:"pin";text:win.tr("keep_open");active:win.s.pinned;onClicked:win.act("pin") }
 DashboardTile { Layout.columnSpan:3;Layout.fillWidth:true;Layout.preferredHeight:48;symbol:"notes";text:win.tr("tab_notes");subtitle:"";onClicked:win.act("tab",{tab:"notes"}) }
 RowLayout { Layout.columnSpan:5;Layout.fillWidth:true;Layout.fillHeight:true;spacing:7
  Repeater { model:[{id:"binance",icon:"binance"},{id:"volume_panel",icon:"volume"},{id:"permissions",icon:"shield"},{id:"notetaker",icon:"mic"},{id:"settings",icon:"settings"}]
   DashboardTile { required property var modelData;Layout.fillWidth:true;Layout.fillHeight:true;symbol:modelData.icon;Accessible.name:win.tr(modelData.id);onClicked:win.act(modelData.id);CompactTip { visible:parent.hovered;text:win.tr(modelData.id) } }
  }
 }
}
