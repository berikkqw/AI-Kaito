import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
ColumnLayout {
 id:root;objectName:"binanceView";spacing:6;property bool market:true
 Component.onCompleted:win.act("binance_market")
 readonly property var wallet:win.s.binance
 readonly property color gold:"#F0B90B"
 function amount(v){var n=Number(v);return isFinite(n)?n.toLocaleString(Qt.locale(win.s.language),'f',2):"—"}
 RowLayout { Layout.fillWidth:true;spacing:7
  Icon { name:"binance";width:21;height:21;color:root.gold }
  Text { text:"Binance";color:win.ink;font.pixelSize:14;font.weight:Font.DemiBold;Layout.fillWidth:true }
  ActionButton { symbol:root.market?"person":"binance";text:root.market?win.t("Менің активтерім","Мои активы","My assets"):win.t("Бағалар","Цены","Prices");onClicked:root.market=!root.market }
  Rectangle { width:5;height:5;radius:3;color:root.wallet.error?win.negative:root.wallet.connected?win.positive:win.muted }
  ActionButton { width:25;height:25;symbol:"refresh";text:win.tr("refresh");enabled:root.market?!root.wallet.marketBusy:!root.wallet.busy;onClicked:win.act(root.market?"binance_market":"binance_refresh") }
  ActionButton { visible:!root.market&&root.wallet.connected;width:25;height:25;symbol:"close";text:win.tr("disconnect");onClicked:win.act("binance_disconnect") }
 }
 RowLayout { visible:root.market;Layout.fillWidth:true;spacing:5
  RoundedField { id:addAsset;Layout.fillWidth:true;implicitHeight:27;placeholderText:win.t("Актив қосу · BTC, ETH…","Добавить актив · BTC, ETH…","Add asset · BTC, ETH…");maximumLength:16;onAccepted:{win.act("binance_market",{asset:text});clear()} }
  ActionButton { symbol:"plus";text:win.t("Актив қосу","Добавить актив","Add asset");enabled:!root.wallet.marketBusy&&addAsset.text.trim().length>0;onClicked:{win.act("binance_market",{asset:addAsset.text});addAsset.clear()} }
 }
 Text { visible:root.market;Layout.fillWidth:true;font.pixelSize:10;color:root.wallet.marketError?win.negative:win.muted;elide:Text.ElideRight;text:root.wallet.marketBusy?win.tr("working"):root.wallet.marketError?win.t("Баға жаңармады. Символды және интернетті тексеріңіз.","Цены не обновились. Проверьте символ и интернет.","Prices unavailable. Check the symbol and connection."):root.wallet.marketUpdated?"Binance · USDT · "+new Date(root.wallet.marketUpdated*1000).toLocaleTimeString(Qt.locale(win.s.language),"HH:mm:ss"):"Binance · USDT" }
 ListView { id:marketList;objectName:"binanceMarketList";visible:root.market;Layout.fillWidth:true;Layout.fillHeight:true;clip:true;spacing:4;model:root.wallet.marketRows||[];ScrollBar.vertical:SlimScrollBar {}
  delegate:Rectangle { required property var modelData;width:marketList.width;height:39;radius:10;color:win.raised
   RowLayout { anchors.fill:parent;anchors.margins:6;spacing:8
    Item { Layout.preferredWidth:26;Layout.preferredHeight:26
     Image { anchors.fill:parent;visible:!!modelData.logo;source:modelData.logo?"../ui/icons/coin-"+modelData.logo+".svg":"";sourceSize:Qt.size(52,52) }
     Text { anchors.centerIn:parent;visible:!modelData.logo;text:modelData.asset.slice(0,2);color:root.gold;font.pixelSize:12 }
    }
    Text { text:modelData.asset;color:win.ink;font.pixelSize:12;font.weight:Font.DemiBold;Layout.fillWidth:true }
    Text { text:Number(modelData.price).toLocaleString(Qt.locale(win.s.language),'f',Number(modelData.price)<1?6:2);color:win.ink;font.pixelSize:12 }
    Text { text:(Number(modelData.change)>0?"+":"")+modelData.change+"%";color:Number(modelData.change)<0?win.negative:win.positive;font.pixelSize:10 }
   }
  }
 }
 RowLayout { visible:!root.market;Layout.fillWidth:true;spacing:6
  Repeater { model:["spot","futures"]
   ActionButton { required property string modelData;Layout.fillWidth:true;height:26;iconOnly:false;symbol:"";text:modelData==="spot"?"Spot":"USDⓈ-M Futures";accent:root.gold;tinted:true;primary:root.wallet.mode===modelData;enabled:!root.wallet.busy;onClicked:win.act("binance_mode",{mode:modelData}) }
  }
 }
 Text { visible:!root.market&&(root.wallet.busy||!!root.wallet.error);Layout.fillWidth:true;text:root.wallet.busy?win.tr("working"):win.t("Қосылмады · ","Не подключено · ","Not connected · ")+root.wallet.error;color:root.wallet.error?win.negative:win.muted;font.pixelSize:10;elide:Text.ElideRight }
 ScrollView { id:login;visible:!root.market&&!root.wallet.connected;Layout.fillWidth:true;Layout.fillHeight:true;clip:true;ScrollBar.horizontal.policy:ScrollBar.AlwaysOff
  ColumnLayout { width:login.availableWidth;spacing:7
   Text { text:win.t("Активтеріңіз бір жерде","Ваши активы в одном месте","Your assets, at a glance");color:win.ink;font.pixelSize:12;Layout.fillWidth:true }
   RoundedField { id:key;objectName:"binanceKey";Layout.fillWidth:true;placeholderText:"API Key";echoMode:TextInput.Password }
   RoundedField { id:secret;objectName:"binanceSecret";Layout.fillWidth:true;placeholderText:"API Secret";echoMode:TextInput.Password }
   RowLayout { Layout.fillWidth:true
    Text { text:win.t("Тек оқу · Windows-та сақтау","Только чтение · хранение в Windows","Read only · Windows credential storage");color:win.muted;font.pixelSize:10;wrapMode:Text.Wrap;Layout.fillWidth:true }
    ActionButton { iconOnly:false;symbol:"link";text:win.tr("connect");accent:root.gold;primary:true;enabled:!root.wallet.busy&&key.text.length>0&&secret.text.length>0;onClicked:{win.act("binance_connect",{key:key.text,secret:secret.text});key.clear();secret.clear()} }
   }
  }
 }
 Rectangle { visible:!root.market&&root.wallet.connected;Layout.fillWidth:true;Layout.preferredHeight:63;radius:13;color:win.tint(root.gold,.07);border.color:win.tint(root.gold,.22)
  RowLayout { anchors.fill:parent;anchors.margins:10;spacing:8
   ColumnLayout { Layout.fillWidth:true;spacing:2
    Text { text:win.t("Баланс","Баланс","Balance");color:win.muted;font.pixelSize:10 }
    Text { text:root.amount(root.wallet.total)+" "+root.wallet.unit;color:win.ink;font.pixelSize:20;font.weight:Font.DemiBold;elide:Text.ElideRight;Layout.fillWidth:true }
   }
   ColumnLayout { Layout.alignment:Qt.AlignRight;spacing:3
    Text { text:root.wallet.mode==="futures"?"PnL "+root.amount(root.wallet.pnl):(root.wallet.rows||[]).length+win.t(" актив"," активов"," assets");color:root.wallet.mode==="futures"?(Number(root.wallet.pnl)<0?win.negative:win.positive):root.gold;font.pixelSize:11 }
    Text { text:root.wallet.mode==="futures"?win.t("Бос ","Доступно ","Available ")+root.amount(root.wallet.available):root.wallet.updated?new Date(root.wallet.updated*1000).toLocaleTimeString(Qt.locale(win.s.language),"HH:mm:ss"):"—";color:win.muted;font.pixelSize:10 }
   }
  }
 }
 ListView { id:assets;objectName:"binanceAssets";visible:!root.market&&root.wallet.connected;Layout.fillWidth:true;Layout.fillHeight:true;Layout.minimumHeight:0;clip:true;spacing:5;model:root.wallet.rows;ScrollBar.vertical:SlimScrollBar {}
  delegate:Rectangle { required property var modelData;width:assets.width;height:root.wallet.mode==="futures"?67:54;radius:11;color:win.raised;border.color:win.line
   ColumnLayout { anchors.fill:parent;anchors.margins:8;spacing:3
    RowLayout { Layout.fillWidth:true
     Image { readonly property string coin:modelData.asset==="USDT"?"usdt":String(modelData.asset).replace(/USDT$/,'').toLowerCase();visible:["btc","eth","bnb","sol","xrp","doge","usdt","ada","trx","ltc"].indexOf(coin)>=0;source:visible?"../ui/icons/coin-"+coin+".svg":"";Layout.preferredWidth:20;Layout.preferredHeight:20;sourceSize:Qt.size(40,40) }
     Text { text:modelData.asset;color:win.ink;font.pixelSize:12;font.weight:Font.DemiBold;Layout.fillWidth:true;elide:Text.ElideRight }
     Text { text:root.wallet.mode==="futures"?"PnL "+root.amount(modelData.pnl):modelData.value?root.amount(modelData.value)+" USDT":"—";color:root.wallet.mode==="futures"?(Number(modelData.pnl)<0?win.negative:win.positive):win.ink;font.pixelSize:11 }
    }
    RowLayout { Layout.fillWidth:true
     Text { text:modelData.amount;Layout.fillWidth:true;elide:Text.ElideRight;color:win.muted;font.pixelSize:10 }
     Text { text:root.wallet.mode==="futures"?modelData.side:"1 = "+(modelData.price||"—")+" USDT";color:win.muted;font.pixelSize:10 }
    }
    Rectangle { visible:root.wallet.mode==="spot";Layout.fillWidth:true;height:2;radius:1;color:win.tint(root.gold,.1)
     Rectangle { width:parent.width*Math.min(1,Math.max(0,Number(modelData.value||0)/Math.max(.01,Number(root.wallet.total||0))));height:2;radius:1;color:root.gold }
    }
    Text { visible:root.wallet.mode==="futures";text:"Entry "+(modelData.entry||"—")+" · Mark "+(modelData.mark||"—")+" · Liq "+(Number(modelData.liquidation)>0?modelData.liquidation:"—");Layout.fillWidth:true;elide:Text.ElideRight;color:win.muted;font.pixelSize:9 }
   }
  }
  Text { anchors.centerIn:parent;visible:assets.count===0;text:win.t("Активтер жоқ","Нет активов","No assets");color:win.muted;font.pixelSize:11 }
 }
 Text { visible:!root.market&&root.wallet.connected&&root.wallet.unpriced>0;text:root.wallet.unpriced+win.t(" актив бағаланбады"," активов без цены"," unpriced assets");color:win.caution;font.pixelSize:10;Layout.fillWidth:true }
}

