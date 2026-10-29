import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
ColumnLayout {
    spacing:20
    RowLayout { Layout.alignment:Qt.AlignHCenter
        ComboBox { id:mode; model:["countdown","stopwatch","pomodoro"] }
        SpinBox { id:minutes; from:1;to:1440;value:25 }
        Text { text:win.tr("minutes");color:win.muted }
    }
    Text { text:win.s.timerText;font.family:"Segoe UI Variable";font.pixelSize:76;font.weight:Font.Light;color:win.ink;Layout.alignment:Qt.AlignHCenter }
    Text { text:win.tr(win.s.timer.phase);color:win.accent;Layout.alignment:Qt.AlignHCenter }
    RowLayout { Layout.alignment:Qt.AlignHCenter
        ActionButton { text:win.tr("start");primary:true;onClicked:win.act("timer_start",{mode:mode.currentText,seconds:minutes.value*60}) }
        ActionButton { text:win.tr(win.s.timerRunning?"pause":"resume");onClicked:win.act(win.s.timerRunning?"timer_pause":"timer_resume") }
        ActionButton { text:win.tr("stop");onClicked:win.act("timer_stop") }
    }
    Item { Layout.fillHeight:true }
}
