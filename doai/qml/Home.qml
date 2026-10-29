import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
ColumnLayout {
    Mascot { Layout.alignment:Qt.AlignHCenter;width:42;height:42;skin:win.s.skin;mood:win.s.mood;animate:!win.s.reduceMotion }
    Row { Layout.alignment:Qt.AlignHCenter;spacing:8
        Repeater { model:["chat","agents","notes","timer"]
            ActionButton { required property string modelData;symbol:modelData;text:win.tr("tab_"+modelData);onClicked:win.act("tab",{tab:modelData}) }
        }
    }
    Item { Layout.fillHeight:true }
}
