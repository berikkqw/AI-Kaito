import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
ColumnLayout {
 id:root;spacing:7
 readonly property var s:win.s.spotify||({tracks:[],devices:[]})
 function errorText(code){var rows={app_not_configured:win.t("Do AI үшін Spotify қосылымы әлі тіркелмеген.","Spotify-приложение Do AI ещё не зарегистрировано.","The Do AI Spotify application is not configured yet."),login_required:win.t("Spotify аккаунтына кіріңіз.","Войдите в Spotify.","Sign in to Spotify."),premium_or_app_access_required:win.t("Premium және қолданбаға рұқсат қажет.","Нужны Premium и доступ к приложению.","Premium and application access are required."),device_not_ready:win.t("Ойнатқыш дайын емес. Құрылғыны таңдаңыз.","Плеер не готов. Выберите устройство.","Player not ready. Select a device."),initialization_error:win.t("Осы жүйеде қорғалған аудио ашылмады.","Защищённое аудио недоступно в этой системе.","Protected audio is unavailable on this system."),embedded_player_unavailable:win.t("Ішкі ойнатқыш қолжетімсіз.","Встроенный плеер недоступен.","Embedded player unavailable.")};return rows[code]||code}
 RowLayout { Layout.fillWidth:true
  Icon { name:"music";color:"#1DB954";Layout.preferredWidth:25;Layout.preferredHeight:25 }
  Text { text:"Spotify";color:win.ink;font.pixelSize:17;font.bold:true;Layout.fillWidth:true }
  Rectangle { width:6;height:6;radius:3;color:root.s.device?win.positive:win.caution }
  ActionButton { symbol:root.s.connected?"power":"link";text:win.tr(root.s.connected?"disconnect":"connect");enabled:!root.s.busy&&root.s.configured;onClicked:win.act(root.s.connected?"spotify_logout":"spotify_connect") }
  ActionButton { symbol:"refresh";text:win.t("Кіруді қалпына келтіру","Восстановить вход","Restore login");enabled:!root.s.busy&&root.s.configured;onClicked:win.act("spotify_restore") }
 }
 Text { visible:!root.s.configured;text:root.errorText("app_not_configured")+" "+win.t("Қолданушыға Client ID енгізу қажет емес.","Пользователям не нужно вводить Client ID.","Users do not need to enter a Client ID.");color:win.muted;wrapMode:Text.Wrap;Layout.fillWidth:true;font.pixelSize:11 }
 ColumnLayout { visible:!!root.s.authUrl;Layout.fillWidth:true
  RowLayout {
   Image { source:root.s.qr||"";Layout.preferredWidth:95;Layout.preferredHeight:95;fillMode:Image.PreserveAspectFit }
   ColumnLayout { Layout.fillWidth:true
    ActionButton { symbol:"external";iconOnly:false;text:win.t("Spotify-ға кіру","Войти в Spotify","Sign in to Spotify");onClicked:win.act("spotify_login_browser") }
    Text { text:win.t("Телефондағы QR: кіргеннен кейін соңғы мекенжайды төменге көшіріңіз. Компьютерде кірсеңіз, автоматты қосылады.","QR на телефоне: после входа скопируйте конечный адрес ниже. На компьютере вход завершится автоматически.","Phone QR: after login, paste the final address below. Login on this computer completes automatically.");color:win.muted;wrapMode:Text.Wrap;Layout.fillWidth:true;font.pixelSize:10 }
   }
  }
  RowLayout { Layout.fillWidth:true
   RoundedField { id:callback;Layout.fillWidth:true;echoMode:TextInput.Password;placeholderText:"http://127.0.0.1:43821/callback?…" }
   ActionButton { symbol:"check";text:win.tr("connect");onClicked:{win.act("spotify_callback",{url:callback.text});callback.text=""} }
  }
 }
 Rectangle { Layout.fillWidth:true;implicitHeight:104;radius:20;color:win.raised;border.color:win.tint("#1DB954",.3)
  RowLayout { anchors.fill:parent;anchors.margins:10;spacing:12
   Rectangle { Layout.preferredWidth:82;Layout.preferredHeight:82;radius:15;color:win.tint("#1DB954",.12);clip:true
    Image { anchors.fill:parent;source:root.s.cover||"";asynchronous:true;fillMode:Image.PreserveAspectCrop }
    Icon { visible:!root.s.cover;anchors.centerIn:parent;name:"music";color:"#1DB954";width:38;height:38 }
   }
   ColumnLayout { Layout.fillWidth:true
    Text { text:root.s.title||win.t("Музыка таңдаңыз","Выберите музыку","Choose music");color:win.ink;font.pixelSize:14;font.bold:true;elide:Text.ElideRight;Layout.fillWidth:true }
    Text { text:root.s.artist||"Spotify Premium";color:win.muted;font.pixelSize:11;elide:Text.ElideRight;Layout.fillWidth:true }
    SlimSlider { Layout.fillWidth:true;from:0;to:Math.max(1,root.s.duration||0);value:root.s.position||0;enabled:!!root.s.device;onMoved:win.act("spotify_control",{action:"seek",value:value}) }
    RowLayout {
     ActionButton { symbol:"previous";text:win.tr("previous");onClicked:win.act("spotify_control",{action:"previous"}) }
     ActionButton { symbol:root.s.playing?"pause":"play";text:win.tr("play");primary:true;accent:"#1DB954";onClicked:win.act("spotify_control",{action:"toggle"}) }
     ActionButton { symbol:"next";text:win.tr("next");onClicked:win.act("spotify_control",{action:"next"}) }
     ActionButton { symbol:"screen";text:win.t("Құрылғылар","Устройства","Devices");onClicked:win.act("spotify_devices") }
    }
   }
  }
 }
 RowLayout { visible:root.s.devices.length>0;Layout.fillWidth:true
  RoundedCombo { id:devices;model:root.s.devices;textRole:"name";valueRole:"id";Layout.fillWidth:true;onActivated:win.act("spotify_device",{id:currentValue}) }
 }
 RowLayout { Layout.fillWidth:true
  RoundedField { id:search;placeholderText:win.t("Ән немесе орындаушы","Песня или исполнитель","Song or artist");Layout.fillWidth:true;onAccepted:win.act("spotify_search",{query:text}) }
  ActionButton { symbol:"search";text:win.tr("search");enabled:root.s.connected&&!root.s.busy;onClicked:win.act("spotify_search",{query:search.text}) }
 }
 ListView { Layout.fillWidth:true;Layout.fillHeight:true;Layout.minimumHeight:35;clip:true;spacing:5;model:root.s.tracks
  delegate:ItemDelegate { required property var modelData;width:ListView.view.width;height:43;enabled:!root.s.busy
   background:Rectangle { color:parent.hovered?win.hoverFill:win.raised;radius:12 }
   contentItem:RowLayout { Image { source:modelData.cover;Layout.preferredWidth:32;Layout.preferredHeight:32;fillMode:Image.PreserveAspectCrop;asynchronous:true }
    Text { text:modelData.title+" · "+modelData.artist;color:win.ink;elide:Text.ElideRight;Layout.fillWidth:true;font.pixelSize:12 }
    Icon { name:"play";color:"#1DB954";Layout.preferredWidth:17;Layout.preferredHeight:17 }
   }
   onClicked:win.act("spotify_play",{uri:modelData.uri})
  }
  ScrollBar.vertical:SlimScrollBar {}
 }
 Text { visible:!!root.s.error;text:root.errorText(root.s.error);color:win.caution;font.pixelSize:11;wrapMode:Text.Wrap;Layout.fillWidth:true }
}
