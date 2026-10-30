import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import QtWebEngine
ColumnLayout {
    id:root
    property string service
    property bool displayed:false
    property string home:({whatsapp:"https://web.whatsapp.com/",telegram:"https://web.telegram.org/a/",instagram:"https://www.instagram.com/direct/inbox/"})[service]||"about:blank"
    RowLayout { Layout.fillWidth:true
        Label { text:web.loading?win.tr("messenger_loading"):web.title;color:win.muted;elide:Text.ElideRight;Layout.fillWidth:true;font.pixelSize:11 }
        ActionButton { symbol:"back";text:win.tr("messenger_back");enabled:web.canGoBack;onClicked:web.goBack() }
        ActionButton { symbol:"refresh";text:win.tr("refresh");onClicked:web.reload() }
        ActionButton { symbol:"close";text:win.tr("disconnect");onClicked:win.act("messenger_disconnect",{service:root.service}) }
    }
    WebEngineView {
        id:web;objectName:"messengerWeb_"+root.service;Layout.fillWidth:true;Layout.fillHeight:true
        url:win.s.messengerTestUrl||root.home
        zoomFactor:0.85;backgroundColor:win.surface;visible:root.displayed
        profile:WebEngineProfile {
            storageName:"doai-"+root.service;offTheRecord:false
            persistentStoragePath:win.s.messengerStorage+"/"+root.service+"/storage"
            cachePath:win.s.messengerStorage+"/"+root.service+"/cache"
            persistentCookiesPolicy:WebEngineProfile.ForcePersistentCookies
            onPresentNotification:function(notification){B.messengerNotification(root.service,notification)}
            onDownloadRequested:function(download){download.cancel()}
        }
        onPermissionRequested:function(permission){
            var expected=root.home.split('/')[2];var host=permission.origin.toString().split('/')[2]
            if(host===expected&&permission.permissionType===WebEnginePermission.Notifications)permission.grant()
            else permission.deny()
        }
        onNewWindowRequested:function(request){if(request.userInitiated)request.openIn(web)}
        onFullScreenRequested:function(request){request.reject()}
        onLoadingChanged:function(info){error.visible=info.status===WebEngineView.LoadFailedStatus}
    }
    Label { id:error;visible:false;text:win.tr("messenger_load_error");color:win.ink;wrapMode:Text.WordWrap;Layout.fillWidth:true }
}
