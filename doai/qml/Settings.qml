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
        ComboBox { id:provider; model:["ollama","anthropic","demo"]; currentIndex:model.indexOf(win.s.provider) }
        TextField { id:model; text:win.s.model; placeholderText:win.tr("model"); Layout.fillWidth:true }
        TextField { id:endpoint; text:win.s.endpoint; placeholderText:win.tr("api_endpoint"); Layout.fillWidth:true }
        TextField { id:key; placeholderText:win.tr("api_key"); echoMode:TextInput.Password; Layout.fillWidth:true }
        TextArea { id:personality; text:win.s.personality; placeholderText:win.tr("personality"); wrapMode:TextEdit.Wrap; Layout.fillWidth:true }
        Text { text:win.tr("hook_status")+": "+win.s.hookStatus; color:win.muted; Layout.fillWidth:true }
        RowLayout { ActionButton { text:win.tr("install_hooks");onClicked:win.act("install_hooks") } ActionButton { text:win.tr("uninstall_hooks");onClicked:win.act("uninstall_hooks") } }
        Text { text:win.s.error; color:"#EEA39D"; visible:text.length>0; wrapMode:Text.Wrap; Layout.fillWidth:true }
        ActionButton { text:win.tr("save"); primary:true; onClicked: { win.act("save_settings",{name:name.text,language:language.currentText,island_theme:theme.currentText,mascot_accessory:accessory.currentText,screen_name:screen.currentText,always_show_pill:always.checked,reduce_motion:motion.checked,provider:provider.currentText,model:model.text,api_endpoint:endpoint.text,api_key:key.text,personality:personality.text});key.text="" } }
    }
}
