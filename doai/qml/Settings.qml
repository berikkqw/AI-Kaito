import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import QtQuick.Dialogs
Item {
    id:root; objectName:"voiceSettings"; clip:true; property string section:"general";property bool providerEdited:false;property var initial: win.s; Component.onCompleted: initial=win.s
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

    component Toggle:ActionButton {
        checkable:true;primary:checked;implicitWidth:38;implicitHeight:29
        Accessible.role:Accessible.CheckBox
        Rectangle { anchors.right:parent.right;anchors.bottom:parent.bottom;anchors.margins:3;width:4;height:4;radius:2;color:parent.checked?win.positive:win.muted }
    }
    Rectangle { width:70;anchors.top:parent.top;anchors.bottom:parent.bottom;radius:12;color:win.raised }
    GridLayout { id:sections;objectName:"settingsSections";x:3;y:3;width:64;columns:2;rowSpacing:3;columnSpacing:4
        Repeater { model:[
            {key:"general",icon:"settings",label:win.tr("general_short")},
            {key:"appearance",icon:"spark",label:win.t("Көрініс","Оформление","Appearance")},
            {key:"voice",icon:"mic",label:win.tr("voice_short")},
            {key:"speaker",icon:"volume",label:win.t("Персонаж дауысы","Голос персонажа","Character voice")},
            {key:"ai",icon:"agents",label:win.tr("tab_agents")},
            {key:"account",icon:"key",label:win.t("API баптаулары","Настройки API","API settings")},
            {key:"advanced",icon:"screen",label:win.tr("advanced_short")},
            {key:"hooks",icon:"link",label:"Claude hooks"}]
            delegate:ActionButton { required property var modelData;objectName:"settingsSection_"+modelData.key;Layout.preferredWidth:30;Layout.preferredHeight:28;symbol:modelData.icon;text:modelData.label;primary:root.section===modelData.key;onClicked:root.section=modelData.key }
        }
    }
    Item { x:3;anchors.bottom:parent.bottom;width:64;height:29
        ActionButton { objectName:"settingsSave";symbol:"check";width:64;text:win.tr("save"); primary:true; onClicked: { win.act("save_settings",{glass_sheen:glassSheen.value,glass_blur:Math.round(glassBlur.value),glass_opacity:glassOpacity.value,panel_radius:cornerRadius.value,claude_terminal:claudeTerminal.checked,claude_model:claudeModel.currentText,startup:startup.checked,companion_enabled:companion.checked,startup_briefing:briefing.checked,save_history:history.checked,hotkey:hotkey.currentText,avatar_color:mascotColor.text,hook_timeout:timeout.value,hook_auto_peek:autoPeek.checked,local_model:localModel.text,local_vision_model:visionModel.text,name:name.text,language:win.s.language,island_theme:theme.values[theme.currentIndex],mascot_accessory:accessory.currentText,screen_name:screen.currentText,open_on_hover:hoverOpen.checked,always_show_pill:false,reduce_motion:motion.checked,clipboard_enabled:clipboard.checked,voice_enabled:voice.checked,speech_language:speechLanguage.codes[speechLanguage.currentIndex],microphone_device:microphone.currentIndex>=0?microphone.model[microphone.currentIndex].id:root.initial.microphoneDevice,wake_word_enabled:wake.checked,dictation_enabled:dictation.checked,dictation_key:dictationKey.currentText,speak_answers:speech.checked,provider:root.providerEdited?provider.currentText:undefined,model:modelField.text,api_endpoint:endpoint.text,api_key:key.text,personality:personality.text});key.text="" } }
    }
    ScrollView { id:settingsScroll;objectName:"settingsScroll";anchors.left:parent.left;anchors.leftMargin:79;anchors.right:parent.right;anchors.top:parent.top;anchors.bottom:parent.bottom;clip:true
        ScrollBar.horizontal.policy:ScrollBar.AlwaysOff
        ScrollBar.vertical:SlimScrollBar {}
        ColumnLayout { width:settingsScroll.availableWidth-6;spacing:0
ColumnLayout { objectName:"settingsPage_general";visible:root.section==="general";Layout.fillWidth:true;Layout.minimumWidth:0;spacing:4
ActionButton { Layout.fillWidth:true;iconOnly:false;symbol:"personal";text:win.t("Менің профилім","Мой профиль","My profile");onClicked:win.act("account") }
RowLayout { Layout.fillWidth:true;spacing:5
ActionButton { symbol:"person";text:win.tr("name");focusPolicy:Qt.NoFocus }
RoundedField { id:name; text:root.initial.name; placeholderText:win.tr("name"); maximumLength:24; Layout.fillWidth:true }
}
RowLayout { Layout.fillWidth:true;spacing:5
ActionButton { symbol:"language";text:win.tr("language");focusPolicy:Qt.NoFocus }
RoundedCombo { Layout.fillWidth:true;model:["Қазақша","English","Русский"];property var codes:["kk","en","ru"];currentIndex:codes.indexOf(win.s.language);onActivated:win.act("set_language",{language:codes[currentIndex]}) }
}
RowLayout { Layout.fillWidth:true;spacing:5
Toggle { symbol:"power"; id:startup;text:win.tr("startup");checked:root.initial.startup }
Toggle { symbol:"person"; id:companion;text:win.tr("companion_enabled");checked:root.initial.companionEnabled }
Toggle { symbol:"info"; id:briefing;text:win.tr("startup_briefing");checked:root.initial.startupBriefing }
Toggle { symbol:"action_history"; id:history;text:win.tr("save_history");checked:root.initial.saveHistory }
}
RowLayout { Layout.fillWidth:true;spacing:5
ActionButton { symbol:"info";text:win.tr("companion_briefing");onClicked:win.act("companion_briefing") }
ActionButton { text:win.tr("skins");onClicked:win.act("addons") }
}
}
ColumnLayout { objectName:"settingsPage_appearance";visible:root.section==="appearance";Layout.fillWidth:true;Layout.minimumWidth:0;spacing:4
RoundedCombo { id:theme;Layout.fillWidth:true;property var values:["dark","light","system","glass"];model:[win.tr("theme_dark"),win.tr("theme_light"),win.tr("theme_system"),"Liquid glass"];currentIndex:values.indexOf(root.initial.theme) }
RowLayout { Layout.fillWidth:true;spacing:5
ActionButton { symbol:"sun";text:win.t("Шыны реңкі","Плотность оттенка","Glass tint");focusPolicy:Qt.NoFocus }
SlimSlider { id:glassOpacity;Layout.fillWidth:true;Layout.preferredHeight:24;from:.08;to:1;value:typeof root.initial.glassOpacity==="number"?root.initial.glassOpacity:.82 }
}
RowLayout { Layout.fillWidth:true;spacing:5
ActionButton { symbol:"spark";text:win.t("Жарық шағылысы","Блики","Reflections");focusPolicy:Qt.NoFocus }
SlimSlider { id:glassSheen;objectName:"glassSheen";Layout.fillWidth:true;Layout.preferredHeight:24;from:0;to:1;value:typeof root.initial.glassSheen==="number"?root.initial.glassSheen:.65 }
}
RowLayout { Layout.fillWidth:true;spacing:5
ActionButton { symbol:"more";text:win.t("Бұлыңғырлық","Размытие","Blur");focusPolicy:Qt.NoFocus }
SlimSlider { id:glassBlur;objectName:"glassBlur";Layout.fillWidth:true;Layout.preferredHeight:24;from:0;to:2;stepSize:1;snapMode:Slider.SnapAlways;value:typeof root.initial.glassBlur==="number"?root.initial.glassBlur:2 }
}
RowLayout { Layout.fillWidth:true;spacing:5
ActionButton { symbol:"crop";text:win.t("Бұрыштар","Скругление","Corners");focusPolicy:Qt.NoFocus }
SlimSlider { id:cornerRadius;Layout.fillWidth:true;Layout.preferredHeight:24;from:8;to:24;stepSize:1;value:root.initial.panelRadius||16 }
}
}
ColumnLayout { objectName:"settingsPage_voice";visible:root.section==="voice";Layout.fillWidth:true;Layout.minimumWidth:0;spacing:4
RowLayout { Layout.fillWidth:true
            ActionButton { symbol:"language";text:win.tr("speech_language");focusPolicy:Qt.NoFocus }
            RoundedCombo { id:speechLanguage;property var codes:["kk","ru","en"];model:["Қазақша","Русский","English"];currentIndex:Math.max(0,codes.indexOf(root.initial.speechLanguage));Layout.fillWidth:true }
        }
RowLayout { Layout.fillWidth:true;spacing:5
RoundedCombo { id:microphone;Layout.fillWidth:true;model:win.s.microphoneDevices||[{id:"",label:"System default"}];textRole:"label";currentIndex:model.findIndex(function(d){return d.id===root.initial.microphoneDevice});displayText:currentIndex<0?win.t("Микрофон ажыратылған","Микрофон отключён","Microphone disconnected"):currentText }
ActionButton { symbol:"refresh";text:win.t("Микрофондарды жаңарту","Обновить микрофоны","Refresh microphones");onClicked:win.act("microphones_refresh") }
}
RowLayout { Layout.fillWidth:true;spacing:5
Toggle { symbol:"mic"; id:voice; text:win.tr("enable_voice");checked:root.initial.voiceEnabled }
Toggle { symbol:"person"; id:wake; text:win.tr("wake_by_name")+" · "+root.initial.name;checked:root.initial.wakeEnabled;enabled:voice.checked }
Toggle { symbol:"notes"; id:dictation; text:win.tr("dictation");checked:root.initial.dictationEnabled;enabled:voice.checked }
Toggle { symbol:"volume"; id:speech; text:win.tr("speak_answers");checked:win.s.speakAnswers }
Toggle { symbol:"stop"; text:win.tr("voice_barge_enabled");checked:win.s.bargeInEnabled;onClicked:win.act("barge_toggle",{enabled:checked}) }
}
RowLayout { Layout.fillWidth:true;spacing:5
RoundedCombo { id:dictationKey;model:["Right Ctrl","Right Alt","F8","F9"];currentIndex:model.indexOf(root.initial.dictationKey);enabled:dictation.checked }
ActionButton { text:win.tr("notetaker");onClicked:win.act("notetaker") }
}
}
ColumnLayout { objectName:"settingsPage_speaker";visible:root.section==="speaker";Layout.fillWidth:true;Layout.minimumWidth:0;spacing:4
RoundedCombo { Layout.fillWidth:true;model:win.s.skinOptions||[];textRole:"label";currentIndex:Math.max(0,(win.s.skinOptions||[]).findIndex(function(r){return r.id===root.voiceSkin}));onActivated:win.act("skin",{skin:model[currentIndex].id}) }
RowLayout { Layout.fillWidth:true
            RoundedCombo { property var modes:["inherit","system","natural","clone"];model:[win.t("Жалпы дауыс","Общий голос","Default voice"),win.tr("voice_system"),win.tr("voice_natural"),win.tr("voice_cloned")];currentIndex:modes.indexOf(root.characterVoice.mode);enabled:!win.s.cloneBusy;onActivated:{if(currentIndex===2&&!win.s.naturalConsent){onlineConsent.open()}else win.act("character_voice",{skin:root.voiceSkin,mode:modes[currentIndex]})} Layout.fillWidth:true }
            RoundedCombo { enabled:root.characterVoice.mode==="system"||root.characterVoice.mode==="natural";model:[win.t("Ер","Мужской","Male"),win.t("Әйел","Женский","Female")];currentIndex:root.characterVoice.gender==="female"?1:0;onActivated:win.act("character_voice",{skin:root.voiceSkin,gender:currentIndex===1?"female":"male"});Layout.preferredWidth:65;Layout.minimumWidth:0 }
            ActionButton { symbol:"folder";text:win.tr("voice_choose_sample");enabled:!win.s.voiceImporting;onClicked:referenceFile.open() }
            ActionButton { symbol:win.s.cloneBusy?"stop":"play";text:win.tr(win.s.cloneBusy?"stop":"voice_test");enabled:!win.s.voiceImporting;onClicked:win.act(win.s.cloneBusy?"voice_stop":"voice_preview") }
        }
RowLayout { Layout.fillWidth:true;spacing:5
ActionButton { symbol:"info";text:root.characterVoice.name||win.t("Дауыс осы персонажға сақталады. Өз аудио үлгіңізді папка батырмасымен қосыңыз. Жүйелік ер/әйел дауысы Windows-та орнатылған дауыстарға тәуелді.","Голос сохраняется для этого персонажа. Добавьте свой образец кнопкой папки. Системные мужские/женские голоса зависят от установленных в Windows.","Voice is saved for this character. Add your sample with the folder button. System male/female voices depend on installed Windows voices.");focusPolicy:Qt.NoFocus }
ActionButton { symbol:"shield";text:win.tr(root.characterVoice.mode==="natural"?"voice_natural_consent":"voice_clone_hint");focusPolicy:Qt.NoFocus }
}
Text { text:win.s.voiceImporting?win.tr("working"):root.characterVoice.mode==="clone"&&!win.s.cloneReady?win.tr("voice_clone_missing"):win.s.voiceStatus?win.tr(win.s.voiceStatus):"";color:win.ink;font.pixelSize:12;elide:Text.ElideRight;maximumLineCount:1;Layout.fillWidth:true }
}
ColumnLayout { objectName:"settingsPage_ai";visible:root.section==="ai";Layout.fillWidth:true;Layout.minimumWidth:0;spacing:4
RowLayout { Layout.fillWidth:true;spacing:5
Toggle { symbol:"claude"; id:claudeTerminal;text:win.t("Claude · терминалда орындау","Claude · выполнять в терминале","Claude · execute in terminal");checked:root.initial.claudeTerminal===true }
RoundedCombo { id:claudeModel;model:["sonnet","opus","haiku"];currentIndex:Math.max(0,model.indexOf(root.initial.claudeModel)) }
}
RoundedCombo { id:provider;onActivated:root.providerEdited=true; model:["claude_cli","anthropic","demo"]; currentIndex:model.indexOf(root.initial.provider) }
ActionButton { text:win.tr("tab_agents");onClicked:win.act("agents") }
TextArea { id:personality;color:win.ink;padding:7;placeholderTextColor:win.muted;background:Rectangle { radius:16;color:win.raised;border.color:parent.activeFocus?win.muted:win.line;border.width:1 } text:root.initial.personality; placeholderText:win.tr("personality"); wrapMode:TextEdit.Wrap; Layout.fillWidth:true;Layout.preferredHeight:50 }
}
ColumnLayout { objectName:"settingsPage_account";visible:root.section==="account";Layout.fillWidth:true;Layout.minimumWidth:0;spacing:4
RowLayout { Layout.fillWidth:true;spacing:5
ActionButton { symbol:"agents";text:win.tr("model");focusPolicy:Qt.NoFocus }
RoundedField { id:modelField; text:root.initial.model; placeholderText:win.tr("model"); Layout.fillWidth:true }
}
RowLayout { Layout.fillWidth:true;spacing:5
ActionButton { symbol:"link";text:win.tr("api_endpoint");focusPolicy:Qt.NoFocus }
RoundedField { id:endpoint; text:root.initial.endpoint; placeholderText:win.tr("api_endpoint"); Layout.fillWidth:true }
}
RowLayout { Layout.fillWidth:true;spacing:5
ActionButton { symbol:"key";text:win.tr("api_key");focusPolicy:Qt.NoFocus }
RoundedField { id:key; placeholderText:win.tr("api_key"); echoMode:TextInput.Password; Layout.fillWidth:true }
}
}
ColumnLayout { objectName:"settingsPage_advanced";visible:root.section==="advanced";Layout.fillWidth:true;Layout.minimumWidth:0;spacing:4
RowLayout { Layout.fillWidth:true;spacing:5
ActionButton { symbol:"screen";text:win.tr("screen");focusPolicy:Qt.NoFocus }
RoundedCombo { id:screen; Layout.fillWidth:true; model:root.initial.screens; currentIndex:Math.max(0,model.indexOf(root.initial.screen)) }
}
RowLayout { Layout.fillWidth:true;spacing:5
ActionButton { symbol:"key";text:win.tr("hotkey");focusPolicy:Qt.NoFocus }
RoundedCombo { id:hotkey;model:["Ctrl+Alt+Space","Ctrl+Shift+Space","Alt+Space"];currentIndex:model.indexOf(root.initial.hotkey) }
}
RowLayout { objectName:"settingsBehaviorIcons";Layout.fillWidth:true;Layout.topMargin:4;spacing:8
Toggle { Layout.preferredWidth:36;Layout.preferredHeight:32;symbol:"up"; id:hoverOpen;text:win.tr("open_on_hover");checked:root.initial.openOnHover }
Toggle { Layout.preferredWidth:36;Layout.preferredHeight:32;symbol:"moon"; id:motion; text:win.tr("reduce_motion"); checked:root.initial.reduceMotion }
Toggle { Layout.preferredWidth:36;Layout.preferredHeight:32;symbol:"clipboard"; id:clipboard; text:win.tr("enable_clipboard");checked:root.initial.clipboardEnabled }
Toggle { Layout.preferredWidth:36;Layout.preferredHeight:32;symbol:win.s.screenMonitor.enabled?"stop":"screen";text:win.t("Экран контексті","Контекст экрана","Screen context");checkable:false;checked:win.s.screenMonitor.enabled;onClicked:win.s.screenMonitor.enabled?win.act("screen_monitor_stop"):screenConsent.open() }
Item { Layout.fillWidth:true }
}
Rectangle { Layout.fillWidth:true;Layout.preferredHeight:1;Layout.topMargin:7;Layout.bottomMargin:3;color:win.line }
RowLayout { objectName:"settingsUtilityIcons";Layout.fillWidth:true;spacing:8
ActionButton { Layout.preferredWidth:36;Layout.preferredHeight:32;symbol:"folder";text:win.tr("open_data");onClicked:win.act("open_data") }
ActionButton { Layout.preferredWidth:36;Layout.preferredHeight:32;symbol:"refresh";text:win.tr("check_updates");onClicked:win.act("check_updates") }
ActionButton { Layout.preferredWidth:36;Layout.preferredHeight:32;symbol:"info";text:win.tr("about");onClicked:win.act("about") }
Item { Layout.fillWidth:true }
}
}
ColumnLayout { objectName:"settingsPage_hooks";visible:root.section==="hooks";Layout.fillWidth:true;Layout.minimumWidth:0;spacing:4
RowLayout { Layout.fillWidth:true;spacing:5
Toggle { symbol:"up"; id:autoPeek;text:win.tr("auto_peek");checked:root.initial.hookAutoPeek }
RoundedSpinBox { id:timeout;from:10;to:60;value:root.initial.hookTimeout;Accessible.name:win.tr("hook_timeout") }
ActionButton { symbol:"timer";text:win.tr("hook_timeout");focusPolicy:Qt.NoFocus }
}
RowLayout { ActionButton { text:win.tr("install_hooks");onClicked:win.act("install_hooks") } ActionButton { text:win.tr("uninstall_hooks");onClicked:win.act("uninstall_hooks") } }
ActionButton { symbol:"info";text:win.tr("hook_status")+": "+win.s.hookStatus;focusPolicy:Qt.NoFocus }
}
Text { text:win.s.error;visible:!!text;color:win.negative;wrapMode:Text.Wrap;Layout.fillWidth:true }
}
}

    RoundedCombo { visible:false;id:accessory;model:["none","tymaq","glasses","headphones"];currentIndex:model.indexOf(root.initial.accessory) }
    RoundedField { visible:false;id:mascotColor;text:root.initial.mascotColor }
    RoundedField { visible:false;id:localModel;text:root.initial.localModel }
    RoundedField { visible:false;id:visionModel;text:root.initial.visionModel }
}


