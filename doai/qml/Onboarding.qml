import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
ScrollView {
    id:root;clip:true
    ColumnLayout { width:root.availableWidth;spacing:6
        RoundedField { id:name;placeholderText:win.tr("name");maximumLength:24;Layout.fillWidth:true;onAccepted:save.clicked() }
        RoundedCombo { id:language;model:["Қазақша","English","Русский"];property var codes:["kk","en","ru"];currentIndex:codes.indexOf(win.s.language);Layout.fillWidth:true }
        Text { text:win.s.error;color:win.ink;visible:text.length>0;Layout.fillWidth:true;wrapMode:Text.Wrap }
        ActionButton { id:save;symbol:"check";iconOnly:false;text:win.tr("continue");primary:true;onClicked:win.act("save_settings",{name:name.text,language:language.codes[language.currentIndex]}) }
    }
}
