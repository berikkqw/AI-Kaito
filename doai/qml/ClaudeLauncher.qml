import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
ColumnLayout {
    spacing:10
    Component.onCompleted:Qt.callLater(win.openClaudeWindow)
    Item { Layout.fillHeight:true }
    Icon { Layout.alignment:Qt.AlignHCenter;width:32;height:32;name:"claude";color:win.accent }
    Text { Layout.fillWidth:true;text:"Claude Code";color:win.ink;font.pixelSize:16;horizontalAlignment:Text.AlignHCenter }
    ActionButton { Layout.alignment:Qt.AlignHCenter;iconOnly:false;symbol:"external";text:win.t("Бөлек терезені ашу","Открыть отдельное окно","Open separate window");onClicked:win.openClaudeWindow() }
    Item { Layout.fillHeight:true }
}
