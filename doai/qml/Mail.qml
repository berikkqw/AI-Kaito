import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
ScrollView {
    id:root;clip:true
    ColumnLayout { width:root.availableWidth;spacing:12
        Text { text:win.tr("mail_hint");color:win.ink;wrapMode:Text.Wrap;Layout.fillWidth:true }
        RoundedField { id:host;text:win.s.mailHost;placeholderText:"imap.gmail.com";Layout.fillWidth:true;visible:!win.s.mailEnabled }
        RoundedField { id:address;text:win.s.mailAddress;placeholderText:"name@example.com";Layout.fillWidth:true;visible:!win.s.mailEnabled }
        RoundedField { id:password;placeholderText:win.tr("app_password");echoMode:TextInput.Password;Layout.fillWidth:true;visible:!win.s.mailEnabled }
        RowLayout {
            ActionButton { text:win.tr(win.s.mailEnabled?"refresh":"connect");enabled:!win.s.mailLoading;primary:true;onClicked:{if(win.s.mailEnabled)win.act("refresh_mail");else win.act("connect_mail",{host:host.text,address:address.text,password:password.text});password.text=""} }
            ActionButton { text:win.tr("disconnect");visible:win.s.mailEnabled;onClicked:win.act("disconnect_mail") }
        }
        Text { text:win.s.mailLoading?win.tr("working"):win.s.mailStatus;color:win.ink;wrapMode:Text.Wrap;Layout.fillWidth:true }
        Text { visible:win.s.mailEnabled;text:win.s.mailUnread+" · "+win.tr("unread");color:win.ink;font.pixelSize:20 }
        Repeater { model:B.mailModel
            Rectangle { required property var modelData;Layout.fillWidth:true;Layout.preferredHeight:84;radius:22;color:win.surface;border.color:win.ink;border.width:modelData.unread?1.2:0.4
                Column { anchors.fill:parent;anchors.margins:14;spacing:6
                    Text { width:parent.width;textFormat:Text.PlainText;text:modelData.subject;color:win.ink;font.bold:modelData.unread;elide:Text.ElideRight }
                    Text { width:parent.width;textFormat:Text.PlainText;text:modelData.sender;color:win.ink;opacity:0.65;font.pixelSize:11;elide:Text.ElideRight }
                    Text { width:parent.width;elide:Text.ElideRight;textFormat:Text.PlainText;text:modelData.date;color:win.ink;opacity:0.5;font.pixelSize:10 }
                }
            }
        }
    }
}
