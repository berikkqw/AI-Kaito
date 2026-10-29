import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
ScrollView {
    id:root; clip:true; property var initial: win.s; Component.onCompleted: initial=win.s
    ColumnLayout { width:root.availableWidth; spacing:10
        Text { text:win.tr("island_onboarding_hint"); color:win.muted; wrapMode:Text.Wrap; Layout.fillWidth:true }
        RoundedField { id:name; text:root.initial.name; placeholderText:win.tr("name"); maximumLength:24; Layout.fillWidth:true }
        RowLayout {
            RoundedCombo { id:language; model:["kk","ru","en"]; currentIndex:model.indexOf(root.initial.language) }
            RoundedCombo { id:theme; model:["dark","light","system"]; currentIndex:model.indexOf(root.initial.theme) }
            RoundedCombo { visible:false;id:accessory; model:["none","tymaq","glasses","headphones"]; currentIndex:model.indexOf(root.initial.accessory) }
        }
        RoundedCombo { id:screen; Layout.fillWidth:true; model:root.initial.screens; currentIndex:Math.max(0,model.indexOf(root.initial.screen)) }
        RoundedField { visible:false;id:mascotColor;text:root.initial.mascotColor;placeholderText:win.tr("mascot_color");maximumLength:7;Layout.fillWidth:true }
        RoundedCombo { id:hotkey;model:["Ctrl+Alt+Space","Ctrl+Shift+Space","Alt+Space"];currentIndex:model.indexOf(root.initial.hotkey) }
        RoundedCheck { id:startup;text:win.tr("startup");checked:root.initial.startup }
        RoundedCheck { id:history;text:win.tr("save_history");checked:root.initial.saveHistory }
        RoundedCheck { id:always; text:win.tr("always_pill"); checked:root.initial.alwaysShow }
        RoundedCheck { id:motion; text:win.tr("reduce_motion"); checked:root.initial.reduceMotion }
        RoundedCheck { id:music; text:win.tr("enable_music");checked:root.initial.musicEnabled }
        RoundedCheck { id:clipboard; text:win.tr("enable_clipboard");checked:root.initial.clipboardEnabled }
        RoundedCheck { id:voice; text:win.tr("enable_voice");checked:root.initial.voiceEnabled }
        RoundedCheck { id:wake; text:"OK "+root.initial.name;checked:root.initial.wakeEnabled;enabled:voice.checked }
        RoundedCheck { id:dictation; text:win.tr("dictation");checked:root.initial.dictationEnabled;enabled:voice.checked }
        RoundedCombo { id:dictationKey;model:["Right Ctrl","Right Alt","F8","F9"];currentIndex:model.indexOf(root.initial.dictationKey);enabled:dictation.checked }
        RoundedCheck { id:speech; text:win.tr("speak_answers");checked:root.initial.speakAnswers }
        Text { text:win.tr("dictation_hint");color:win.muted;wrapMode:Text.Wrap;Layout.fillWidth:true }
        ActionButton { text:win.tr("notetaker");onClicked:win.act("notetaker") }
        ActionButton { text:win.tr("tab_agents");onClicked:win.act("agents") }
        ActionButton { text:win.tr("skins");onClicked:win.act("addons") }
        RoundedCombo { id:provider; model:["ollama","anthropic","demo"]; currentIndex:model.indexOf(root.initial.provider) }
        RoundedField { id:modelField; text:root.initial.model; placeholderText:win.tr("model"); Layout.fillWidth:true }
        RoundedField { id:localModel;visible:provider.currentText==="ollama";text:root.initial.localModel;placeholderText:win.tr("local_model");Layout.fillWidth:true }
        RoundedField { id:visionModel;visible:provider.currentText==="ollama";text:root.initial.visionModel;placeholderText:win.tr("vision_model");Layout.fillWidth:true }
        RoundedField { id:endpoint; text:root.initial.endpoint; placeholderText:win.tr("api_endpoint"); Layout.fillWidth:true }
        RoundedField { id:key; placeholderText:win.tr("api_key"); echoMode:TextInput.Password; Layout.fillWidth:true }
        TextArea { id:personality;color:win.ink;background:Rectangle { radius:18;color:win.surface;border.color:win.ink;border.width:0.5 } text:root.initial.personality; placeholderText:win.tr("personality"); wrapMode:TextEdit.Wrap; Layout.fillWidth:true }
        Text { text:win.tr("hook_status")+": "+win.s.hookStatus; color:win.muted; Layout.fillWidth:true }
        RoundedCheck { id:autoPeek;text:win.tr("auto_peek");checked:root.initial.hookAutoPeek }
        RowLayout { Text { text:win.tr("hook_timeout");color:win.muted } SpinBox { id:timeout;from:10;to:60;value:root.initial.hookTimeout } }
        RowLayout { ActionButton { text:win.tr("install_hooks");onClicked:win.act("install_hooks") } ActionButton { text:win.tr("uninstall_hooks");onClicked:win.act("uninstall_hooks") } }
        Text { text:win.s.error; color:win.ink; visible:text.length>0; wrapMode:Text.Wrap; Layout.fillWidth:true }
        RowLayout { ActionButton { text:win.tr("open_data");onClicked:win.act("open_data") } ActionButton { text:win.tr("check_updates");onClicked:win.act("check_updates") } ActionButton { text:win.tr("about");onClicked:win.act("about") } }
        ActionButton { text:win.tr("save"); primary:true; onClicked: { win.act("save_settings",{startup:startup.checked,save_history:history.checked,hotkey:hotkey.currentText,avatar_color:mascotColor.text,hook_timeout:timeout.value,hook_auto_peek:autoPeek.checked,local_model:localModel.text,local_vision_model:visionModel.text,name:name.text,language:language.currentText,island_theme:theme.currentText,mascot_accessory:accessory.currentText,screen_name:screen.currentText,always_show_pill:always.checked,reduce_motion:motion.checked,music_enabled:music.checked,clipboard_enabled:clipboard.checked,voice_enabled:voice.checked,wake_word_enabled:wake.checked,dictation_enabled:dictation.checked,dictation_key:dictationKey.currentText,speak_answers:speech.checked,provider:provider.currentText,model:modelField.text,api_endpoint:endpoint.text,api_key:key.text,personality:personality.text});key.text="" } }
    }
}
