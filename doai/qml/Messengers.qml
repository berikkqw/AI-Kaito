import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
RowLayout {
    id:root;spacing:10
    readonly property var m:win.s.messenger
    readonly property string service:m.service
    readonly property string brand:({whatsapp:"WhatsApp",telegram:"Telegram",instagram:"Instagram"})[service]
    function send(){if(!m.busy&&reply.text.trim().length)win.act("messenger_send",{service:service,chat:m.chat,text:reply.text})}
    Mascot { Layout.preferredWidth:56;Layout.preferredHeight:56;Layout.alignment:Qt.AlignVCenter;skin:win.s.skin;mood:win.character.expression||(m.busy?"thinking":win.s.mood);animate:!win.s.reduceMotion;gazeX:win.character.gazeX;gazeY:win.character.gazeY;speechLevel:win.character.speechLevel;reactionSerial:win.character.reactionSerial
        TapHandler { onTapped:win.act("poke");onLongPressed:win.act("pet") }
    }
    ColumnLayout { Layout.fillWidth:true;Layout.fillHeight:true;spacing:6
        RowLayout { Layout.fillWidth:true
            ActionButton { visible:!!m.chat;symbol:"back";text:win.tr("messenger_list");enabled:!m.busy;onClicked:win.act("messenger_list",{service:service}) }
            Icon { name:service;Layout.preferredWidth:16;Layout.preferredHeight:16;color:win.ink }
            Text { text:m.chat?m.title:root.brand;Layout.fillWidth:true;elide:Text.ElideRight;color:win.ink;font.bold:true;font.pixelSize:13;textFormat:Text.PlainText }
            Text { text:m.busy?"…":m.status==="connected"?"●":"○";color:win.muted;font.pixelSize:10 }
            ActionButton { symbol:"refresh";text:win.tr("refresh");enabled:!m.busy;onClicked:win.act("messenger_refresh",{service:service}) }
            ActionButton { visible:m.status==="connected";symbol:"close";text:win.tr("disconnect");enabled:!m.busy;onClicked:win.act("messenger_disconnect",{service:service}) }
        }
        Text { visible:!!m.error;Layout.fillWidth:true;text:win.tr(m.error);color:win.ink;wrapMode:Text.Wrap;font.pixelSize:12 }
        ColumnLayout { visible:m.status!=="connected";Layout.fillWidth:true;Layout.fillHeight:true;spacing:6
            Text { Layout.fillWidth:true;text:win.tr(service==="whatsapp"?"messenger_wa_login":service==="telegram"?"messenger_tg_login":"messenger_ig_login");color:win.muted;wrapMode:Text.Wrap;font.pixelSize:12 }
            Image { visible:service==="whatsapp"&&!!m.qr;source:service==="whatsapp"?m.qr:"";Layout.preferredWidth:138;Layout.preferredHeight:138;Layout.alignment:Qt.AlignHCenter;fillMode:Image.PreserveAspectFit }
            GridLayout { visible:service!=="whatsapp";Layout.fillWidth:true;columns:2;columnSpacing:5;rowSpacing:3
                RoundedField { id:api;visible:service==="telegram"&&m.stage==="login";Layout.fillWidth:true;implicitHeight:32;placeholderText:"API ID";inputMethodHints:Qt.ImhDigitsOnly;selectByMouse:true }
                RoundedField { id:hash;visible:api.visible;Layout.fillWidth:true;implicitHeight:32;placeholderText:"API hash";echoMode:TextInput.Password;selectByMouse:true }
                RoundedField { id:user;visible:service==="instagram"||m.stage==="login";Layout.fillWidth:true;implicitHeight:32;placeholderText:service==="telegram"?"+7…":win.tr("messenger_username");selectByMouse:true }
                RoundedField { id:password;visible:service==="instagram"||m.stage==="password";Layout.fillWidth:true;implicitHeight:32;placeholderText:win.tr("messenger_password");echoMode:TextInput.Password;selectByMouse:true }
                RoundedField { id:code;visible:m.stage==="code"||m.stage==="twofactor";Layout.fillWidth:true;implicitHeight:32;placeholderText:win.tr("messenger_code");selectByMouse:true }
            }
            Text { visible:m.stage==="challenge"||m.stage==="twofactor";Layout.fillWidth:true;text:win.tr("messenger_challenge");wrapMode:Text.Wrap;color:win.muted;font.pixelSize:12 }
            ActionButton { iconOnly:false;symbol:"link";text:win.tr("connect");enabled:!m.busy;onClicked:{win.act("messenger_connect",{service:service,api_id:api.text,api_hash:hash.text,phone:service==="telegram"?user.text:"",username:service==="instagram"?user.text:"",password:password.text,code:code.text});password.clear();code.clear()} }
            Item { Layout.fillHeight:true }
        }
        ListView { id:chats;objectName:"nativeChatList";visible:m.status==="connected"&&!m.chat;Layout.fillWidth:true;Layout.fillHeight:true;clip:true;spacing:4;model:m.chats
            delegate:Rectangle { required property var modelData;width:chats.width-4;height:44;radius:15;color:chatHover.hovered?win.hoverFill:win.raised
                Behavior on color { ColorAnimation { duration:win.s.reduceMotion?0:120 } }
                HoverHandler { id:chatHover }
                RowLayout { anchors.fill:parent;anchors.leftMargin:8;anchors.rightMargin:10;spacing:8
                    Rectangle { Layout.preferredWidth:28;Layout.preferredHeight:28;radius:14;color:win.surface
                        Text { anchors.centerIn:parent;text:modelData.name.slice(0,2).toUpperCase();color:win.ink;font.pixelSize:10;font.weight:Font.DemiBold;textFormat:Text.PlainText }
                    }
                    ColumnLayout { Layout.fillWidth:true;spacing:1
                        Text { text:modelData.name;color:win.ink;font.pixelSize:12;font.weight:Font.DemiBold;Layout.fillWidth:true;elide:Text.ElideRight;textFormat:Text.PlainText }
                        Text { text:modelData.preview;color:win.muted;Layout.fillWidth:true;elide:Text.ElideRight;font.pixelSize:11;textFormat:Text.PlainText }
                    }
                    Rectangle { visible:modelData.unread>0;Layout.preferredWidth:Math.max(20,unreadLabel.implicitWidth+12);Layout.preferredHeight:20;radius:10;color:win.ink
                        Text { id:unreadLabel;anchors.centerIn:parent;text:modelData.unread;color:win.surface;font.pixelSize:10;font.weight:Font.DemiBold }
                    }
                }
                TapHandler { onTapped:win.act("messenger_chat",{service:service,id:modelData.id}) }
            }
            Text { anchors.centerIn:parent;visible:chats.count===0;text:win.tr("messenger_no_chats");color:win.muted;font.pixelSize:12 }
            ScrollBar.vertical:ScrollBar {}
        }
        ListView { id:messages;objectName:"nativeMessages";visible:m.status==="connected"&&!!m.chat;Layout.fillWidth:true;Layout.fillHeight:true;clip:true;spacing:7;model:m.messages
            onCountChanged:Qt.callLater(function(){messages.positionViewAtEnd()})
            delegate:Item { required property var modelData;width:messages.width;height:bubble.height
                Rectangle { id:bubble;x:modelData.mine?parent.width-width:0;width:Math.min(parent.width-24,content.implicitWidth+24);height:content.implicitHeight+16;radius:15;color:modelData.mine?win.hoverFill:win.raised
                    Text { id:content;x:12;y:8;width:Math.min(implicitWidth,messages.width-48);text:modelData.text;color:win.ink;font.pixelSize:13;lineHeight:1.16;wrapMode:Text.Wrap;textFormat:Text.PlainText }
                }
            }
            ScrollBar.vertical:ScrollBar {}
        }
        Rectangle { visible:m.status==="connected"&&!!m.chat;Layout.fillWidth:true;implicitHeight:38;radius:19;color:win.raised;border.color:reply.activeFocus?win.muted:win.line
            Behavior on border.color { ColorAnimation { duration:win.s.reduceMotion?0:140 } }
            RowLayout { anchors.fill:parent;anchors.leftMargin:10;anchors.rightMargin:4;spacing:2
                RoundedField { id:reply;objectName:"nativeMessengerReply";Layout.fillWidth:true;implicitHeight:32;leftPadding:3;rightPadding:3;background:null;color:win.ink;placeholderText:win.tr("messenger_reply_hint");placeholderTextColor:win.muted;font.pixelSize:12;selectByMouse:true;maximumLength:4000;enabled:!m.busy||m.operation==="poll";text:m.draft;onTextEdited:win.act("messenger_draft",{service:service,text:text});onAccepted:root.send() }
                ActionButton { width:30;height:30;symbol:"send";text:win.tr("send");primary:reply.text.trim().length>0;enabled:!m.busy&&reply.text.trim().length>0;onClicked:root.send() }
            }
        }
    }
}
