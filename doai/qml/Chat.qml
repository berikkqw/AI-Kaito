import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
Rectangle {
    id:root;radius:23;color:win.raised;border.color:win.tint(brand,0.24)
    readonly property var selected:win.activeAgentRow
    readonly property color brand:win.brandColor(selected)
    readonly property var threads:win.s.chatThreads||[]
    readonly property var archived:win.s.chatArchive||[]
    readonly property string mode:win.s.chatMode||"general"
    function modeLabel(value){return value==="study"?win.t("Оқу","Учёба","Study"):value==="work"?win.t("Жұмыс","Работа","Work"):win.t("Әңгіме","Разговор","Chat")}
    Rectangle { x:1;y:1;width:parent.width-2;height:80;radius:22;gradient:Gradient { GradientStop { position:0;color:win.tint(root.brand,0.09) } GradientStop { position:1;color:"transparent" } } }
    Popup { id:agentMenu;objectName:"chatAgentMenu";x:10;y:40;width:Math.min(320,root.width-20);height:Math.min(230,root.height-48);padding:9;closePolicy:Popup.CloseOnEscape|Popup.CloseOnPressOutside
        onVisibleChanged:{win.dialogOpen=visible;win.agentPickerOpen=visible}
        background:Rectangle { radius:18;color:win.raised;border.color:win.line }
        contentItem:ColumnLayout { spacing:5
            RowLayout { Layout.fillWidth:true
                Text { text:win.t("Агентті таңдаңыз","Выберите агента","Choose agent");color:win.ink;font.pixelSize:12;Layout.fillWidth:true }
                ActionButton { symbol:"plus";text:win.tr("add_agent");onClicked:{agentMenu.close();win.act("agents")} }
            }
            ListView { id:agentList;objectName:"chatAgentList";Layout.fillWidth:true;Layout.fillHeight:true;clip:true;spacing:3;model:win.agentItems.filter(function(a){return a.kind!=="launcher"})
                delegate:ItemDelegate { required property var modelData;width:agentList.width;height:38;enabled:!win.s.busy
                    background:Rectangle { radius:11;color:parent.hovered||win.s.activeAgent===modelData.id?win.tint(win.brandColor(modelData),0.14):win.surface }
                    contentItem:RowLayout { spacing:8
                        BrandLogo { agent:modelData;Layout.preferredWidth:21;Layout.preferredHeight:21 }
                        Text { text:modelData.name;color:win.ink;font.pixelSize:12;Layout.fillWidth:true;elide:Text.ElideRight }
                        Text { text:modelData.kind==="setup"?win.tr("connect"):win.quotaText(modelData);color:win.muted;font.pixelSize:10 }
                        Rectangle { width:6;height:6;radius:3;color:win.statusColor(modelData) }
                    }
                    onClicked:{agentMenu.close();win.act("select_agent",{id:modelData.id})}
                }
                ScrollBar.vertical:SlimScrollBar {}
            }
            RoundedCheck { text:win.t("Лимитте басқа агентке ауысу","Менять агента при лимите","Switch agent at limit");checked:win.s.autoFallback;font.pixelSize:11;onToggled:win.act("auto_fallback",{enabled:checked}) }
        }
    }
    Popup { id:archiveMenu;objectName:"chatArchivePopup";x:root.width-width-10;y:43;width:Math.min(280,root.width-20);height:Math.min(190,Math.max(76,root.archived.length*35+42));padding:9;closePolicy:Popup.CloseOnEscape|Popup.CloseOnPressOutside
        onVisibleChanged:win.dialogOpen=visible
        background:Rectangle { radius:17;color:win.raised;border.color:win.tint(root.brand,0.35) }
        contentItem:ColumnLayout { spacing:6
            Text { text:win.t("Жабылған чаттар","Закрытые чаты","Closed chats");font.pixelSize:11;color:win.muted;Layout.fillWidth:true }
            ListView { id:archiveList;Layout.fillWidth:true;Layout.fillHeight:true;clip:true;spacing:3;model:root.archived
                delegate:ItemDelegate { required property var modelData;width:archiveList.width;height:32;leftPadding:7;rightPadding:7
                    background:Rectangle { radius:10;color:parent.hovered?win.tint(root.brand,0.13):win.surface }
                    contentItem:RowLayout { spacing:7
                        Icon { name:modelData.mode==="study"?"study":modelData.mode==="work"?"work":"chat";color:win.muted;Layout.preferredWidth:15;Layout.preferredHeight:15 }
                        Text { text:modelData.title||root.modeLabel(modelData.mode);textFormat:Text.PlainText;font.pixelSize:12;color:win.ink;Layout.fillWidth:true;elide:Text.ElideRight }
                    }
                    onClicked:{archiveMenu.close();win.act("chat_select",{id:modelData.id})}
                }
                Text { anchors.centerIn:parent;visible:!root.archived.length;text:win.t("Әзірге бос","Пока пусто","No closed chats");color:win.muted;font.pixelSize:12 }
                ScrollBar.vertical:SlimScrollBar {}
            }
        }
    }
    ColumnLayout { anchors.fill:parent;anchors.margins:11;spacing:6
        RowLayout { Layout.fillWidth:true;spacing:4
            Button { objectName:"chatAgentSelector";implicitWidth:34;implicitHeight:28;padding:4;hoverEnabled:true;Accessible.name:root.selected.name||win.tr("tab_agents");onClicked:agentMenu.open()
                background:Rectangle { radius:10;color:parent.hovered?win.tint(root.brand,0.15):"transparent" }
                contentItem:BrandLogo { agent:root.selected }
                CompactTip { visible:parent.hovered;text:root.selected.name||win.tr("tab_agents") }
            }
            Rectangle { width:5;height:5;radius:3;color:win.statusColor(root.selected) }
            Text { text:(root.selected.name||"AI")+" · "+root.modeLabel(root.mode);color:win.muted;font.pixelSize:11;Layout.fillWidth:true;elide:Text.ElideRight }
            Repeater { model:[{id:"general",icon:"chat"},{id:"study",icon:"study"},{id:"work",icon:"work"}]
                ActionButton { required property var modelData;width:27;height:27;symbol:modelData.icon;text:win.t("Жаңа чат","Новый чат","New chat")+" · "+root.modeLabel(modelData.id);accent:root.brand;primary:root.mode===modelData.id;enabled:!win.s.busy;onClicked:win.act("chat_new",{mode:modelData.id,agent:root.selected.id}) }
            }
            ActionButton { width:27;height:27;symbol:"action_history";text:win.t("Жабылған чаттар","Закрытые чаты","Closed chats");accent:root.brand;tinted:true;enabled:!win.s.busy;onClicked:archiveMenu.open() }
            ActionButton { width:27;height:27;symbol:"camera";text:win.tr("tab_camera");onClicked:win.act("camera") }
            ActionButton { width:27;height:27;symbol:"mic";text:win.tr("wake_by_name")+" · "+win.s.name;accent:root.brand;primary:win.s.wakeEnabled&&!win.s.wakePaused;onClicked:win.act("wake_toggle") }
            ActionButton { width:27;height:27;symbol:"folder";text:win.t("Жобалар / Экспорт","Проекты / Экспорт","Projects / Export");onClicked:win.act("workspace_open") }
            ActionButton { width:27;height:27;symbol:"trash";text:win.tr("clear_chat");enabled:!win.s.busy;onClicked:win.act("clear_chat") }
        }
        Flickable { visible:root.threads.length>0;Layout.fillWidth:true;Layout.preferredHeight:25;contentWidth:threadRow.width;contentHeight:height;clip:true;flickableDirection:Flickable.HorizontalFlick;boundsBehavior:Flickable.StopAtBounds
            Row { id:threadRow;spacing:5
                Repeater { model:root.threads
                    Rectangle { required property var modelData;readonly property bool current:modelData.id===win.s.currentChat;width:Math.min(153,Math.max(84,threadName.implicitWidth+38));height:25;radius:12;color:current?win.tint(root.brand,0.16):win.surface;border.color:current?win.tint(root.brand,0.25):"transparent"
                        Text { id:threadName;x:10;anchors.verticalCenter:parent.verticalCenter;width:parent.width-34;text:modelData.title||root.modeLabel(modelData.mode);textFormat:Text.PlainText;elide:Text.ElideRight;color:parent.current?win.ink:win.muted;font.pixelSize:11 }
                        MouseArea { anchors.fill:parent;anchors.rightMargin:23;cursorShape:Qt.PointingHandCursor;enabled:!win.s.busy;onClicked:win.act("chat_select",{id:modelData.id}) }
                        ActionButton { anchors.right:parent.right;anchors.rightMargin:2;anchors.verticalCenter:parent.verticalCenter;width:21;height:21;symbol:"close";text:win.t("Чатты жабу","Закрыть чат","Close chat");enabled:!win.s.busy;onClicked:win.act("chat_close",{id:modelData.id}) }
                    }
                }
            }
        }
        Text { visible:win.s.busy&&!!win.s.taskPhase;text:win.s.taskPhase||"";color:root.brand;font.pixelSize:11;Layout.fillWidth:true;elide:Text.ElideRight }
        Text { visible:!!win.s.agentStatus;text:win.s.agentStatus||"";color:win.muted;font.pixelSize:11;Layout.fillWidth:true;elide:Text.ElideRight }
        RowLayout { visible:win.s.retryReady;Layout.fillWidth:true
            Text { text:win.t("Сұрау осы сеанста сақталды. Байланыс болса қайталаңыз.","Запрос сохранён на этот сеанс. Повторите, когда появится связь.","Request kept for this session. Retry when connected.");color:win.muted;font.pixelSize:11;wrapMode:Text.Wrap;Layout.fillWidth:true }
            ActionButton { symbol:"refresh";text:win.t("Қайталау","Повторить","Retry");enabled:!win.s.busy;onClicked:win.act("retry_pending") }
            ActionButton { symbol:"close";text:win.tr("cancel");onClicked:win.act("dismiss_retry") }
        }
        RowLayout { visible:!!win.s.chatHistoryError;Layout.fillWidth:true
            Text { text:win.t("Чат сақталмады. Дисктегі бос орын мен жазу рұқсатын тексеріңіз.","Чат не сохранён. Проверьте место на диске и доступ к записи.","Chat wasn't saved. Check disk space and write access.");color:"#ec6b73";font.pixelSize:11;wrapMode:Text.Wrap;Layout.fillWidth:true }
            ActionButton { symbol:"refresh";text:win.t("Қайталау","Повторить","Retry");accent:"#ec6b73";tinted:true;onClicked:win.act("chat_history_retry") }
        }
        Item { Layout.fillWidth:true;Layout.fillHeight:true;Layout.minimumHeight:20
            Column { anchors.centerIn:parent;visible:chat.count===0&&!win.s.chatHistoryError;spacing:7
                Mascot { anchors.horizontalCenter:parent.horizontalCenter;width:48;height:48;skin:win.s.skin;mood:win.characterMood;animate:!win.s.reduceMotion;gazeX:win.character.gazeX;gazeY:win.character.gazeY;speechLevel:win.character.speechLevel;speechMouth:win.character.speechMouth;speechRound:win.character.speechRound;speechWide:win.character.speechWide;reactionSerial:win.character.reactionSerial
                    TapHandler { onTapped:win.act("poke");onLongPressed:win.act("pet") }
                }
                Text { text:root.mode==="study"?win.t("Бірге түсініп алайық","Разберёмся вместе","Let’s figure it out together"):root.mode==="work"?win.t("Бірге іске кірісейік","Приступим к делу","Let’s get to work"):win.tr("chat_greeting");color:win.muted;font.pixelSize:12 }
            }
            ListView { id:chat;anchors.fill:parent;clip:true;spacing:7;model:B.chatModel;onCountChanged:Qt.callLater(function(){chat.positionViewAtEnd()});onHeightChanged:Qt.callLater(function(){chat.positionViewAtEnd()})
                delegate:Item { required property var modelData;width:chat.width-6;height:bubble.height
                    Rectangle { id:bubble;readonly property bool mine:modelData.role==="user";x:mine?parent.width-width:0;width:Math.min(parent.width*(mine?0.88:0.96),Math.max(42,message.implicitWidth+24));height:message.implicitHeight+18;radius:16;color:mine?win.tint(root.brand,0.16):win.surface;border.color:mine?win.tint(root.brand,0.17):"transparent"
                        Text { id:message;x:12;y:9;width:Math.min(implicitWidth,bubble.parent.width*(bubble.mine?0.88:0.96)-24);text:modelData.text||"…";textFormat:Text.PlainText;color:win.ink;font.pixelSize:13;lineHeight:1.16;wrapMode:Text.Wrap }
                    }
                }
                ScrollBar.vertical:SlimScrollBar {}
            }
        }
        RowLayout { visible:win.s.attachments.length>0;Layout.fillWidth:true
            Text { text:win.s.attachments.join(" · ");color:win.muted;font.pixelSize:11;Layout.fillWidth:true;elide:Text.ElideRight }
            ActionButton { width:22;height:22;symbol:"close";text:win.tr("cancel");onClicked:win.act("remove_attachments") }
        }
        Rectangle { Layout.fillWidth:true;implicitHeight:Math.max(40,Math.min(72,editor.contentHeight+16));radius:19;color:win.surface;border.color:editor.activeFocus?win.tint(root.brand,0.65):win.line;border.width:1
            Behavior on border.color { ColorAnimation { duration:win.s.reduceMotion?0:140 } }
            RowLayout { anchors.fill:parent;anchors.margins:5;spacing:3
                ActionButton { width:26;height:26;symbol:"paperclip";text:win.tr("attach");onClicked:files.open() }
                TextArea { id:editor;objectName:"chatComposer";Layout.fillWidth:true;Layout.minimumWidth:0;Layout.fillHeight:true;text:win.draftText;onTextChanged:win.draftText=text;color:win.ink;placeholderText:win.tr("ask_short");placeholderTextColor:win.muted;background:null;font.pixelSize:13;wrapMode:TextEdit.Wrap;readOnly:win.s.busy;selectByMouse:true
                    Component.onCompleted:{win.chatEditor=editor;if(win.focusPending){forceActiveFocus();win.focusPending=false}}
                    Component.onDestruction:if(win.chatEditor===editor)win.chatEditor=null
                    Keys.onReturnPressed:function(event){if(event.modifiers&Qt.ShiftModifier){if(lineCount<3)insert(cursorPosition,"\n")}else win.sendDraft();event.accepted=true}
                }
                ActionButton { width:26;height:26;symbol:"mic";text:win.tr("voice_short");onClicked:win.act("voice") }
                ActionButton { width:30;height:30;symbol:win.s.busy?"stop":"send";text:win.tr(win.s.busy?"cancel":"send");accent:root.brand;primary:true;enabled:win.s.busy||win.draftText.trim().length>0;onClicked:win.s.busy?win.act("task_cancel"):win.sendDraft() }
            }
        }
    }
}
