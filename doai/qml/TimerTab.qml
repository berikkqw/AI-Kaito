import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
ColumnLayout {
    spacing:20
    Item { Layout.fillHeight:true }
    Icon { name:"timer";color:win.ink;width:36;height:36;Layout.alignment:Qt.AlignHCenter }
    Text { text:win.s.timerText;font.family:"Segoe UI Variable";font.pixelSize:64;font.weight:Font.Light;color:win.ink;Layout.alignment:Qt.AlignHCenter }
    RowLayout { Layout.alignment:Qt.AlignHCenter
        Repeater { model:[5,15,25,45]
            ActionButton { required property int modelData;text:modelData+" "+win.tr("minutes");onClicked:win.act("timer_start",{mode:"countdown",seconds:modelData*60}) }
        }
    }
    RowLayout { Layout.alignment:Qt.AlignHCenter
        SpinBox { id:minutes;from:1;to:1440;value:25 }
        ActionButton { text:win.tr("start");primary:true;onClicked:win.act("timer_start",{mode:"countdown",seconds:minutes.value*60}) }
        ActionButton { text:win.tr(win.s.timerRunning?"pause":"resume");onClicked:win.act(win.s.timerRunning?"timer_pause":"timer_resume") }
        ActionButton { text:win.tr("stop");onClicked:win.act("timer_stop") }
    }
    Item { Layout.fillHeight:true }
}
