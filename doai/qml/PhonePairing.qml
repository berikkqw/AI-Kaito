import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ColumnLayout {
    id:root;objectName:"phonePairingPage";spacing:7
    readonly property var state:B.iphone.state
    readonly property color accent:win.sectionColor("phone")
    property bool webTransfer:false
    property bool advanced:false
    property string mode:"overview"
    Connections { target:B.iphone;function onChanged(){if(!root.state.connected)root.mode="overview"} }
    function t(kk,ru,en){return win.s.language==="kk"?kk:win.s.language==="ru"?ru:en}
    function size(value){return value>=1073741824?(value/1073741824).toFixed(1)+" GB":value>=1048576?(value/1048576).toFixed(1)+" MB":Math.ceil(value/1024)+" KB"}
    function message(code){
        if(code==="device_missing")return t("iPhone табылмады. Құлыпты ашып, бір Wi-Fi желісін тексеріңіз. Wi-Fi байланысы бұрын қосылмаса, USB арқылы бір рет қосыңыз.","iPhone не найден. Разблокируйте его и проверьте общую Wi-Fi сеть. Если Wi-Fi-связь ещё не включена, подключите USB один раз.","No iPhone found. Unlock it and check the shared Wi-Fi network. If Wi-Fi connection is not enabled yet, connect USB once.")
        if(code==="apple_service_unavailable")return t("Apple Mobile Device қызметі қолжетімсіз. Apple Devices қолданбасын орнатып немесе қызметті іске қосыңыз.","Служба Apple Mobile Device недоступна. Установите Apple Devices или запустите службу.","Apple Mobile Device service is unavailable. Install Apple Devices or start its service.")
        if(code==="unpaired"||code==="trust_required")return t("Осы компьютерге сенімді байланыс қажет. USB жалғап, iPhone-да «Сену» басыңыз; бұрын сенген болсаңыз, құлыпты ашып қайта қосыңыз.","Нужна доверенная связь с этим компьютером. Подключите USB и нажмите «Доверять» на iPhone; если уже доверяли, разблокируйте и подключите снова.","This computer needs a trusted connection. Connect USB and tap Trust on iPhone; if already trusted, unlock it and reconnect.")
        if(code==="trust_declined")return t("iPhone қосылуға рұқсат бермеді.","iPhone отклонил подключение.","iPhone declined the connection.")
        if(code==="unlock_required")return t("iPhone құлпын ашып, қайта көріңіз.","Разблокируйте iPhone и повторите.","Unlock your iPhone and try again.")
        if(code==="dependency_missing")return t("iPhone модулі табылмады. Қолданбаның толық жинағын қайта орнатыңыз.","Модуль iPhone не найден. Переустановите полную сборку приложения.","The iPhone module is missing. Reinstall the full app bundle.")
        if(code==="timeout")return t("Байланыс уақыты бітті. iPhone құлпын және Wi-Fi желісін тексеріңіз.","Время подключения истекло. Проверьте блокировку iPhone и Wi-Fi.","Connection timed out. Check iPhone lock state and Wi-Fi.")
        if(code==="file_large")return t("Бір файлдың шегі — 256 MB.","Предел одного файла — 256 MB.","The per-file limit is 256 MB.")
        if(code==="invalid_address")return t("Телефонның жергілікті IP мекенжайын енгізіңіз.","Введите локальный IP-адрес телефона.","Enter the phone's local IP address.")
        if(code==="usb_required")return t("Бұл баптау үшін USB байланысы қажет.","Для этой настройки нужен USB.","This setting requires USB.")
        return t("Байланыс үзілді немесе файл қолжетімсіз. Құлыпты ашып, қайта көріңіз.","Связь прервалась или файл недоступен. Разблокируйте iPhone и повторите.","Connection was interrupted or the file is unavailable. Unlock iPhone and retry.")
    }
    RowLayout {
        Layout.fillWidth:true;spacing:8
        Rectangle { width:31;height:31;radius:12;color:win.tint(root.accent,.14)
            Icon { anchors.centerIn:parent;width:20;height:20;name:"phone";color:root.accent }
            Rectangle { anchors.right:parent.right;anchors.top:parent.top;width:7;height:7;radius:4;color:root.state.connected?"#68DDB1":win.muted;border.color:win.surface }
        }
        Text { Layout.fillWidth:true;text:root.webTransfer?root.t("Файл жіберу","Передача файлов","File transfer"):"iPhone";color:win.ink;font.pixelSize:14;font.weight:Font.DemiBold }
        Text { visible:root.state.busy&&!root.webTransfer;text:root.state.status==="pairing"?root.t("iPhone-да растаңыз…","Подтвердите на iPhone…","Confirm on iPhone…"):root.t("Қосылуда…","Подключение…","Connecting…");color:root.accent;font.pixelSize:11 }
        ActionButton { visible:!root.webTransfer;symbol:"refresh";accent:root.accent;enabled:!root.state.busy;text:root.t("Телефонды іздеу","Найти телефон","Find phone");onClicked:B.iphone.refresh() }
        ActionButton { visible:!root.webTransfer&&(root.state.connected||root.state.busy);symbol:"close";text:root.t("Ажырату","Отключить","Disconnect");onClicked:B.iphone.disconnect() }
        ActionButton { visible:root.webTransfer;symbol:"back";text:root.t("iPhone-ға оралу","К iPhone","Back to iPhone");onClicked:root.webTransfer=false }
    }
    Loader { visible:root.webTransfer;active:visible;Layout.fillWidth:true;Layout.fillHeight:true;source:"PhoneWebTransfer.qml" }
    ScrollView {
        id:scroll;visible:!root.webTransfer;Layout.fillWidth:true;Layout.fillHeight:true;Layout.minimumHeight:0;clip:true;ScrollBar.horizontal.policy:ScrollBar.AlwaysOff
        ColumnLayout {
            width:scroll.availableWidth-5;spacing:8
            Text { visible:!!root.state.error;Layout.fillWidth:true;text:root.message(root.state.error);color:win.ink;font.pixelSize:11;wrapMode:Text.Wrap }
            Rectangle {
                visible:root.state.connected&&root.mode==="overview";Layout.fillWidth:true;Layout.preferredHeight:overview.implicitHeight+22;radius:18;color:win.tint(root.accent,.07);border.color:win.tint(root.accent,.2)
                ColumnLayout {
                    id:overview;anchors.left:parent.left;anchors.right:parent.right;anchors.top:parent.top;anchors.margins:11;spacing:6
                    RowLayout {
                        Layout.fillWidth:true
                        ColumnLayout { Layout.fillWidth:true;spacing:2
                            Text { Layout.fillWidth:true;text:root.state.info.name||"iPhone";color:win.ink;font.pixelSize:15;font.weight:Font.DemiBold;elide:Text.ElideRight;textFormat:Text.PlainText }
                            Text { text:(root.state.info.model||"")+" · iOS "+(root.state.info.ios||"")+" · "+(root.state.info.transport==="Network"?"Wi-Fi":root.state.info.transport||"");color:win.muted;font.pixelSize:10 }
                        }
                        Text { visible:root.state.info.battery!==null&&root.state.info.battery!==undefined;text:(root.state.info.battery||0)+"%";color:root.accent;font.pixelSize:16;font.weight:Font.Medium }
                    }
                    Rectangle { visible:(root.state.info.totalBytes||0)>0;Layout.fillWidth:true;height:5;radius:3;color:win.tint(root.accent,.12)
                        Rectangle { height:parent.height;radius:3;width:parent.width*Math.max(0,Math.min(1,1-(root.state.info.freeBytes||0)/Math.max(1,root.state.info.totalBytes||1)));color:root.accent }
                    }
                    RowLayout { Layout.fillWidth:true
                        Text { visible:(root.state.info.totalBytes||0)>0;Layout.fillWidth:true;text:root.size(root.state.info.freeBytes||0)+root.t(" бос / "," свободно / "," free / ")+root.size(root.state.info.totalBytes||0);color:win.muted;font.pixelSize:10 }
                        ActionButton { symbol:"agents";accent:root.accent;text:root.t("Қолданбалар","Приложения","Apps");enabled:!root.state.busy;onClicked:{root.mode="apps";B.iphone.listApps()} }
                        ActionButton { symbol:"camera";iconOnly:false;accent:root.accent;text:"DCIM";enabled:!root.state.busy;onClicked:{root.mode="files";B.iphone.browse("/DCIM")} }
                        ActionButton { symbol:"folder";iconOnly:false;accent:root.accent;text:root.t("Файлдар","Файлы","Files");enabled:!root.state.busy;onClicked:{root.mode="files";B.iphone.browse("/")} }
                    }
                    ActionButton { visible:root.state.info.transport==="USB"&&root.state.info.wifiEnabled!==true;symbol:"link";iconOnly:false;accent:root.accent;text:root.t("Wi-Fi байланысына рұқсат беру","Разрешить связь по Wi-Fi","Enable Wi-Fi connection");enabled:!root.state.busy;onClicked:B.iphone.enableWifi() }
                    Text { visible:root.state.info.transport==="USB"&&root.state.info.wifiEnabled===true;Layout.fillWidth:true;text:root.t("Wi-Fi қосылған. Кабельді ажыратып, ортақ желіде ↻ басыңыз.","Wi-Fi включён. Отключите кабель и нажмите ↻ в общей сети.","Wi-Fi is enabled. Unplug the cable and press ↻ on the shared network.");color:root.accent;font.pixelSize:10;wrapMode:Text.Wrap }
                }
            }
            Repeater {
                model:root.state.connected?[]:root.state.devices
                Rectangle { required property var modelData;Layout.fillWidth:true;Layout.preferredHeight:48;radius:15;color:win.raised;border.color:win.tint(root.accent,.12)
                    RowLayout { anchors.fill:parent;anchors.margins:8;spacing:8
                        Icon { width:20;height:20;name:"phone";color:root.accent }
                        Text { Layout.fillWidth:true;text:modelData.name+" · "+(modelData.transport==="Network"?"Wi-Fi":modelData.transport);color:win.ink;font.pixelSize:12;elide:Text.ElideRight;textFormat:Text.PlainText }
                        ActionButton { visible:root.state.status==="trust"&&root.state.selected===modelData.id&&modelData.transport==="USB";symbol:"shield";text:root.t("iPhone-да сенімді растау","Подтвердить доверие на iPhone","Confirm trust on iPhone");enabled:!root.state.busy;onClicked:B.iphone.pairDevice(modelData.id) }
                        ActionButton { symbol:"link";primary:true;accent:root.accent;iconOnly:false;text:root.t("Қосу","Подключить","Connect");enabled:!root.state.busy;onClicked:B.iphone.connectDevice(modelData.id) }
                    }
                }
            }
            RowLayout { visible:root.state.connected&&root.mode!=="overview";Layout.fillWidth:true
                ActionButton { symbol:"phone";text:root.t("iPhone туралы","Об iPhone","iPhone overview");accent:root.accent;onClicked:root.mode="overview" }
                Text { Layout.fillWidth:true;text:root.mode==="apps"?root.t("Қолданбалар","Приложения","Apps"):root.t("Медиафайлдар","Медиафайлы","Media files");color:win.ink;font.pixelSize:12;font.weight:Font.Medium }
            }
            ColumnLayout { visible:root.state.connected&&root.mode==="files";Layout.fillWidth:true;spacing:3
                RowLayout { Layout.fillWidth:true
                    ActionButton { symbol:"back";enabled:!root.state.busy&&root.state.path!=="/";text:root.t("Артқа","Назад","Up");onClicked:{var path=root.state.path;B.iphone.browse(path.substring(0,path.lastIndexOf("/"))||"/")} }
                    Text { Layout.fillWidth:true;text:root.state.path;color:root.accent;font.pixelSize:11;elide:Text.ElideMiddle;textFormat:Text.PlainText }
                    ActionButton { symbol:"refresh";enabled:!root.state.busy;text:root.t("Жаңарту","Обновить","Refresh");onClicked:B.iphone.browse(root.state.path) }
                }
                Repeater { model:root.state.files
                    Rectangle { required property var modelData;Layout.fillWidth:true;Layout.preferredHeight:35;radius:11;color:fileHover.hovered?win.hoverFill:win.raised
                        HoverHandler { id:fileHover }
                        RowLayout { anchors.fill:parent;anchors.leftMargin:9;anchors.rightMargin:4;spacing:7
                            Icon { name:modelData.directory?"folder":"notes";width:16;height:16;color:modelData.directory?root.accent:win.muted }
                            Text { Layout.fillWidth:true;text:modelData.name;color:win.ink;font.pixelSize:11;elide:Text.ElideMiddle;textFormat:Text.PlainText }
                            Text { visible:!modelData.directory;text:root.size(modelData.size);color:win.muted;font.pixelSize:10 }
                            ActionButton { symbol:modelData.directory?"forward":"download";text:modelData.directory?root.t("Ашу","Открыть","Open"):root.t("Компьютерге сақтау","Сохранить на компьютер","Save to computer");enabled:!root.state.busy;accent:root.accent;onClicked:modelData.directory?B.iphone.browse(modelData.path):B.iphone.download(modelData.path) }
                        }
                    }
                }
                Text { visible:root.state.files.length===0&&!root.state.busy&&!root.state.error;Layout.fillWidth:true;text:root.t("Папка бос","Папка пуста","This folder is empty");color:win.muted;font.pixelSize:11 }
                RowLayout { visible:root.state.total>400;Layout.fillWidth:true
                    ActionButton { symbol:"back";text:root.t("Алдыңғы","Предыдущие","Previous");enabled:!root.state.busy&&root.state.offset>0;onClicked:B.iphone.browsePage(-1) }
                    Text { Layout.fillWidth:true;horizontalAlignment:Text.AlignHCenter;text:(root.state.offset+1)+"–"+Math.min(root.state.offset+400,root.state.total)+" / "+root.state.total;color:win.muted;font.pixelSize:10 }
                    ActionButton { symbol:"forward";text:root.t("Келесі","Следующие","Next");enabled:!root.state.busy&&root.state.offset+400<root.state.total;onClicked:B.iphone.browsePage(1) }
                }
            }
            Repeater { model:root.mode==="apps"&&root.state.connected?root.state.apps:[]
                Rectangle { required property var modelData;Layout.fillWidth:true;Layout.preferredHeight:32;radius:11;color:win.raised
                    RowLayout { anchors.fill:parent;anchors.leftMargin:9;anchors.rightMargin:9
                        Text { Layout.fillWidth:true;text:modelData.name;color:win.ink;font.pixelSize:11;elide:Text.ElideRight;textFormat:Text.PlainText }
                        Text { text:modelData.version;color:win.muted;font.pixelSize:10;textFormat:Text.PlainText }
                    }
                }
            }
            Repeater { model:root.state.downloads
                Rectangle { required property var modelData;Layout.fillWidth:true;Layout.preferredHeight:saved.implicitHeight+16;radius:14;color:win.raised
                    ColumnLayout { id:saved;anchors.left:parent.left;anchors.right:parent.right;anchors.top:parent.top;anchors.margins:8;spacing:4
                        Image { visible:!!modelData.preview;source:modelData.preview||"";Layout.fillWidth:true;Layout.preferredHeight:visible?100:0;sourceSize.width:400;sourceSize.height:200;fillMode:Image.PreserveAspectFit;asynchronous:true }
                        RowLayout { Layout.fillWidth:true
                            Icon { name:"check";width:16;height:16;color:root.accent }
                            Text { Layout.fillWidth:true;text:modelData.name;color:win.ink;font.pixelSize:11;elide:Text.ElideMiddle;textFormat:Text.PlainText }
                            ActionButton { symbol:"external";text:root.t("Сақталған файлды ашу","Открыть сохранённый файл","Open saved file");onClicked:B.iphone.openDownload(modelData.id) }
                        }
                    }
                }
            }
            Text { visible:!root.state.connected&&!root.state.error&&!root.state.devices.length;Layout.fillWidth:true;text:root.t("iPhone-ды осы Wi-Fi желісіне немесе компьютерді оның хотспотына қосыңыз. ↻ телефонды іздейді. Бұрын берілген USB сенімі қолданылады.","Подключите iPhone к этой Wi-Fi сети или компьютер к его точке доступа. ↻ найдёт телефон. Используется ранее выданное доверие USB.","Connect iPhone to this Wi-Fi network, or this computer to its hotspot. ↻ finds your phone using the existing USB trust.");color:win.muted;font.pixelSize:11;wrapMode:Text.Wrap }
            RowLayout { Layout.fillWidth:true
                Text { Layout.fillWidth:true;text:root.t("Apple рұқсат еткен медиафайлдар","Медиафайлы, доступные через Apple","Media files available through Apple");color:win.muted;font.pixelSize:10;elide:Text.ElideRight }
                ActionButton { symbol:"settings";text:root.t("Байланыс тәсілдері","Способы подключения","Connection options");onClicked:root.advanced=!root.advanced }
            }
            ColumnLayout { visible:root.advanced;Layout.fillWidth:true;spacing:5
                RowLayout { Layout.fillWidth:true
                    TextField { id:address;Layout.fillWidth:true;placeholderText:root.t("iPhone IP мекенжайы","IP-адрес iPhone","iPhone IP address");color:win.ink;selectionColor:root.accent;font.pixelSize:11;selectByMouse:true;background:Rectangle{radius:11;color:win.raised;border.color:win.line} onAccepted:B.iphone.connectAddress(text) }
                    ActionButton { symbol:"link";accent:root.accent;enabled:!root.state.busy;text:root.t("IP арқылы қосылу","Подключить по IP","Connect by IP");onClicked:B.iphone.connectAddress(address.text) }
                }
                Text { Layout.fillWidth:true;text:root.t("Хотспот iOS қызметтерін бұғаттаса, ортақ Wi-Fi немесе USB қолданыңыз. Бұл бөлім экранды басқармайды және қолданбалардың жеке деректерін ашпайды.","Если хотспот блокирует службы iOS, используйте общую Wi-Fi сеть или USB. Этот раздел не управляет экраном и не открывает приватные данные приложений.","If the hotspot blocks iOS services, use shared Wi-Fi or USB. This section does not control the screen or expose private app data.");color:win.muted;font.pixelSize:10;wrapMode:Text.Wrap }
                ActionButton { symbol:"external";iconOnly:false;text:root.t("Телефоннан бөлек файл жіберу…","Отдельная отправка файла с телефона…","Separate file transfer from phone…");onClicked:root.webTransfer=true }
            }
        }
    }
}
