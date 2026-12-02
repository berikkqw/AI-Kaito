import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
ColumnLayout {
    ScrollView { Layout.fillWidth:true;Layout.fillHeight:true;clip:true
        TextArea { text:win.s.hookDiff;readOnly:true;selectByMouse:true;wrapMode:TextEdit.Wrap;font.family:"Consolas";font.pixelSize:12;color:win.ink;background:null }
    }
    RowLayout { ActionButton { iconOnly:false;symbol:"check";text:win.tr("apply_diff");primary:true;onClicked:win.act("apply_hooks") } ActionButton { iconOnly:false;symbol:"close";text:win.tr("cancel");onClicked:win.act("settings") } }
}
