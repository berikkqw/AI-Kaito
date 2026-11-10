import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import QtQuick.Dialogs
Item {
    id:root; objectName:"voiceSettings"; clip:true; property string section:"general";property var initial: win.s; Component.onCompleted: initial=win.s
    readonly property string voiceSkin:win.s.skin
    readonly property var characterVoice:(win.s.characterVoices||{})[voiceSkin]||({mode:"inherit",gender:"male",name:""})
    onSectionChanged:Qt.callLater(function(){if(settingsScroll.contentItem)settingsScroll.contentItem.contentY=0})
    FileDialog { id:referenceFile;fileMode:FileDialog.OpenFile;nameFilters:["Audio (*.wav *.mp3 *.flac *.ogg *.m4a *.aac)"];onVisibleChanged:win.dialogOpen=visible;onAccepted:win.act("voice_reference",{url:selectedFile.toString(),skin:root.voiceSkin}) }
    Dialog { id:onlineConsent;modal:true;title:win.tr("voice_natural");width:Math.min(420,win.width-30);x:(root.width-width)/2;y:Math.max(-30,(root.height-height)/2);padding:14
        onVisibleChanged:win.dialogOpen=visible
        background:Rectangle { radius:22;color:win.raised;border.color:win.tint(win.accent,0.3) }
        header:Label { text:onlineConsent.title;color:win.ink;font.pixelSize:14;font.weight:Font.DemiBold;leftPadding:14;rightPadding:14;topPadding:15;bottomPadding:2;wrapMode:Text.Wrap }
        contentItem:Text { text:win.tr("voice_natural_consent");wrapMode:Text.Wrap;color:win.ink;font.pixelSize:12;lineHeight:1.15 }
        footer:Item { implicitHeight:47
            RowLayout { anchors.right:parent.right;anchors.rightMargin:14;anchors.top:parent.top;spacing:7
                ActionButton { iconOnly:false;symbol:"close";text:win.tr("cancel");onClicked:onlineConsent.reject() }
                ActionButton { iconOnly:false;symbol:"check";text:win.tr("allow");primary:true;onClicked:onlineConsent.accept() }
            }
        }
        onAccepted:win.act("character_voice",{skin:root.voiceSkin,mode:"natural",consent:true})
    }
    Dialog { id:screenConsent;modal:true;title:win.t("Экран контексті","Контекст экрана","Screen context");width:Math.min(420,win.width-30);x:(root.width-width)/2;y:Math.max(-30,(root.height-height)/2);padding:14
        onVisibleChanged:win.dialogOpen=visible
        background:Rectangle { radius:22;color:win.raised;border.color:win.tint(win.sectionColor("screen_help"),0.35) }
        header:Label { text:screenConsent.title;color:win.ink;font.pixelSize:14;font.weight:Font.DemiBold;leftPadding:14;rightPadding:14;topPadding:15;bottomPadding:2;wrapMode:Text.Wrap }
        contentItem:Text { text:win.t("Экран суреті әр 3 секунд сайын жаңарып, тек жедел жадта сақталады. Сұраған кезде жергілікті vision моделі талдайды. Бұлтқа жіберілмейді, әрекеттер автоматты орындалмайды. Өшіргенше, келесі іске қосылғанда да жұмыс істейді. Панельдегі түсті нүктеден тоқтата аласыз.","Снимок обновляется каждые 3 секунды и хранится только в оперативной памяти. Локальная vision-модель анализирует его по вашему вопросу. Без отправки в облако и автоматических действий. Настройка действует и после перезапуска, пока вы её не выключите. Остановить можно через цветной индикатор на панели.","The screen refreshes every 3 seconds in memory only. A local vision model analyzes it when you ask. No cloud upload or automatic actions. This stays enabled after restarting until you turn it off. Use the colored panel indicator to stop.");wrapMode:Text.Wrap;color:win.ink;font.pixelSize:12;lineHeight:1.15 }
        footer:Item { implicitHeight:47
            RowLayout { anchors.right:parent.right;anchors.rightMargin:14;anchors.top:parent.top;spacing:7
                ActionButton { iconOnly:false;symbol:"close";text:win.tr("cancel");onClicked:screenConsent.reject() }
                ActionButton { iconOnly:false;symbol:"check";text:win.tr("allow");accent:win.sectionColor("screen_help");primary:true;onClicked:screenConsent.accept() }
            }
        }
        onAccepted:win.act("screen_monitor_toggle",{enabled:true,consent:true})
    }
        RowLayout { id:sections;anchors.top:parent.top;anchors.left:parent.left;anchors.right:parent.right;height:32;spacing:5
            ActionButton { symbol:"settings";iconOnly:false;text:win.tr("general_short");primary:root.section==="general";onClicked:root.section="general" }
            ActionButton { symbol:"mic";iconOnly:false;text:win.tr("voice_short");primary:root.section==="voice";onClicked:root.section="voice" }
            ActionButton { symbol:"agents";iconOnly:false;text:win.tr("tab_agents");primary:root.section==="ai";onClicked:root.section="ai" }
            ActionButton { symbol:"more";text:win.tr("advanced_short");primary:root.section==="advanced";onClicked:root.section="advanced" }
        ActionButton { iconOnly:false;text:win.tr("save"); primary:true; onClicked: { win.act("save_settings",{startup:startup.checked,companion_enabled:companion.checked,startup_briefing:briefing.checked,save_history:history.checked,hotkey:hotkey.currentText,avatar_color:mascotColor.text,hook_timeout:timeout.value,hook_auto_peek:autoPeek.checked,local_model:localModel.text,local_vision_model:visionModel.text,name:name.text,language:win.s.language,island_theme:theme.values[theme.currentIndex],mascot_accessory:accessory.currentText,screen_name:screen.currentText,open_on_hover:hoverOpen.checked,always_show_pill:false,reduce_motion:motion.checked,clipboard_enabled:clipboard.checked,voice_enabled:voice.checked,speech_language:speechLanguage.codes[speechLanguage.currentIndex],microphone_device:microphone.currentIndex>=0?microphone.model[microphone.currentIndex].id:root.initial.microphoneDevice,wake_word_enabled:wake.checked,dictation_enabled:dictation.checked,dictation_key:dictationKey.currentText,speak_answers:speech.checked,provider:root.section==="ai"?provider.currentText:undefined,model:modelField.text,api_endpoint:endpoint.text,api_key:key.text,personality:personality.text});key.text="" } }
        }
    ScrollView {
        id:settingsScroll;anchors.top:sections.bottom;anchors.topMargin:8;anchors.left:parent.left;anchors.right:parent.right;anchors.bottom:parent.bottom;clip:true
        ScrollBar.horizontal.policy:ScrollBar.AlwaysOff
        ScrollBar.vertical:ScrollBar { policy:ScrollBar.AsNeeded;active:true;minimumSize:0.12
            contentItem:Rectangle { implicitWidth:3;radius:1.5;color:win.muted;opacity:0.65 }
        }
    ColumnLayout { width:settingsScroll.availableWidth-7; spacing:9
        RoundedField { visible:root.section==="general"||root.section==="voice";id:name; text:root.initial.name; placeholderText:win.tr("name"); maximumLength:24; Layout.fillWidth:true }
        RowLayout { visible:root.section==="general"
            RoundedCombo { id:language;model:["Қазақша","English","Русский"];property var codes:["kk","en","ru"];currentIndex:codes.indexOf(win.s.language);onActivated:win.act("set_language",{language:codes[currentIndex]}) }
            RoundedCombo { id:theme;property var values:["dark","light","system"];model:[win.tr("theme_dark"),win.tr("theme_light"),win.tr("theme_system")];currentIndex:values.indexOf(root.initial.theme) }
            RoundedCombo { visible:false;id:accessory; model:["none","tymaq","glasses","headphones"]; currentIndex:model.indexOf(root.initial.accessory) }
        }
        RoundedCombo { visible:root.section==="advanced";id:screen; Layout.fillWidth:true; model:root.initial.screens; currentIndex:Math.max(0,model.indexOf(root.initial.screen)) }
        RoundedField { visible:false;id:mascotColor;text:root.initial.mascotColor;placeholderText:win.tr("mascot_color");maximumLength:7;Layout.fillWidth:true }
        RoundedCombo { visible:root.section==="advanced";id:hotkey;model:["Ctrl+Alt+Space","Ctrl+Shift+Space","Alt+Space"];currentIndex:model.indexOf(root.initial.hotkey) }
        RoundedCheck { visible:root.section==="general";id:startup;text:win.tr("startup");checked:root.initial.startup }
        RoundedCheck { visible:root.section==="general";id:companion;text:win.tr("companion_enabled");checked:root.initial.companionEnabled }
        RoundedCheck { visible:root.section==="general";id:briefing;text:win.tr("startup_briefing");checked:root.initial.startupBriefing }
        ActionButton { visible:root.section==="general";symbol:"info";iconOnly:false;text:win.tr("companion_briefing");onClicked:win.act("companion_briefing") }
        RoundedCheck { visible:root.section==="general";id:history;text:win.tr("save_history");checked:root.initial.saveHistory }
        RoundedCheck { visible:root.section==="general";id:hoverOpen;text:win.tr("open_on_hover");checked:root.initial.openOnHover }
        RoundedCheck { visible:root.section==="general";id:motion; text:win.tr("reduce_motion"); checked:root.initial.reduceMotion }
        Rectangle { visible:root.section==="general";Layout.fillWidth:true;implicitHeight:monitorBody.implicitHeight+24;radius:18;color:win.tint("#28c8b2",0.08);border.color:win.tint("#28c8b2",0.25)
            ColumnLayout { id:monitorBody;anchors.fill:parent;anchors.margins:12;spacing:7
                RowLayout { Layout.fillWidth:true
                    Rectangle { width:7;height:7;radius:3.5;color:win.s.screenMonitor.enabled?(win.s.screenMonitor.error?"#ec6b73":"#28c8b2"):win.muted }
                    Text { text:win.t("Экран контексті","Контекст экрана","Screen context");color:win.ink;font.pixelSize:13;font.weight:Font.DemiBold;Layout.fillWidth:true }
                    ActionButton { symbol:win.s.screenMonitor.enabled?"stop":"screen";text:win.s.screenMonitor.enabled?win.tr("stop"):win.t("Қосу","Включить","Enable");accent:"#28c8b2";tinted:true;onClicked:win.s.screenMonitor.enabled?win.act("screen_monitor_stop"):screenConsent.open() }
                }
                Text { text:win.t("Әр 3 секундта жаңарады · сұрақ қойғанда жергілікті талдау","Обновление раз в 3 секунды · локальный анализ по запросу","Refreshes every 3 seconds · local analysis when you ask");color:win.muted;font.pixelSize:11;wrapMode:Text.Wrap;Layout.fillWidth:true }
            }
        }
        RoundedCheck { visible:root.section==="advanced";id:clipboard; text:win.tr("enable_clipboard");checked:root.initial.clipboardEnabled }
        RowLayout { visible:root.section==="voice";Layout.fillWidth:true
            Text { text:win.tr("speech_language");color:win.ink;font.pixelSize:12 }
            RoundedCombo { id:speechLanguage;property var codes:["kk","ru","en"];model:["Қазақша","Русский","English"];currentIndex:Math.max(0,codes.indexOf(root.initial.speechLanguage));Layout.fillWidth:true }
        }
        Text { visible:root.section==="voice";text:win.t("Тыңдау мен жауап тілі осы таңдауға бекітіледі. Өзгерткен соң сақтаңыз.","Распознавание и ответы закреплены за выбранным языком. После изменения нажмите «Сохранить».","Listening and replies use only this language. Save after changing it.");color:win.muted;font.pixelSize:11;wrapMode:Text.Wrap;Layout.fillWidth:true }
        ActionButton { visible:root.section==="voice";symbol:"refresh";text:win.t("Микрофондарды жаңарту","Обновить микрофоны","Refresh microphones");onClicked:win.act("microphones_refresh") }
        Text { visible:root.section==="voice";text:win.t("Микрофон","Микрофон","Microphone");color:win.ink;font.pixelSize:12 }
        RoundedCombo { id:microphone;visible:root.section==="voice";Layout.fillWidth:true;model:win.s.microphoneDevices||[{id:"",label:"System default"}];textRole:"label";currentIndex:model.findIndex(function(d){return d.id===root.initial.microphoneDevice});displayText:currentIndex<0?win.t("Микрофон ажыратылған","Микрофон отключён","Microphone disconnected"):currentText }
        RoundedCheck { visible:root.section==="voice";id:speech; text:win.tr("speak_answers");checked:win.s.speakAnswers }
        Text { visible:root.section==="voice";Layout.fillWidth:true;text:win.t("Персонаждың дауысы","Голос персонажа","Character voice")+" · "+root.voiceSkin;color:win.ink;font.pixelSize:12 }
        RoundedCombo { visible:root.section==="voice";Layout.fillWidth:true;model:win.s.skinOptions||[];textRole:"label";currentIndex:Math.max(0,(win.s.skinOptions||[]).findIndex(function(r){return r.id===root.voiceSkin}));onActivated:win.act("skin",{skin:model[currentIndex].id}) }
        RowLayout { visible:root.section==="voice";Layout.fillWidth:true
            RoundedCombo { property var modes:["inherit","system","natural","clone"];model:[win.t("Жалпы дауыс","Общий голос","Default voice"),win.tr("voice_system"),win.tr("voice_natural"),win.tr("voice_cloned")];currentIndex:modes.indexOf(root.characterVoice.mode);enabled:!win.s.cloneBusy;onActivated:{if(currentIndex===2&&!win.s.naturalConsent){onlineConsent.open()}else win.act("character_voice",{skin:root.voiceSkin,mode:modes[currentIndex]})} Layout.fillWidth:true }
            RoundedCombo { enabled:root.characterVoice.mode==="system"||root.characterVoice.mode==="natural";model:[win.t("Ер","Мужской","Male"),win.t("Әйел","Женский","Female")];currentIndex:root.characterVoice.gender==="female"?1:0;onActivated:win.act("character_voice",{skin:root.voiceSkin,gender:currentIndex===1?"female":"male"});Layout.preferredWidth:100 }
            ActionButton { symbol:"folder";text:win.tr("voice_choose_sample");enabled:!win.s.voiceImporting;onClicked:referenceFile.open() }
            ActionButton { symbol:win.s.cloneBusy?"stop":"play";text:win.tr(win.s.cloneBusy?"stop":"voice_test");enabled:!win.s.voiceImporting;onClicked:win.act(win.s.cloneBusy?"voice_stop":"voice_preview") }
        }
        Text { visible:root.section==="voice";Layout.fillWidth:true;wrapMode:Text.Wrap;color:win.muted;font.pixelSize:11;text:root.characterVoice.name||win.t("Дауыс осы персонажға сақталады. Өз аудио үлгіңізді папка батырмасымен қосыңыз. Жүйелік ер/әйел дауысы Windows-та орнатылған дауыстарға тәуелді.","Голос сохраняется для этого персонажа. Добавьте свой образец кнопкой папки. Системные мужские/женские голоса зависят от установленных в Windows.","Voice is saved for this character. Add your sample with the folder button. System male/female voices depend on installed Windows voices.") }
        Text { visible:root.section==="voice";text:win.tr(root.characterVoice.mode==="natural"?"voice_natural_consent":"voice_clone_hint");color:win.muted;font.pixelSize:12;wrapMode:Text.Wrap;Layout.fillWidth:true }
        Text { visible:root.section==="voice";text:win.s.voiceImporting?win.tr("working"):root.characterVoice.mode==="clone"&&!win.s.cloneReady?win.tr("voice_clone_missing"):win.s.voiceStatus?win.tr(win.s.voiceStatus):"";color:win.ink;font.pixelSize:12;wrapMode:Text.Wrap;Layout.fillWidth:true }
        RoundedCheck { visible:root.section==="voice";id:voice; text:win.tr("enable_voice");checked:root.initial.voiceEnabled }
        RoundedCheck { visible:root.section==="voice";text:win.tr("voice_barge_enabled");checked:win.s.bargeInEnabled;onClicked:win.act("barge_toggle",{enabled:checked}) }
        Text { visible:root.section==="voice";text:win.tr("wake_commands_hint");color:win.muted;font.pixelSize:12;wrapMode:Text.Wrap;Layout.fillWidth:true }
        RoundedCheck { visible:root.section==="voice";id:wake; text:win.tr("wake_by_name")+" · "+root.initial.name;checked:root.initial.wakeEnabled;enabled:voice.checked }
        RoundedCheck { visible:root.section==="voice";id:dictation; text:win.tr("dictation");checked:root.initial.dictationEnabled;enabled:voice.checked }
        RoundedCombo { visible:root.section==="voice";id:dictationKey;model:["Right Ctrl","Right Alt","F8","F9"];currentIndex:model.indexOf(root.initial.dictationKey);enabled:dictation.checked }
        ActionButton { visible:root.section==="voice";text:win.tr("notetaker");onClicked:win.act("notetaker") }
        ActionButton { visible:root.section==="ai";text:win.tr("tab_agents");onClicked:win.act("agents") }
        ActionButton { visible:root.section==="general";text:win.tr("skins");onClicked:win.act("addons") }
        RoundedCombo { visible:root.section==="ai";id:provider; model:["ollama","anthropic","demo"]; currentIndex:model.indexOf(root.initial.provider) }
        RoundedField { visible:root.section==="ai";id:modelField; text:root.initial.model; placeholderText:win.tr("model"); Layout.fillWidth:true }
        RoundedField { id:localModel;visible:root.section==="ai"&&provider.currentText==="ollama";text:root.initial.localModel;placeholderText:win.tr("local_model");Layout.fillWidth:true }
        RoundedField { id:visionModel;visible:root.section==="ai"&&provider.currentText==="ollama";text:root.initial.visionModel;placeholderText:win.tr("vision_model");Layout.fillWidth:true }
        RoundedField { visible:root.section==="ai";id:endpoint; text:root.initial.endpoint; placeholderText:win.tr("api_endpoint"); Layout.fillWidth:true }
        RoundedField { visible:root.section==="ai";id:key; placeholderText:win.tr("api_key"); echoMode:TextInput.Password; Layout.fillWidth:true }
        TextArea { visible:root.section==="ai";id:personality;color:win.ink;padding:12;placeholderTextColor:win.muted;background:Rectangle { radius:16;color:win.raised;border.color:parent.activeFocus?win.muted:win.line;border.width:1 } text:root.initial.personality; placeholderText:win.tr("personality"); wrapMode:TextEdit.Wrap; Layout.fillWidth:true }
        Text { visible:root.section==="advanced";text:win.tr("hook_status")+": "+win.s.hookStatus; color:win.muted; Layout.fillWidth:true }
        RoundedCheck { visible:root.section==="advanced";id:autoPeek;text:win.tr("auto_peek");checked:root.initial.hookAutoPeek }
        RowLayout { visible:root.section==="advanced";Text { text:win.tr("hook_timeout");color:win.muted } RoundedSpinBox { id:timeout;from:10;to:60;value:root.initial.hookTimeout } }
        RowLayout { visible:root.section==="advanced";ActionButton { iconOnly:false;text:win.tr("install_hooks");onClicked:win.act("install_hooks") } ActionButton { iconOnly:false;text:win.tr("uninstall_hooks");onClicked:win.act("uninstall_hooks") } }
        Text { text:win.s.error; color:win.ink; visible:text.length>0; wrapMode:Text.Wrap; Layout.fillWidth:true }
        RowLayout { visible:root.section==="advanced";ActionButton { iconOnly:false;text:win.tr("open_data");onClicked:win.act("open_data") } ActionButton { iconOnly:false;text:win.tr("check_updates");onClicked:win.act("check_updates") } ActionButton { iconOnly:false;text:win.tr("about");onClicked:win.act("about") } }
    }
    }
}
