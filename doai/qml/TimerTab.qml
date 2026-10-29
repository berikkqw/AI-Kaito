import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
ColumnLayout {
    spacing:4
    Text { text:win.s.timerText;font.pixelSize:36;color:win.ink;Layout.alignment:Qt.AlignHCenter }
    Row { spacing:5;Layout.alignment:Qt.AlignHCenter
        Repeater { model:[5,15,25,45]
            ActionButton { required property int modelData;iconOnly:false;symbol:"";text:String(modelData)+" "+win.tr("minutes_short");onClicked:win.act("timer_start",{mode:"countdown",seconds:modelData*60}) }
        }
    }
    RowLayout { Layout.alignment:Qt.AlignHCenter
        SpinBox { id:minutes;from:1;to:1440;value:25;implicitWidth:100;implicitHeight:30 }
        ActionButton { iconOnly:false;symbol:"play";text:win.tr("start");primary:true;onClicked:win.act("timer_start",{mode:"countdown",seconds:minutes.value*60}) }
        ActionButton { symbol:win.s.timerRunning?"pause":"play";text:win.tr(win.s.timerRunning?"pause":"resume");onClicked:win.act(win.s.timerRunning?"timer_pause":"timer_resume") }
        ActionButton { symbol:"stop";text:win.tr("stop");onClicked:win.act("timer_stop") }
    }
    Item { Layout.fillHeight:true }
}
