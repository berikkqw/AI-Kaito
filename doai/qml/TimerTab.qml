import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
ColumnLayout {
    spacing:10
    Rectangle { Layout.fillWidth:true;Layout.preferredHeight:74;radius:20;color:win.raised;border.color:win.line
        Text { anchors.centerIn:parent;text:win.s.timerText;font.pixelSize:38;font.weight:Font.Light;color:win.ink }
    }
    Row { spacing:5;Layout.alignment:Qt.AlignHCenter
        Repeater { model:[5,15,25,45]
            ActionButton { required property int modelData;iconOnly:false;symbol:"";text:String(modelData)+" "+win.tr("minutes_short");onClicked:win.act("timer_start",{mode:"countdown",seconds:modelData*60}) }
        }
    }
    RowLayout { Layout.alignment:Qt.AlignHCenter
        RoundedSpinBox { id:minutes;from:1;to:1440;value:25 }
        ActionButton { iconOnly:false;symbol:"play";text:win.tr("start");primary:true;onClicked:win.act("timer_start",{mode:"countdown",seconds:minutes.value*60}) }
        ActionButton { symbol:win.s.timerRunning?"pause":"play";text:win.tr(win.s.timerRunning?"pause":"resume");onClicked:win.act(win.s.timerRunning?"timer_pause":"timer_resume") }
        ActionButton { symbol:"stop";text:win.tr("stop");onClicked:win.act("timer_stop") }
    }
    Item { Layout.fillHeight:true }
}
