import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
ColumnLayout {
    id:root;objectName:"phonePairingPage";spacing:7
    readonly property var state:B.phone.state
    function t(kk,ru,en){return win.s.language==="kk"?kk:win.s.language==="ru"?ru:en}
    RowLayout { Layout.fillWidth:true
        Text { text:root.t("Телефонмен байланыс","Связь с телефоном","Phone link");color:win.ink;font.pixelSize:14;font.weight:Font.DemiBold;Layout.fillWidth:true }
        ActionButton { visible:root.state.enabled;symbol:"refresh";text:root.t("Жаңа QR","Новый QR","New QR");onClicked:B.phone.refreshPair() }
        ActionButton { iconOnly:false;primary:!root.state.enabled;symbol:root.state.enabled?"stop":"link";text:root.state.enabled?win.tr("stop"):root.state.starting?win.tr("working"):root.t("Қосу","Подключить","Connect");enabled:!root.state.starting;onClicked:root.state.enabled?B.phone.stop():B.phone.start("") }
    }
    ScrollView { id:scroll;Layout.fillWidth:true;Layout.fillHeight:true;Layout.minimumHeight:0;clip:true;ScrollBar.horizontal.policy:ScrollBar.AlwaysOff
        ColumnLayout { width:scroll.availableWidth-5;spacing:8
            Text { visible:!root.state.enabled;text:root.state.error?root.t("Wi-Fi желісін тексеріңіз. Байланыс ашылмады.","Проверьте локальную сеть Wi-Fi. Не удалось открыть связь.","Check your local Wi-Fi network. The link could not start."):root.t("Телефон мен компьютер бір Wi-Fi желісінде болсын. Қосқанда ғана жергілікті байланыс ашылады.","Телефон и компьютер должны быть в одной сети Wi-Fi. Связь открывается только после нажатия «Подключить».","Use the same Wi-Fi network on your phone and computer. The local link starts only when you press Connect.");color:win.muted;font.pixelSize:12;wrapMode:Text.Wrap;Layout.fillWidth:true }
            Repeater { model:root.state.pending
                Rectangle { required property var modelData;Layout.fillWidth:true;Layout.preferredHeight:content.implicitHeight+18;radius:16;color:win.raised;border.color:win.line
                    ColumnLayout { id:content;anchors.left:parent.left;anchors.right:parent.right;anchors.top:parent.top;anchors.margins:9;spacing:5
                        RowLayout { Layout.fillWidth:true
                            Text { text:modelData.kind==="pair"?root.t("Телефонды қосу","Подключить телефон","Pair phone"):modelData.kind==="file"?root.t("Файлды қабылдау","Принять файл","Receive file"):modelData.kind==="command"?root.t("Бұйрықты орындау","Выполнить команду","Run command"):root.t("Мәтінді қабылдау","Принять текст","Receive text");color:win.ink;font.pixelSize:12;font.weight:Font.DemiBold;Layout.fillWidth:true }
                            ActionButton { symbol:"close";text:root.t("Бас тарту","Отклонить","Decline");onClicked:B.phone.decide(modelData.id,false) }
                            ActionButton { symbol:"check";primary:true;text:root.t("Растау","Разрешить","Approve");onClicked:B.phone.decide(modelData.id,true) }
                        }
                        Text { text:modelData.kind==="pair"?(modelData.name+" · "+modelData.peer+" · "+modelData.code):modelData.kind==="file"?(modelData.name+" · "+Math.ceil(modelData.size/1024)+" KB · "+modelData.device):modelData.text;color:win.ink;font.pixelSize:12;wrapMode:Text.Wrap;Layout.fillWidth:true;textFormat:Text.PlainText }
                        Text { visible:modelData.kind==="pair";text:root.t("Код телефонда да бірдей болуы керек.","Код на телефоне должен совпадать.","The code must match the one on your phone.");color:win.muted;font.pixelSize:11;wrapMode:Text.Wrap;Layout.fillWidth:true }
                    }
                }
            }
            RowLayout { visible:root.state.enabled&&root.state.expires>0;Layout.fillWidth:true;spacing:12
                Rectangle { Layout.preferredWidth:142;Layout.preferredHeight:142;radius:12;color:"white"
                    Image { anchors.fill:parent;anchors.margins:5;source:root.state.qr;fillMode:Image.PreserveAspectFit;smooth:false;cache:false }
                }
                ColumnLayout { Layout.fillWidth:true
                    Text { text:root.t("Камерамен QR ашыңыз","Откройте QR камерой","Scan with your phone camera");color:win.ink;font.pixelSize:13;font.weight:Font.DemiBold;Layout.fillWidth:true;wrapMode:Text.Wrap }
                    Text { text:root.t("Бір рет · ","Один раз · ","One use · ")+Math.ceil(root.state.expires/60)+root.t(" мин"," мин"," min");color:win.muted;font.pixelSize:11 }
                    Text { text:root.t("HTTPS сертификаты жергілікті. Браузер ескертуі шықса, төмендегі SHA-256 ізін салыстырыңыз.","HTTPS-сертификат локальный. Если браузер предупредит, сравните отпечаток SHA-256 ниже.","The HTTPS certificate is local. If your browser warns, compare its SHA-256 fingerprint below.");color:win.muted;font.pixelSize:11;Layout.fillWidth:true;wrapMode:Text.Wrap }
                }
            }
            Text { visible:root.state.enabled&&root.state.expires===0;text:root.t("Жаңа телефон үшін жоғарғы ↻ белгішесін басыңыз.","Для нового телефона нажмите ↻ сверху.","Use ↻ above to pair another phone.");color:win.muted;font.pixelSize:12;Layout.fillWidth:true;wrapMode:Text.Wrap }
            RoundedCombo { visible:root.state.enabled&&root.state.addresses.length>1;Layout.fillWidth:true;model:root.state.addresses;onActivated:B.phone.start(currentText) }
            Text { visible:root.state.enabled;text:root.state.url.split("/#")[0];color:win.muted;font.pixelSize:11;Layout.fillWidth:true;wrapMode:Text.Wrap }
            TextEdit { visible:root.state.enabled;text:"SHA-256 · "+root.state.fingerprint;color:win.muted;font.pixelSize:10;readOnly:true;selectByMouse:true;wrapMode:TextEdit.WrapAnywhere;Layout.fillWidth:true;Layout.preferredHeight:contentHeight;textFormat:TextEdit.PlainText }
            Repeater { model:root.state.devices
                RowLayout { required property var modelData;Layout.fillWidth:true
                    Icon { name:"link";color:win.ink;width:17;height:17 }
                    Text { text:modelData.name+" · "+modelData.peer;color:win.ink;font.pixelSize:12;Layout.fillWidth:true;elide:Text.ElideRight;textFormat:Text.PlainText }
                    ActionButton { symbol:"close";text:root.t("Ажырату","Отключить","Revoke");onClicked:B.phone.revoke(modelData.id) }
                }
            }
            Text { visible:root.state.enabled;text:root.t("Әр мәтін, бұйрық және файл компьютерде жеке расталады. Файлдар phone-inbox ішінде сақталады; өздігінен ашылмайды. Қосылмаса, Wi-Fi оқшаулауын және Windows желі рұқсатын тексеріңіз.","Каждый текст, команда и файл подтверждается на компьютере. Файлы сохраняются в phone-inbox и не открываются автоматически. Если связи нет, проверьте изоляцию Wi-Fi и сетевое разрешение Windows.","Approve each text, command and file on your computer. Files go to phone-inbox and never open automatically. If connection fails, check Wi-Fi isolation and Windows network permission.");color:win.muted;font.pixelSize:11;Layout.fillWidth:true;wrapMode:Text.Wrap }
        }
    }
}
