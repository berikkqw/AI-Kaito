import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
ScrollView {
    id:root;clip:true;readonly property color accent:win.sectionColor("mail")
    ColumnLayout { width:root.availableWidth;spacing:7
        RowLayout { Layout.fillWidth:true;spacing:8
            Rectangle { width:30;height:30;radius:10;color:win.tint(root.accent,0.15)
                Icon { anchors.centerIn:parent;width:18;height:18;name:"mail";color:root.accent }
            }
            Text { text:win.s.mailEnabled?win.s.mailAddress:win.tr("tab_mail");color:win.ink;font.pixelSize:13;font.weight:Font.DemiBold;Layout.fillWidth:true;elide:Text.ElideRight }
            Rectangle { width:6;height:6;radius:3;color:win.s.mailLoading?win.caution:win.s.mailEnabled?win.positive:win.muted }
            Rectangle { visible:win.s.mailEnabled&&win.s.mailUnread>0;implicitWidth:Math.max(22,count.implicitWidth+12);implicitHeight:22;radius:11;color:win.tint(root.accent,0.15)
                Text { id:count;anchors.centerIn:parent;text:win.s.mailUnread;color:root.accent;font.pixelSize:11;font.weight:Font.DemiBold }
            }
            ActionButton { visible:win.s.mailEnabled;symbol:"refresh";text:win.tr("refresh");accent:root.accent;tinted:true;enabled:!win.s.mailLoading;onClicked:win.act("refresh_mail") }
            ActionButton { symbol:"close";text:win.tr("disconnect");visible:win.s.mailEnabled;onClicked:win.act("disconnect_mail") }
        }
        RoundedField { id:host;text:win.s.mailHost;placeholderText:"imap.gmail.com";Layout.fillWidth:true;visible:!win.s.mailEnabled }
        RoundedField { id:address;text:win.s.mailAddress;placeholderText:"name@example.com";Layout.fillWidth:true;visible:!win.s.mailEnabled }
        RoundedField { id:password;placeholderText:win.tr("app_password");echoMode:TextInput.Password;Layout.fillWidth:true;visible:!win.s.mailEnabled }
        ActionButton { visible:!win.s.mailEnabled;iconOnly:false;symbol:"link";text:win.tr("connect");enabled:!win.s.mailLoading;accent:root.accent;primary:true;onClicked:{win.act("connect_mail",{host:host.text,address:address.text,password:password.text});password.clear()} }
        Text { visible:win.s.mailLoading||!!win.s.mailStatus;text:win.s.mailLoading?win.tr("working"):win.s.mailStatus;color:win.muted;font.pixelSize:11;wrapMode:Text.Wrap;Layout.fillWidth:true }
        Repeater { model:B.mailModel
            Rectangle { required property var modelData;Layout.fillWidth:true;Layout.preferredHeight:76;radius:17;color:modelData.unread?win.tint(root.accent,0.09):win.raised;border.color:modelData.unread?win.tint(root.accent,0.17):win.line;border.width:1
                Rectangle { x:12;y:17;width:5;height:5;radius:3;color:modelData.unread?root.accent:"transparent" }
                Column { anchors.fill:parent;anchors.leftMargin:25;anchors.rightMargin:12;anchors.topMargin:12;spacing:5
                    Text { width:parent.width;textFormat:Text.PlainText;text:modelData.subject;color:win.ink;font.pixelSize:12;font.weight:modelData.unread?Font.DemiBold:Font.Normal;elide:Text.ElideRight }
                    Text { width:parent.width;textFormat:Text.PlainText;text:modelData.sender;color:win.muted;font.pixelSize:11;elide:Text.ElideRight }
                    Text { width:parent.width;elide:Text.ElideRight;textFormat:Text.PlainText;text:modelData.date;color:win.muted;font.pixelSize:10 }
                }
            }
        }
    }
}
