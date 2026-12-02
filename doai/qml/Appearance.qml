import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import QtQuick.Window

ColumnLayout {
    id: appearance
    spacing: 8
    readonly property var emotions: [
        {id:"shy", path:"M8 8 Q9 7 10 8 M14 8 Q15 7 16 8 M9 14 Q12 17 15 14 M4 12 L5 14 M7 12 L8 14 M16 12 L17 14 M19 12 L20 14", kk:"Ұялу", ru:"Смущение", en:"Shy"},
        {id:"surprised", path:"M5 6 Q8 3 10 5 M14 5 Q17 3 19 6 M8 9 V11 M16 9 V11 M12 14 A3 3 0 1 0 12 20 A3 3 0 1 0 12 14", kk:"Таңғалу", ru:"Удивление", en:"Surprised"},
        {id:"happy", path:"M4 9 Q7 3 10 9 M14 9 Q17 3 20 9 M6 13 Q12 23 18 13 Q12 16 6 13 Z", kk:"Қуану", ru:"Радость", en:"Happy"},
        {id:"offended", path:"M4 5 L10 8 M14 8 L20 5 M8 10 V12 M16 10 V12 M7 19 Q12 14 17 19", kk:"Ренжу", ru:"Злость", en:"Angry"},
        {id:"thinking", path:"M9 4 Q5 4 5 8 Q2 12 6 14 Q7 18 12 16 Q18 19 20 14 Q24 10 20 7 Q19 2 14 4 Q11 1 9 4 Z M5 20 H6 M2 23 H3", kk:"Ойлану", ru:"Думает", en:"Thinking"},
        {id:"sleepy", path:"M18 16 A8 8 0 1 1 9 3 Q6 16 18 16 M15 3 H21 L16 9 H22", kk:"Ұйқы", ru:"Сон", en:"Sleepy"},
        {id:"special", path:"M12 2 Q14 10 22 12 Q14 14 12 22 Q10 14 2 12 Q10 10 12 2 Z", kk:"Қабілет", ru:"Особенность", en:"Signature"}
    ]

    RowLayout {
        Layout.fillWidth: true
        spacing: 3
        ActionButton { symbol:"back"; text:win.tr("addons"); onClicked:win.act("addons") }
        Text {
            Layout.fillWidth: true
            Layout.minimumWidth: 0
            text: win.t("Кейіпкерлер", "Персонажи", "Characters")
            color: win.ink
            font.pixelSize: 15
            font.weight: Font.DemiBold
            elide: Text.ElideRight
        }
        ActionButton { objectName:"companionFocus"; symbol:"shield"; text:win.t("Назар режимі","Не беспокоить","Focus mode"); primary:win.s.companionFocus===true; onClicked:win.act("companion_focus",{enabled:!win.s.companionFocus}) }
        ActionButton { objectName:"companionSleep"; symbol:"moon"; text:win.t("Автоматты ұйқы","Автоматический сон","Automatic sleep"); primary:win.s.companionSleep!==false; onClicked:win.act("companion_sleep",{enabled:!win.s.companionSleep}) }
        ActionButton { symbol:"personal"; text:win.t("Жеке жад","Личная память","Personal memory"); onClicked:win.act("personal") }
    }

    RowLayout {
        id: body
        Layout.fillWidth: true
        Layout.fillHeight: true
        Layout.minimumWidth: 0
        spacing: 10
        ScrollView {
            id: characterControls
            objectName: "characterControls"
            Layout.preferredWidth: Math.min(128, Math.max(96, body.width * 0.30))
            Layout.minimumWidth: 0
            Layout.fillHeight: true
            clip: true
            contentWidth: availableWidth
            ScrollBar.horizontal.policy: ScrollBar.AlwaysOff
            ColumnLayout {
                width: characterControls.availableWidth
                spacing: 8
                Mascot {
                    id: preview
                    objectName: "appearancePreview"
                    Layout.alignment: Qt.AlignHCenter
                    Layout.preferredWidth: Math.min(116, characterControls.availableWidth)
                    Layout.preferredHeight: Layout.preferredWidth
                    skin: win.s.skin
                    mood: win.characterMood
                    animate: !win.s.reduceMotion
                    gazeX: win.character.gazeX
                    gazeY: win.character.gazeY
                    speechLevel: win.character.speechLevel
                    speechMouth: win.character.speechMouth
                    speechRound: win.character.speechRound
                    speechWide: win.character.speechWide
                    reactionSerial: win.character.reactionSerial
                    TapHandler { onTapped:win.act("poke"); onLongPressed:win.act("pet") }
                    HoverHandler { id: previewHover }
                    CompactTip { visible:previewHover.hovered; text:win.t("Түрту · сипау","Нажать · погладить","Tap · pet") }
                }
                Grid {
                    id: emotionGrid
                    objectName: "characterEmotions"
                    Layout.alignment: Qt.AlignHCenter
                    columns: Math.max(1, Math.floor((characterControls.availableWidth + spacing) / 32))
                    spacing: 3
                    Repeater {
                        model: appearance.emotions
                        ActionButton {
                            id: emotion
                            required property var modelData
                            objectName: "emotion_" + modelData.id
                            width: 29
                            height: 29
                            symbol: ""
                            text: win.t(modelData.kk, modelData.ru, modelData.en)
                            contentItem: Item {
                                Image {
                                    anchors.centerIn: parent
                                    width: 20
                                    height: 20
                                    smooth: true
                                    sourceSize: Qt.size(Math.ceil(width * Screen.devicePixelRatio), Math.ceil(height * Screen.devicePixelRatio))
                                    source: "data:image/svg+xml;utf8," + encodeURIComponent('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><path d="' + emotion.modelData.path + '" fill="none" stroke="' + emotion.foreground + '" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/></svg>')
                                }
                            }
                            onClicked: win.act("character_emotion", {emotion:modelData.id})
                        }
                    }
                }
                Text {
                    visible: win.s.companionFocus === true
                    Layout.fillWidth: true
                    wrapMode: Text.Wrap
                    font.pixelSize: 10
                    color: win.muted
                    text: win.t("Тек таймер, еске салғыш және ♥ чаттар белгі береді.","Сигнал: таймеры, напоминания и чаты ♥.","Alerts: timers, reminders and ♥ chats.")
                }
            }
        }
        ScrollView {
            id: gallery
            objectName: "characterGallery"
            Layout.minimumWidth: 0
            Layout.fillWidth: true
            Layout.fillHeight: true
            clip: true
            contentWidth: availableWidth
            ScrollBar.horizontal.policy: ScrollBar.AlwaysOff
            ScrollBar.vertical.policy: ScrollBar.AsNeeded
            Grid {
                id: characters
                objectName: "characterGrid"
                width: gallery.availableWidth
                columns: width >= 250 ? 3 : 2
                spacing: 7
                Repeater {
                    model: win.s.skinOptions || []
                    Button {
                        id: choice
                        required property var modelData
                        objectName: "character_" + modelData.id
                        width: Math.max(1, (characters.width - (characters.columns - 1) * characters.spacing) / characters.columns)
                        height: 96
                        padding: 5
                        hoverEnabled: true
                        Accessible.name: modelData.label
                        background: Rectangle {
                            radius: 13
                            color: choice.hovered ? win.hoverFill : win.raised
                            border.color: win.s.skin === choice.modelData.id ? win.tint(choice.modelData.primary, 0.72) : win.line
                            border.width: 1
                            antialiasing: true
                            Behavior on color { ColorAnimation { duration:win.s.reduceMotion?0:150 } }
                        }
                        contentItem: Column {
                            spacing: 3
                            Mascot {
                                anchors.horizontalCenter: parent.horizontalCenter
                                width: Math.min(65, parent.width)
                                height: 65
                                skin: choice.modelData.id
                                animate: choice.hovered && !win.s.reduceMotion
                                mood: choice.hovered ? "happy" : "idle"
                            }
                            Text {
                                width: parent.width
                                text: choice.modelData.label
                                color: win.ink
                                horizontalAlignment: Text.AlignHCenter
                                font.pixelSize: 10
                                elide: Text.ElideRight
                            }
                        }
                        CompactTip { visible:choice.hovered; text:choice.modelData.label }
                        onClicked: win.act("skin", {skin:modelData.id})
                    }
                }
            }
        }
    }
}
