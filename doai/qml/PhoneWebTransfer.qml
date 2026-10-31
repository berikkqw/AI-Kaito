import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
ColumnLayout {
    id:root;objectName:"phonePairingPage";spacing:8
    readonly property var state:B.phone.state
    readonly property color accent:win.sectionColor("phone")
    property bool showQr:false
    property bool showCertificate:false
    function t(kk,ru,en){return win.s.language==="kk"?kk:win.s.language==="ru"?ru:en}
    RowLayout { Layout.fillWidth:true;spacing:8
        Rectangle { width:32;height:32;radius:12;color:win.tint(root.accent,0.13)
            Icon { anchors.centerIn:parent;name:"phone";color:root.accent;width:21;height:21 }
            Rectangle { anchors.right:parent.right;anchors.top:parent.top;width:7;height:7;radius:4;color:root.state.onlineCount>0?"#6ADBA5":win.muted;border.color:win.surface;border.width:1 }
        }
        Text { text:root.t("Телефон","Телефон","Phone");color:win.ink;font.pixelSize:14;font.weight:Font.DemiBold;Layout.fillWidth:true }
        ActionButton { visible:root.state.enabled;symbol:"refresh";accent:root.accent;text:root.t("Жаңа код","Новый код","New code");onClicked:B.phone.refreshPair() }
        ActionButton { iconOnly:false;primary:!root.state.enabled;accent:root.accent;symbol:root.state.enabled?"stop":"link";text:root.state.enabled?win.tr("stop"):root.state.starting?win.tr("working"):root.t("Қосу","Подключить","Connect");enabled:!root.state.starting;onClicked:root.state.enabled?B.phone.stop():B.phone.start("") }
    }
    ScrollView { id:scroll;Layout.fillWidth:true;Layout.fillHeight:true;Layout.minimumHeight:0;clip:true;ScrollBar.horizontal.policy:ScrollBar.AlwaysOff
        ColumnLayout { width:scroll.availableWidth-5;spacing:9
            Text { visible:!root.state.enabled;text:root.state.error?root.t("Байланыс ашылмады. Телефон мен компьютердің Wi-Fi желісін тексеріңіз.","Не удалось открыть связь. Проверьте Wi-Fi телефона и компьютера.","Could not start the link. Check your phone and computer Wi-Fi."):root.t("iPhone мен компьютерді бір Wi-Fi желісіне немесе iPhone хотспотына қосыңыз. Содан кейін «Қосу» басыңыз.","Подключите iPhone и компьютер к одной сети Wi-Fi или точке доступа iPhone. Затем нажмите «Подключить».","Use the same Wi-Fi network or your iPhone hotspot, then press Connect.");color:win.muted;font.pixelSize:12;wrapMode:Text.Wrap;Layout.fillWidth:true }
            Repeater { model:root.state.pending
                Rectangle { required property var modelData;Layout.fillWidth:true;Layout.preferredHeight:content.implicitHeight+20;radius:16;color:win.tint(root.accent,0.08);border.color:win.tint(root.accent,0.25)
                    ColumnLayout { id:content;anchors.left:parent.left;anchors.right:parent.right;anchors.top:parent.top;anchors.margins:10;spacing:6
                        RowLayout { Layout.fillWidth:true
                            Text { text:modelData.kind==="pair"?root.t("Қосылуға рұқсат","Разрешить подключение","Approve pairing"):modelData.kind==="file"?root.t("Файлды қабылдау","Принять файл","Receive file"):modelData.kind==="command"?root.t("Бұйрықты орындау","Выполнить команду","Run command"):root.t("Мәтінді қабылдау","Принять текст","Receive text");color:win.ink;font.pixelSize:12;font.weight:Font.DemiBold;Layout.fillWidth:true;wrapMode:Text.Wrap }
                            ActionButton { symbol:"close";text:root.t("Бас тарту","Отклонить","Decline");onClicked:B.phone.decide(modelData.id,false) }
                            ActionButton { symbol:"check";primary:true;accent:root.accent;text:root.t("Растау","Разрешить","Approve");onClicked:B.phone.decide(modelData.id,true) }
                        }
                        Text { text:modelData.kind==="pair"?(modelData.name+" · "+modelData.peer+" · "+modelData.code):modelData.kind==="file"?(modelData.name+" · "+Math.ceil(modelData.size/1024)+" KB · "+modelData.device):modelData.text;color:win.ink;font.pixelSize:12;wrapMode:Text.Wrap;Layout.fillWidth:true;textFormat:Text.PlainText }
                        Text { visible:modelData.kind==="pair";text:root.t("Растау коды телефонда да осындай болуы керек.","Код подтверждения на телефоне должен совпадать.","The approval code on your phone must match.");color:win.muted;font.pixelSize:11;wrapMode:Text.Wrap;Layout.fillWidth:true }
                    }
                }
            }
            Rectangle { visible:root.state.enabled;Layout.fillWidth:true;Layout.preferredHeight:pairContent.implicitHeight+24;radius:18;color:win.raised;border.color:win.tint(root.accent,0.2)
                ColumnLayout { id:pairContent;anchors.left:parent.left;anchors.right:parent.right;anchors.top:parent.top;anchors.margins:12;spacing:8
                    Text { text:root.t("Safari-де осы мекенжайды ашыңыз","Откройте этот адрес в Safari","Open this address in Safari");color:win.ink;font.pixelSize:12;font.weight:Font.Medium;Layout.fillWidth:true;wrapMode:Text.Wrap }
                    RowLayout { Layout.fillWidth:true
                        TextEdit { text:root.state.address;color:root.accent;font.pixelSize:12;readOnly:true;selectByMouse:true;wrapMode:TextEdit.WrapAnywhere;Layout.fillWidth:true;Layout.preferredHeight:contentHeight;textFormat:TextEdit.PlainText }
                        ActionButton { symbol:"clipboard";accent:root.accent;text:root.t("Мекенжайды көшіру","Копировать адрес","Copy address");onClicked:B.phone.copyAddress() }
                    }
                    RowLayout { visible:root.state.expires>0;Layout.fillWidth:true;spacing:12
                        Text { text:root.state.pairCode;color:root.accent;font.pixelSize:29;font.letterSpacing:5;font.weight:Font.Medium }
                        Text { text:root.t("Бір реттік код\n","Одноразовый код\n","One-time code\n")+Math.ceil(root.state.expires/60)+root.t(" мин"," мин"," min");color:win.muted;font.pixelSize:11;Layout.fillWidth:true }
                        ActionButton { symbol:root.showQr?"close":"camera";accent:root.accent;text:root.showQr?root.t("QR жабу","Скрыть QR","Hide QR"):root.t("QR көрсету","Показать QR","Show QR");onClicked:root.showQr=!root.showQr }
                    }
                    Text { visible:root.state.expires===0;text:root.t("Тағы бір телефон қосу үшін ↻ басыңыз.","Нажмите ↻, чтобы подключить ещё один телефон.","Press ↻ to pair another phone.");color:win.muted;font.pixelSize:11;Layout.fillWidth:true;wrapMode:Text.Wrap }
                    Rectangle { visible:root.showQr&&root.state.expires>0;Layout.alignment:Qt.AlignHCenter;Layout.preferredWidth:138;Layout.preferredHeight:138;radius:12;color:"white"
                        Image { anchors.fill:parent;anchors.margins:6;source:parent.visible?root.state.qr:"";fillMode:Image.PreserveAspectFit;smooth:false;cache:false }
                    }
                    Text { text:root.t("Кодты енгізіп, қосылуды осы компьютерде растаңыз. Фотолар мен файлдарды телефоннан өзіңіз таңдап жібересіз.","Введите код и подтвердите связь на этом компьютере. Фото и файлы выбирайте и отправляйте с телефона.","Enter the code and approve pairing here. Choose photos and files on your phone to share them.");color:win.muted;font.pixelSize:11;Layout.fillWidth:true;wrapMode:Text.Wrap }
                }
            }
            Repeater { model:root.state.devices
                Rectangle { required property var modelData;Layout.fillWidth:true;Layout.preferredHeight:54;radius:15;color:win.raised
                    RowLayout { anchors.fill:parent;anchors.margins:10;spacing:9
                        Icon { name:"phone";color:root.accent;width:21;height:21 }
                        ColumnLayout { Layout.fillWidth:true;spacing:2
                            Text { text:modelData.name;color:win.ink;font.pixelSize:12;Layout.fillWidth:true;elide:Text.ElideRight;textFormat:Text.PlainText }
                            Text { text:modelData.online?root.t("Safari ашық · байланыста","Safari открыт · на связи","Safari open · connected"):root.t("Байланыс үшін Safari бетін ашыңыз","Откройте страницу в Safari для связи","Open the Safari page to reconnect");color:win.muted;font.pixelSize:10;Layout.fillWidth:true;elide:Text.ElideRight }
                        }
                        Rectangle { width:6;height:6;radius:3;color:modelData.online?"#6ADBA5":win.muted }
                        ActionButton { symbol:"close";text:root.t("Ажырату","Отключить","Revoke");onClicked:B.phone.revoke(modelData.id) }
                    }
                }
            }
            Repeater { model:root.state.received
                Rectangle { required property var modelData;Layout.fillWidth:true;Layout.preferredHeight:receivedContent.implicitHeight+18;radius:15;color:win.raised;border.color:win.line
                    ColumnLayout { id:receivedContent;anchors.left:parent.left;anchors.right:parent.right;anchors.top:parent.top;anchors.margins:9;spacing:6
                        Image { visible:!!modelData.preview;source:modelData.preview||"";Layout.fillWidth:true;Layout.preferredHeight:visible?110:0;sourceSize.width:320;sourceSize.height:220;fillMode:Image.PreserveAspectFit;asynchronous:true }
                        RowLayout { Layout.fillWidth:true
                            Icon { name:"notes";color:root.accent;width:18;height:18 }
                            Text { text:modelData.name+" · "+Math.ceil(modelData.size/1024)+" KB";color:win.ink;font.pixelSize:11;Layout.fillWidth:true;elide:Text.ElideMiddle;textFormat:Text.PlainText }
                            ActionButton { symbol:"external";text:root.t("Файлды ашу","Открыть файл","Open file");onClicked:B.phone.openReceived(modelData.id) }
                        }
                    }
                }
            }
            RoundedCombo { visible:root.state.enabled&&root.state.addresses.length>1;Layout.fillWidth:true;model:root.state.addresses;onActivated:B.phone.start(currentText) }
            RowLayout { visible:root.state.enabled;Layout.fillWidth:true
                Text { text:root.t("Жергілікті HTTPS байланысы","Локальное HTTPS-соединение","Local HTTPS connection");color:win.muted;font.pixelSize:11;Layout.fillWidth:true }
                ActionButton { symbol:"shield";text:root.t("Сертификатты тексеру","Проверить сертификат","Verify certificate");onClicked:root.showCertificate=!root.showCertificate }
            }
            TextEdit { visible:root.state.enabled&&root.showCertificate;text:root.t("Safari ескертуі шықса, сертификат ізін салыстырыңыз.\n","Если Safari показывает предупреждение, сравните отпечаток сертификата.\n","If Safari shows a warning, compare the certificate fingerprint.\n")+"SHA-256 · "+root.state.fingerprint;color:win.muted;font.pixelSize:10;readOnly:true;selectByMouse:true;wrapMode:TextEdit.WrapAnywhere;Layout.fillWidth:true;Layout.preferredHeight:contentHeight;textFormat:TextEdit.PlainText }
            Text { visible:root.state.enabled;text:root.t("Байланыс Safari беті ашық кезде көрінеді. Әр жіберілім осы жерде расталады. iPhone ішін немесе экранын Wi-Fi арқылы өздігінен көру мүмкін емес.","Связь видна, пока страница Safari открыта. Каждая передача подтверждается здесь. Содержимое и экран iPhone не открываются автоматически через Wi-Fi.","Presence appears while the Safari page is open. Each transfer needs approval here. Wi-Fi alone does not expose your iPhone contents or screen.");color:win.muted;font.pixelSize:10;Layout.fillWidth:true;wrapMode:Text.Wrap }
        }
    }
}
