import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
ColumnLayout {
    id:root;spacing:6;readonly property var wallet:win.s.binance
    RowLayout { Layout.fillWidth:true
        Icon { name:"binance";width:24;height:24;color:"#F0B90B" }
        Text { text:root.wallet.mode==="futures"?"Binance · USDⓈ-M Futures":"Binance · Spot";color:win.ink;font.pixelSize:15;Layout.fillWidth:true }
        ActionButton { symbol:"refresh";text:win.tr("refresh");enabled:!root.wallet.busy;onClicked:win.act("binance_refresh") }
        ActionButton { symbol:"close";text:win.tr("disconnect");onClicked:win.act("binance_disconnect") }
    }
    RowLayout { Layout.fillWidth:true
        Repeater { model:["spot","futures"]
            ActionButton { required property string modelData;iconOnly:false;text:modelData==="spot"?"Spot":"USDⓈ-M Futures";primary:root.wallet.mode===modelData;enabled:!root.wallet.busy;onClicked:win.act("binance_mode",{mode:modelData}) }
        }
    }
    ColumnLayout { visible:!root.wallet.connected;Layout.fillWidth:true
        RoundedField { id:key;Layout.fillWidth:true;placeholderText:"API Key (HMAC)";echoMode:TextInput.Password }
        RoundedField { id:secret;Layout.fillWidth:true;placeholderText:"API Secret";echoMode:TextInput.Password }
        ActionButton { iconOnly:false;symbol:"link";text:win.tr("connect");enabled:!root.wallet.busy;onClicked:{win.act("binance_connect",{key:key.text,secret:secret.text});key.text="";secret.text=""} }
        Text { text:win.t("Кілт Windows-та қауіпсіз сақталады. Reading рұқсатын ғана қосыңыз.","Ключ сохраняется в Windows. Включите только Reading.","Keys are stored in Windows credential storage. Enable Reading only.");Layout.fillWidth:true;wrapMode:Text.Wrap;color:win.muted;font.pixelSize:11 }
    }
    Text { visible:root.wallet.connected;text:root.wallet.total+" "+root.wallet.unit;color:win.ink;font.pixelSize:25 }
    Text { visible:root.wallet.connected&&root.wallet.mode==="futures";text:"PnL: "+root.wallet.pnl+" · "+win.t("Қолжетімді: ","Доступно: ","Available: ")+root.wallet.available;color:win.ink;font.pixelSize:11 }
    Text { visible:root.wallet.updated>0;text:win.t("Жаңартылды: ","Обновлено: ","Updated: ")+new Date(root.wallet.updated*1000).toLocaleTimeString()+ (root.wallet.unpriced?" · "+root.wallet.unpriced+win.t(" актив бағаланбады"," без цены"," unpriced assets"):"");color:win.muted;font.pixelSize:10 }
    Text { visible:root.wallet.busy||!!root.wallet.error;Layout.fillWidth:true;wrapMode:Text.Wrap;text:root.wallet.busy?win.tr("working"):win.t("Қосылым қатесі: ","Ошибка подключения: ","Connection error: ")+root.wallet.error;color:win.muted;font.pixelSize:11 }
    ListView { Layout.fillWidth:true;Layout.fillHeight:true;clip:true;spacing:5;model:root.wallet.rows
        delegate:Rectangle { required property var modelData;width:ListView.view.width;height:root.wallet.mode==="futures"?76:58;radius:14;color:win.raised
            RowLayout { anchors.fill:parent;anchors.margins:9
                ColumnLayout { Layout.fillWidth:true;spacing:2;Text { text:modelData.asset+" · "+modelData.amount;color:win.ink;font.pixelSize:12 } Text { text:(root.wallet.mode==="futures"?"Side: ":win.t("Бұғатталған: ","Заблокировано: ","Locked: "))+(modelData.locked||modelData.side||"");color:win.muted;font.pixelSize:10 } }
                ColumnLayout { spacing:2;Text { text:root.wallet.mode==="futures"?"PnL: "+modelData.pnl:(modelData.value||"—")+" USDT";color:win.ink;font.pixelSize:12 } Text { text:root.wallet.mode==="futures"?"Entry "+modelData.entry+" · Mark "+modelData.mark+"\nLiq "+(Number(modelData.liquidation)>0?modelData.liquidation:"—"):"1 = "+(modelData.price||"—")+" USDT";color:win.muted;font.pixelSize:10 } }
            }
        }
    }
}
