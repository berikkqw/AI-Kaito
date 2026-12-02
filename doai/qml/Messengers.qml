import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import QtQuick.Window
import QtQuick.Effects
Rectangle {
    id:root;radius:22;color:service==="instagram"?"#0c1014":win.raised;border.color:service==="instagram"?"#252a30":win.tint(brandColor,0.24)
    readonly property var m:win.s.messenger
    readonly property string service:m.service
    readonly property string brand:({whatsapp:"WhatsApp",telegram:"Telegram",instagram:"Instagram"})[service]||""
    readonly property color brandColor:win.sectionColor(service)
    readonly property int unreadCount:(m.chats||[]).reduce(function(total,row){return total+(row.unread||0)},0)
    readonly property bool challenge:service==="instagram"&&m.stage==="challenge"
    readonly property bool secondFactor:m.stage==="code"||m.stage==="twofactor"
    property bool nativeLogin:false
    property bool contactsOnly:false
    readonly property bool webTelegram:service==="telegram"&&m.status!=="connected"&&!!(m.web&&m.web.telegramReady)
    readonly property var chatRows:webTelegram?m.web.telegramChats:(m.chats||[]).filter(function(row){return !root.contactsOnly||row.contact})
    onServiceChanged:contactsOnly=false
    property string lastQr:""
    onMChanged:{
        if(m.service==="whatsapp"&&m.qr)qrWindow.qrSource=m.qr;
        if(m.service==="whatsapp"&&m.status==="connected"){qrWindow.restoreWithKaito=false;qrWindow.hide();}
        if(!m.qr){lastQr="";return;}
        if(m.service==="whatsapp"&&lastQr===""&&win.s.level>1&&(win.s.tab==="whatsapp"||win.s.tab==="messengers")){
            lastQr=m.qr;Qt.callLater(function(){if(root.m.service==="whatsapp"&&root.m.stage==="qr"&&win.s.level>1)qrWindow.openBeside()})
        }
    }
    function official(){win.act("messenger_web_open",{service:service,url:service==="instagram"?"https://www.instagram.com/":""})}
    Window {
        id:qrWindow;objectName:"messengerQrWindow";width:300;height:300;color:"transparent";title:"WhatsApp · QR";flags:Qt.Tool|Qt.FramelessWindowHint|Qt.WindowStaysOnTopHint
        transientParent:pinned?null:win
        property bool pinned:false
        property bool manualPosition:false
        onPinnedChanged:{if(!pinned&&!expanded&&visible){restoreWithKaito=true;hide()}}
        property string qrSource:""
        property bool restoreWithKaito:false
        readonly property bool expanded:win.visible&&win.visibility!==Window.Minimized&&win.s.level>1
        onExpandedChanged:{if(!expanded&&visible&&!pinned){restoreWithKaito=true;hide()}else if(expanded&&restoreWithKaito){restoreWithKaito=false;openBeside()}}
        function openBeside(){if(!qrSource)return;if(!manualPosition){x=Math.max(win.screen.virtualX,Math.min(win.x-win.width/2-width/2-12,win.screen.virtualX+Screen.desktopAvailableWidth-width));y=win.y;}show();raise();requestActivate()}
        onVisibleChanged:{win.dialogOpen=visible;win.act("side_windows_layout",{})}
        onClosing:function(event){event.accepted=false;restoreWithKaito=false;hide()}
        Rectangle { anchors.fill:parent;color:"#17191f";radius:18;border.color:win.line
            MouseArea { anchors.fill:parent;onPressed:{qrWindow.manualPosition=true;qrWindow.startSystemMove()} }
            Rectangle { anchors.fill:parent;anchors.margins:24;color:"white";radius:8
                Image { objectName:"largeMessengerQr";anchors.fill:parent;anchors.margins:12;source:qrWindow.qrSource;fillMode:Image.PreserveAspectFit;smooth:false;cache:false }
            }
            ActionButton { anchors.right:parent.right;anchors.top:parent.top;width:22;height:22;symbol:"close";text:win.t("Жасыру","Скрыть","Hide");onClicked:{qrWindow.restoreWithKaito=false;qrWindow.hide()} }
            ActionButton { anchors.left:parent.left;anchors.top:parent.top;width:22;height:22;symbol:"pin";primary:qrWindow.pinned;text:win.t("Бекіту","Закрепить","Pin");onClicked:{qrWindow.pinned=!qrWindow.pinned;qrWindow.restoreWithKaito=false;if(qrWindow.pinned)qrWindow.manualPosition=true} }
        }
    }
    ColumnLayout { visible:root.service==="instagram";anchors.fill:parent;anchors.margins:10;spacing:6
        RowLayout { Layout.fillWidth:true
            Text { text:"Instagram";color:"white";font.pixelSize:21;font.weight:Font.DemiBold;Layout.fillWidth:true;TapHandler { onTapped:root.official() } }
            ActionButton { symbol:"heart";contentItem:Icon { name:"heart";color:"white" } text:win.t("Хабарландырулар","Уведомления","Notifications");onClicked:win.act("messenger_notifications",{service:"instagram"}) }
            ActionButton { symbol:"instagram_dm";contentItem:Icon { name:"instagram_dm";color:"white" } text:"Direct";onClicked:win.act("messenger_web_open",{service:"instagram",url:"https://www.instagram.com/direct/inbox/"}) }
        }
        ListView { visible:!root.m.web||root.m.web.instagramMode!=="notifications";objectName:"instagramStories";Layout.fillWidth:true;Layout.preferredHeight:72;orientation:ListView.Horizontal;spacing:10;clip:true;model:root.m.web?root.m.web.stories:[]
            delegate:Item { required property var modelData;width:58;height:70
                Rectangle { width:54;height:54;radius:27;color:"transparent";border.width:modelData.ring?0:2;border.color:"#343a40"
                    Image { anchors.fill:parent;source:modelData.ring||"";fillMode:Image.PreserveAspectFit }
                    Rectangle { id:avatarMask;anchors.fill:parent;anchors.margins:5;radius:width/2;visible:false;layer.enabled:true }
                    Image { id:storyImage;objectName:"storyAvatar";readonly property bool ready:status===Image.Ready;anchors.fill:parent;anchors.margins:5;source:modelData.cover;sourceSize:Qt.size(88,88);fillMode:Image.PreserveAspectCrop;asynchronous:true;layer.enabled:true;layer.effect:MultiEffect { maskEnabled:true;maskSource:avatarMask } }
                    Text { anchors.centerIn:parent;visible:!storyImage.ready;text:(modelData.name||"?").slice(0,1).toUpperCase();color:win.ink;font.pixelSize:18 }
                }
                Text { y:56;width:58;text:modelData.name;elide:Text.ElideRight;color:win.ink;font.pixelSize:9;horizontalAlignment:Text.AlignHCenter }
                TapHandler { onTapped:win.act("messenger_story",{service:"instagram",key:modelData.key,url:modelData.url}) }
            }
            Text { anchors.centerIn:parent;visible:parent.count===0;width:parent.width;text:root.m.web&&root.m.web.loading?win.t("Стористер жүктелуде…","Загрузка сторис…","Loading stories…"):win.t("Сторис әзірге жоқ. Жаңартыңыз немесе аккаунтқа кіріңіз.","Сторис пока нет. Обновите или войдите в аккаунт.","No stories yet. Refresh or sign in.");wrapMode:Text.Wrap;color:win.muted;font.pixelSize:12 }
        }
        ListView { visible:root.m.web&&root.m.web.instagramMode==="notifications";Layout.fillWidth:true;Layout.fillHeight:true;clip:true;model:root.m.web?root.m.web.notifications:[];spacing:7
            delegate:Text { required property var modelData;width:ListView.view.width;text:modelData.text;textFormat:Text.PlainText;color:"white";wrapMode:Text.Wrap;font.pixelSize:12 }
            Text { visible:parent.count===0;anchors.centerIn:parent;text:win.t("Хабарландырулар жүктелуде…","Загрузка уведомлений…","Loading notifications…");color:win.muted }
        }
        Item { visible:!root.m.web||root.m.web.instagramMode!=="notifications";Layout.fillHeight:true }
    }
    Popup { id:tones;width:180;padding:8;x:root.width-width-8;y:42;onVisibleChanged:win.dialogOpen=visible
        background:Rectangle { radius:16;color:win.raised;border.color:win.line }
        contentItem:Column { spacing:4
            Repeater { model:[{id:"short",label:win.t("Қысқа","Кратко","Short")},{id:"friendly",label:win.t("Достық","Дружелюбно","Friendly")},{id:"formal",label:win.t("Ресми","Официально","Formal")}]
                ActionButton { required property var modelData;width:164;symbol:"pen";iconOnly:false;text:modelData.label;onClicked:{tones.close();win.act("reply_draft",{service:root.service,tone:modelData.id})} }
            }
        }
    }
    function send(){if(!m.busy&&reply.text.trim().length)win.act("messenger_send",{service:service,chat:m.chat,text:reply.text})}
    function connect(){win.act("messenger_connect",{service:service,api_id:api.text,api_hash:hash.text,phone:service==="telegram"?user.text:"",username:service==="instagram"?user.text:"",password:password.text,code:code.text});password.clear();code.clear()}
    Rectangle { visible:root.service!=="instagram";x:1;y:1;width:parent.width-2;height:72;radius:21;gradient:Gradient { GradientStop { position:0;color:win.tint(root.brandColor,0.11) } GradientStop { position:1;color:"transparent" } } }
    ColumnLayout { visible:root.service!=="instagram";anchors.fill:parent;anchors.margins:10;spacing:7
        RowLayout { Layout.fillWidth:true;spacing:7
            ActionButton { visible:!!m.chat;width:25;height:25;symbol:"back";text:win.tr("messenger_list");enabled:!m.busy;onClicked:win.act("messenger_list",{service:service}) }
            Rectangle { width:28;height:28;radius:10;color:win.tint(root.brandColor,0.16)
                Icon { anchors.centerIn:parent;name:root.service;width:17;height:17;color:root.brandColor }
            }
            Text { text:m.chat?m.title:root.brand;Layout.fillWidth:true;elide:Text.ElideRight;color:win.ink;font.weight:Font.DemiBold;font.pixelSize:13;textFormat:Text.PlainText }
            ActionButton { visible:!!m.chat;width:27;height:27;symbol:"pen";text:win.t("Жауап жобасы","Черновик ответа","Draft reply");enabled:!win.s.busy&&!win.s.study.busy;onClicked:tones.open() }
            ActionButton { visible:!!m.chat;width:27;height:27;symbol:"heart";text:win.t("Маңызды чат","Важный чат","Important chat");primary:(win.s.focusImportantChats||[]).indexOf(service+":"+m.chat)>=0;onClicked:win.act("focus_chat",{service:service,chat:m.chat}) }
            Rectangle { width:6;height:6;radius:3;color:m.busy?win.caution:m.status==="connected"?win.positive:m.error?win.negative:win.muted }
            Text { visible:!m.chat&&root.unreadCount>0;text:root.unreadCount;horizontalAlignment:Text.AlignRight;color:root.brandColor;font.pixelSize:11;font.weight:Font.DemiBold }
            ActionButton { visible:service==="whatsapp"&&m.status==="connected"&&!m.chat;width:27;height:27;symbol:"person";primary:root.contactsOnly;text:win.t("Сақталған контактілер","Сохранённые контакты","Saved contacts");onClicked:root.contactsOnly=!root.contactsOnly }
            ActionButton { width:27;height:27;symbol:"refresh";text:win.tr("refresh");accent:root.brandColor;tinted:true;enabled:!m.busy&&!(m.retryAfter>0);onClicked:win.act("messenger_refresh",{service:service}) }
            ActionButton { visible:service!=="telegram";width:27;height:27;symbol:"external";text:win.t("Толық нұсқа · QR және контактілер","Полная версия · QR и контакты","Full view · QR and contacts");onClicked:root.official() }
            ActionButton { visible:m.status==="connected";width:27;height:27;symbol:"close";text:win.tr("disconnect");enabled:!m.busy;onClicked:win.act("messenger_disconnect",{service:service}) }
        }
        Text { visible:!!m.error&&!m.help;Layout.fillWidth:true;text:win.tr(m.error);color:win.negative;wrapMode:Text.Wrap;font.pixelSize:11 }
        ScrollView { id:loginScroll;visible:m.status!=="connected"&&!root.webTelegram;Layout.fillWidth:true;Layout.fillHeight:true;clip:true
            ColumnLayout { width:loginScroll.availableWidth;spacing:7
                Text { Layout.fillWidth:true;text:service==="telegram"&&!root.nativeLogin?win.t("Телефонда Telegram → Баптаулар → Құрылғылар. Келесі терезедегі QR-кодты сканерлеңіз.","На телефоне: Telegram → Настройки → Устройства. Отсканируйте QR в соседнем окне.","On your phone: Telegram → Settings → Devices. Scan the QR in the side window."):m.help||win.tr(service==="whatsapp"?"messenger_wa_login":service==="telegram"?"messenger_tg_login":"messenger_ig_login");color:win.muted;wrapMode:Text.Wrap;font.pixelSize:11;lineHeight:1.13 }
                ActionButton { visible:service==="telegram";Layout.fillWidth:true;iconOnly:false;symbol:"telegram";text:win.t("QR арқылы кіру","Войти по QR-коду","Sign in with QR");primary:true;onClicked:root.official() }
                Rectangle { visible:service==="whatsapp"&&!!m.qr;Layout.preferredWidth:110;Layout.preferredHeight:110;Layout.alignment:Qt.AlignHCenter;radius:12;color:"white"
                    Image { anchors.fill:parent;anchors.margins:7;source:service==="whatsapp"?m.qr:"";fillMode:Image.PreserveAspectFit }
                    TapHandler { onTapped:qrWindow.openBeside() }
                }
                ActionButton { visible:service==="whatsapp"&&!!m.qr;iconOnly:false;symbol:"plus";text:win.t("QR үлкейту","Увеличить QR","Enlarge QR");onClicked:qrWindow.openBeside() }
                ActionButton { visible:service==="telegram";symbol:"settings";text:win.t("API арқылы қосылу","Подключение через API","Connect with API");onClicked:root.nativeLogin=!root.nativeLogin }
                GridLayout { visible:service!=="whatsapp"&&!root.challenge&&(service!=="telegram"||root.nativeLogin);Layout.fillWidth:true;columns:2;columnSpacing:6;rowSpacing:5
                    RoundedField { id:api;visible:service==="telegram"&&m.stage==="login";Layout.fillWidth:true;implicitHeight:32;placeholderText:"API ID";inputMethodHints:Qt.ImhDigitsOnly;selectByMouse:true }
                    RoundedField { id:hash;visible:api.visible;Layout.fillWidth:true;implicitHeight:32;placeholderText:"API hash";echoMode:TextInput.Password;selectByMouse:true }
                    RoundedField { id:user;visible:m.stage==="login"||(!root.secondFactor&&!root.challenge&&service==="instagram");Layout.fillWidth:true;implicitHeight:32;placeholderText:service==="telegram"?"+7…":win.tr("messenger_username");selectByMouse:true }
                    RoundedField { id:password;visible:(service==="instagram"&&!root.secondFactor&&!root.challenge)||m.stage==="password";Layout.fillWidth:true;implicitHeight:32;placeholderText:win.tr("messenger_password");echoMode:TextInput.Password;selectByMouse:true }
                    RoundedField { id:code;visible:root.secondFactor;Layout.fillWidth:true;Layout.columnSpan:2;implicitHeight:32;placeholderText:win.tr("messenger_code");selectByMouse:true;onAccepted:root.connect() }
                }
                Text { visible:root.secondFactor&&!m.help;Layout.fillWidth:true;text:win.tr("messenger_challenge");wrapMode:Text.Wrap;color:win.muted;font.pixelSize:11 }
                RowLayout { Layout.fillWidth:true;spacing:5
                    ActionButton { visible:!root.challenge&&(service!=="telegram"||root.nativeLogin);iconOnly:false;symbol:"link";text:win.tr("connect");accent:root.brandColor;primary:true;enabled:!m.busy&&!(m.retryAfter>0);onClicked:root.connect() }
                    ActionButton { visible:root.challenge;iconOnly:false;symbol:"refresh";text:win.t("Қайта тексеру","Проверить снова","Try again");accent:root.brandColor;primary:true;enabled:!m.busy&&!(m.retryAfter>0);onClicked:win.act("messenger_refresh",{service:service}) }
                    ActionButton { visible:root.challenge||root.secondFactor&&service==="instagram";symbol:"external";text:win.t("Instagram-да тексеру","Проверить в Instagram","Open Instagram");onClicked:Qt.openUrlExternally("https://www.instagram.com/") }
                    Text { visible:m.retryAfter>0;text:Math.max(0,m.retryAfter||0)+" s";color:win.muted;font.pixelSize:11 }
                    Item { Layout.fillWidth:true }
                }
            }
        }
        ListView { id:chats;objectName:"nativeChatList";visible:(m.status==="connected"||root.webTelegram)&&!m.chat;Layout.fillWidth:true;Layout.fillHeight:true;clip:true;spacing:4;model:root.chatRows
            delegate:Rectangle { required property var modelData;width:chats.width-4;height:54;clip:true;radius:14;color:chatHover.hovered?win.tint(root.brandColor,0.16):modelData.unread>0?win.tint(root.brandColor,0.08):win.surface
                Behavior on color { ColorAnimation { duration:win.s.reduceMotion?0:130 } }
                HoverHandler { id:chatHover }
                RowLayout { anchors.fill:parent;anchors.leftMargin:8;anchors.rightMargin:10;spacing:8
                    Rectangle { Layout.preferredWidth:29;Layout.preferredHeight:29;radius:11;color:win.tint(root.brandColor,0.16)
                        Text { anchors.centerIn:parent;text:(modelData.name||"?").slice(0,2).toUpperCase();color:root.brandColor;font.pixelSize:10;font.weight:Font.DemiBold;textFormat:Text.PlainText }
                    }
                    ColumnLayout { Layout.fillWidth:true;spacing:2
                        Text { text:(modelData.name||"").replace(/[\r\n]+/g," ");maximumLineCount:1;clip:true;color:win.ink;font.pixelSize:12;font.weight:Font.DemiBold;Layout.fillWidth:true;elide:Text.ElideRight;textFormat:Text.PlainText }
                        Text { text:(modelData.preview||"").replace(/[\r\n]+/g," ");maximumLineCount:1;clip:true;color:win.muted;Layout.fillWidth:true;elide:Text.ElideRight;font.pixelSize:11;textFormat:Text.PlainText }
                    }
                    Rectangle { visible:modelData.unread>0;Layout.preferredWidth:Math.max(19,unreadLabel.implicitWidth+11);Layout.preferredHeight:19;radius:9.5;color:win.tint(root.brandColor,0.2)
                        Text { id:unreadLabel;anchors.centerIn:parent;text:modelData.unread;color:root.brandColor;font.pixelSize:10;font.weight:Font.DemiBold }
                    }
                }
                TapHandler { onTapped:win.act(root.webTelegram?"messenger_web_chat":"messenger_chat",{service:service,id:modelData.id}) }
            }
            footer:ActionButton { visible:root.webTelegram;height:visible?30:0;symbol:"down";text:win.t("Тағы чаттар","Ещё чаты","More chats");onClicked:win.act("messenger_web_more",{service:root.service}) }
            Text { anchors.centerIn:parent;visible:chats.count===0;text:win.tr("messenger_no_chats");color:win.muted;font.pixelSize:12 }
            ScrollBar.vertical:SlimScrollBar {}
        }
        ListView { id:messages;objectName:"nativeMessages";visible:(m.status==="connected"||root.webTelegram)&&!!m.chat;Layout.fillWidth:true;Layout.fillHeight:true;clip:true;spacing:7;model:m.messages
            onCountChanged:Qt.callLater(function(){messages.positionViewAtEnd()})
            delegate:Item { required property var modelData;width:messages.width-3;height:bubble.height
                Rectangle { id:bubble;x:modelData.mine?parent.width-width:0;width:Math.min(parent.width-24,content.implicitWidth+24);height:content.implicitHeight+16;radius:15;color:modelData.mine?win.tint(root.brandColor,0.18):win.surface;border.color:modelData.mine?win.tint(root.brandColor,0.13):"transparent"
                    Text { id:content;x:12;y:8;width:Math.min(implicitWidth,messages.width-48);text:modelData.text;color:win.ink;font.pixelSize:13;lineHeight:1.16;wrapMode:Text.Wrap;textFormat:Text.PlainText }
                }
            }
            ScrollBar.vertical:SlimScrollBar {}
        }
        Rectangle { visible:(m.status==="connected"||root.webTelegram)&&!!m.chat;Layout.fillWidth:true;implicitHeight:38;radius:18;color:win.surface;border.color:reply.activeFocus?win.tint(root.brandColor,0.65):win.line
            Behavior on border.color { ColorAnimation { duration:win.s.reduceMotion?0:140 } }
            RowLayout { anchors.fill:parent;anchors.leftMargin:10;anchors.rightMargin:4;spacing:2
                RoundedField { id:reply;objectName:"nativeMessengerReply";Layout.fillWidth:true;implicitHeight:32;leftPadding:3;rightPadding:3;background:null;color:win.ink;placeholderText:win.tr("messenger_reply_hint");placeholderTextColor:win.muted;font.pixelSize:12;selectByMouse:true;maximumLength:4000;enabled:!m.busy||m.operation==="poll";text:m.draft;onTextEdited:win.act("messenger_draft",{service:service,text:text});onAccepted:root.send() }
                ActionButton { width:30;height:30;symbol:"send";text:win.tr("send");accent:root.brandColor;primary:reply.text.trim().length>0;enabled:!m.busy&&reply.text.trim().length>0;onClicked:root.send() }
            }
        }
    }
}
