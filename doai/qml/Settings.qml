import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
ScrollView {
    id:root; clip:true
    ColumnLayout { width:root.availableWidth; spacing:10
        Text { text:win.tr("onboarding_hint"); color:win.muted; wrapMode:Text.Wrap; Layout.fillWidth:true }
        TextField { id:name; text:win.s.name; placeholderText:win.tr("name"); maximumLength:24; Layout.fillWidth:true }
        RowLayout {
            ComboBox { id:language; model:["kk","ru","en"]; currentIndex:model.indexOf(win.s.language) }
            ComboBox { id:theme; model:["dark","light","system"]; currentIndex:model.indexOf(win.s.theme) }
            ComboBox { id:accessory; model:["none","tymaq","glasses","headphones"]; currentIndex:model.indexOf(win.s.accessory) }
        }
        ComboBox { id:screen; Layout.fillWidth:true; model:win.s.screens; currentIndex:Math.max(0,model.indexOf(win.s.screen)) }
        CheckBox { id:always; text:win.tr("always_pill"); checked:win.s.alwaysShow }
        CheckBox { id:motion; text:win.tr("reduce_motion"); checked:win.s.reduceMotion }
        Text { text:win.s.error; color:"#EEA39D"; visible:text.length>0; wrapMode:Text.Wrap; Layout.fillWidth:true }
        ActionButton { text:win.tr("save"); primary:true; onClicked:win.act("save_settings",{name:name.text,language:language.currentText,island_theme:theme.currentText,mascot_accessory:accessory.currentText,screen_name:screen.currentText,always_show_pill:always.checked,reduce_motion:motion.checked}) }
    }
}
