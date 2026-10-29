import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
ColumnLayout {
    spacing:18
    Mascot { Layout.alignment:Qt.AlignHCenter;width:78;height:78;mood:"wave";animate:!win.s.reduceMotion }
    Text { text:win.tr("island_onboarding_hint");color:win.muted;wrapMode:Text.Wrap;Layout.fillWidth:true;horizontalAlignment:Text.AlignHCenter }
    TextField { id:name;placeholderText:win.tr("name");maximumLength:24;Layout.fillWidth:true;onAccepted:save.clicked() }
    ComboBox { id:language;model:["kk","ru","en"];Component.onCompleted:currentIndex=model.indexOf(win.s.language);Layout.alignment:Qt.AlignHCenter }
    Text { text:win.s.error;color:"#E6A099";visible:text.length>0;Layout.fillWidth:true;wrapMode:Text.Wrap }
    ActionButton { id:save;text:win.tr("continue");primary:true;Layout.alignment:Qt.AlignHCenter;onClicked:win.act("save_settings",{name:name.text,language:language.currentText}) }
    Item { Layout.fillHeight:true }
}
