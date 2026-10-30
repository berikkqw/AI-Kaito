import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
Rectangle {
    id:root;radius:22;color:win.raised;border.color:win.line
    readonly property var selected:win.agentItems.find(function(a){return a.id===win.s.activeAgent})||({name:"Demo"})
    ColumnLayout { anchors.fill:parent;anchors.margins:12;spacing:7
        RowLayout { Layout.fillWidth:true
            ActionButton { iconOnly:false;symbol:win.agentSymbol(root.selected);text:root.selected.name;onClicked:win.act("agents") }
            Text { visible:win.s.agentStatus.length>0;text:win.s.agentStatus;color:win.muted;font.pixelSize:12;Layout.fillWidth:true;elide:Text.ElideRight }
            Item { Layout.fillWidth:true }
            ActionButton { symbol:"camera";text:win.tr("tab_camera");onClicked:win.act("camera") }
            ActionButton { symbol:"mic";text:win.tr("wake_by_name")+" · "+win.s.name;primary:win.s.wakeEnabled&&!win.s.wakePaused;onClicked:win.act("wake_toggle") }
            ActionButton { symbol:"trash";text:win.tr("clear_chat");onClicked:win.act("clear_chat") }
        }
        Text { visible:win.s.wakeEnabled;text:win.tr(win.s.wakePaused?"wake_paused_label":"wake_ready_label").replace("{name}",win.s.name);color:win.muted;font.pixelSize:12;Layout.fillWidth:true;elide:Text.ElideRight }
        Item { Layout.fillWidth:true;Layout.fillHeight:true;Layout.minimumHeight:20
            Column { anchors.centerIn:parent;visible:chat.count===0;spacing:10
                Mascot { anchors.horizontalCenter:parent.horizontalCenter;width:55;height:55;skin:win.s.skin;mood:win.characterMood;animate:!win.s.reduceMotion;gazeX:win.character.gazeX;gazeY:win.character.gazeY;speechLevel:win.character.speechLevel;reactionSerial:win.character.reactionSerial
                    TapHandler { onTapped:win.act("poke");onLongPressed:win.act("pet") }
                }
                Text { text:win.tr("chat_greeting");color:win.muted;font.pixelSize:12 }
            }
            ListView { id:chat;anchors.fill:parent;clip:true;spacing:6;model:B.chatModel;onCountChanged:positionViewAtEnd()
                delegate:Rectangle { required property var modelData;width:chat.width-4;height:message.implicitHeight+16;radius:12;color:modelData.role==="user"?win.hoverFill:"transparent"
                    Text { id:message;x:9;y:8;width:parent.width-18;text:parent.modelData.text||"…";textFormat:Text.PlainText;color:win.ink;font.pixelSize:12;wrapMode:Text.Wrap }
                }
                ScrollBar.vertical:ScrollBar {}
            }
        }
        RowLayout { visible:win.s.attachments.length>0;Layout.fillWidth:true
            Text { text:win.s.attachments.join(" · ");color:win.muted;font.pixelSize:12;Layout.fillWidth:true;elide:Text.ElideRight }
            ActionButton { width:22;height:22;symbol:"close";text:win.tr("cancel");onClicked:win.act("remove_attachments") }
        }
        Rectangle { Layout.fillWidth:true;implicitHeight:Math.max(40,Math.min(72,editor.contentHeight+16));radius:20;color:win.hoverFill
            RowLayout { anchors.fill:parent;anchors.margins:5;spacing:3
                ActionButton { width:26;height:26;symbol:"paperclip";text:win.tr("attach");onClicked:files.open() }
                TextArea { id:editor;objectName:"chatComposer";Layout.fillWidth:true;Layout.minimumWidth:0;Layout.fillHeight:true;text:win.draftText;onTextChanged:win.draftText=text;color:win.ink;placeholderText:win.tr("ask_short");placeholderTextColor:win.muted;background:null;font.pixelSize:12;wrapMode:TextEdit.Wrap;readOnly:win.s.busy;selectByMouse:true
                    Component.onCompleted:{win.chatEditor=editor;if(win.focusPending){forceActiveFocus();win.focusPending=false}}
                    Component.onDestruction:if(win.chatEditor===editor)win.chatEditor=null
                    Keys.onReturnPressed:function(event){if(event.modifiers&Qt.ShiftModifier){if(lineCount<3)insert(cursorPosition,"\n")}else win.sendDraft();event.accepted=true}
                }
                ActionButton { width:26;height:26;symbol:"mic";text:win.tr("voice_short");onClicked:win.act("voice") }
                ActionButton { width:30;height:30;symbol:"send";text:win.tr("send");primary:true;enabled:win.draftText.trim().length>0&&!win.s.busy;onClicked:win.sendDraft() }
            }
        }
    }
}
