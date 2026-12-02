import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import QtQuick.Dialogs
ColumnLayout {
    id:root;objectName:"claudeSessionContent";spacing:8
    readonly property var terminalState:win.s.claudeConsole||({rows:[],permissions:[],busy:false,error:"",cwd:""})
    property string projectFolder:terminalState.project||""
    onProjectFolderChanged:if(composer)win.act("claude_console_draft",{text:composer.text,project:projectFolder})
    function send(){
        if(terminalState.busy||!composer.text.trim())return;
        win.act("claude_terminal",{prompt:composer.text,cwd:projectFolder||terminalState.cwd});
        if(B.state.claudeConsole.busy)composer.clear();
    }
    FolderDialog { id:folder;onVisibleChanged:win.dialogOpen=visible;onAccepted:root.projectFolder=decodeURIComponent(selectedFolder.toString().replace(/^file:\/\//,"").replace(/^\/(\w:)/,"$1")) }
    RowLayout { Layout.fillWidth:true;spacing:6
        RoundedCombo { enabled:!root.terminalState.busy;model:["sonnet","opus","haiku"];currentIndex:model.indexOf(win.s.claudeModel||"sonnet");onActivated:win.act("save_settings",{claude_model:currentText}) }
        ActionButton { symbol:"folder";enabled:!root.terminalState.busy;text:root.projectFolder||root.terminalState.cwd||win.tr("open_folder");onClicked:folder.open() }
        Text { Layout.fillWidth:true;Layout.minimumWidth:0;text:root.projectFolder||root.terminalState.cwd||"Claude Code";textFormat:Text.PlainText;elide:Text.ElideMiddle;color:win.muted;font.pixelSize:11 }
        ActionButton { symbol:"spark";text:"Skills / Plugins";enabled:!root.terminalState.busy;onClicked:win.act("claude_terminal",{prompt:"/skills",cwd:root.projectFolder||root.terminalState.cwd}) }
        ActionButton { symbol:"personal";text:win.t("Claude-қа кіру","Войти в Claude","Sign in to Claude");enabled:!root.terminalState.busy;onClicked:win.act("claude_terminal",{prompt:"/login"}) }
        ActionButton { symbol:"plus";text:win.t("Жаңа сеанс","Новая сессия","New session");enabled:!root.terminalState.busy;onClicked:win.act("claude_console_clear") }
    }
    Rectangle { Layout.fillWidth:true;Layout.fillHeight:true;Layout.minimumHeight:80;radius:12;color:win.dark?"#0B0D11":"#FAFBFC";border.color:win.line
        ScrollView { id:outputScroll;anchors.fill:parent;anchors.margins:10;clip:true;ScrollBar.horizontal.policy:ScrollBar.AlwaysOff
            TextArea { id:output;objectName:"claudeOutput";width:outputScroll.availableWidth;readOnly:true;selectByMouse:true;textFormat:TextEdit.PlainText;wrapMode:TextEdit.Wrap
                text:(root.terminalState.rows||[]).map(function(r){return (r.role==="user"?"› ":r.role==="tool"?"⚙ ":"")+r.text}).join("\n\n")
                color:win.ink;font.family:"Consolas";font.pixelSize:13;background:null;padding:0
                placeholderText:win.t("Тапсырма жазыңыз. Claude жауабы осында көрсетіледі.","Напишите задачу. Ответ Claude появится здесь.","Write a task. Claude's response appears here.")
                onTextChanged:Qt.callLater(function(){if(outputScroll.contentItem)outputScroll.contentItem.contentY=Math.max(0,outputScroll.contentItem.contentHeight-outputScroll.availableHeight)})
            }
        }
    }
    ScrollView { id:permissionsScroll;visible:(root.terminalState.permissions||[]).length>0;Layout.fillWidth:true;Layout.preferredHeight:visible?125:0;clip:true;contentWidth:availableWidth
        ColumnLayout { width:permissionsScroll.availableWidth;spacing:5
            Repeater { model:root.terminalState.permissions||[]
                delegate:ColumnLayout { required property var modelData;Layout.fillWidth:true;spacing:4
                    Text { Layout.fillWidth:true;text:modelData.tool;color:win.ink;font.bold:true;textFormat:Text.PlainText }
                    ScrollView { Layout.fillWidth:true;Layout.preferredHeight:55;clip:true
                        TextArea { text:modelData.detail;textFormat:TextEdit.PlainText;readOnly:true;selectByMouse:true;wrapMode:TextEdit.Wrap;color:win.ink;font.pixelSize:11;background:null }
                    }
                    RowLayout {
                        ActionButton { iconOnly:false;symbol:"check";text:win.tr("allow");primary:true;onClicked:win.act("claude_console_permission",{id:modelData.id,allow:true}) }
                        ActionButton { iconOnly:false;symbol:"close";text:win.tr("cancel");onClicked:win.act("claude_console_permission",{id:modelData.id,allow:false}) }
                    }
                }
            }
        }
    }
    Text { visible:!!root.terminalState.error;Layout.fillWidth:true;Layout.maximumHeight:55;text:root.terminalState.error;textFormat:Text.PlainText;color:win.negative;font.pixelSize:11;wrapMode:Text.Wrap;maximumLineCount:3;elide:Text.ElideRight }
    RowLayout { Layout.fillWidth:true;spacing:8
        ScrollView { Layout.fillWidth:true;Layout.preferredHeight:64;clip:true
            TextArea { id:composer;objectName:"claudeComposer";placeholderText:win.t("Claude-қа тапсырма…","Задача для Claude…","Task for Claude…");color:win.ink;placeholderTextColor:win.muted;wrapMode:TextEdit.Wrap;selectByMouse:true;padding:10
                text:root.terminalState.draft||""
                onTextChanged:win.act("claude_console_draft",{text:text,project:root.projectFolder})
                background:Rectangle { color:win.raised;radius:10;border.color:win.line }
                Keys.onPressed:function(event){if((event.key===Qt.Key_Return||event.key===Qt.Key_Enter)&&!(event.modifiers&Qt.ShiftModifier)){event.accepted=true;root.send()}}
            }
        }
        ActionButton { objectName:"claudeSend";symbol:root.terminalState.busy?"stop":"send";primary:true;text:root.terminalState.busy?win.tr("stop"):win.tr("send");onClicked:root.terminalState.busy?win.act("claude_console_stop"):root.send() }
    }
    Text { Layout.fillWidth:true;text:root.terminalState.busy?win.t("Claude жұмыс істеп жатыр…","Claude работает…","Claude is working…"):"Enter ↵ · Shift+Enter";color:win.muted;font.pixelSize:10 }
}
