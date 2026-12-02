import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
ColumnLayout {
 id:root;spacing:4
 property string section:"profile"
 property bool logoutConfirm:false
 readonly property var account:win.s.account||({})
 RowLayout {
  Layout.fillWidth:true
  ActionButton { symbol:"back";text:"Басты бет";onClicked:win.act("tab",{tab:"home"}) }
  Text { text:"Менің профилім";color:win.ink;font.pixelSize:14;Layout.fillWidth:true }
  ActionButton { symbol:"personal";text:"Профиль";primary:root.section==="profile";onClicked:root.section="profile" }
  ActionButton { symbol:"spark";text:"Аниме аватар";primary:root.section==="avatar";onClicked:root.section="avatar" }
  ActionButton { symbol:"shield";text:"Құпиясөз";primary:root.section==="password";onClicked:root.section="password" }
  ActionButton { symbol:"mail";text:"Пошта баптауы";primary:root.section==="mail";onClicked:{win.act("account_mail");root.section="mail"} }
 }
 StackLayout {
  Layout.fillWidth:true;Layout.fillHeight:true;Layout.minimumHeight:0
  currentIndex:root.section==="avatar"?1:root.section==="password"?2:root.section==="mail"?3:0
  Item {
   RowLayout {
    anchors.fill:parent;spacing:10
    ColumnLayout {
     Layout.preferredWidth:76;Layout.alignment:Qt.AlignTop
     Mascot { Layout.preferredWidth:70;Layout.preferredHeight:70;skin:root.account.avatar||"gojo";animate:false;musicListening:false }
     ActionButton { iconOnly:false;symbol:"spark";text:"Аватар";enabled:!win.s.accountBusy;onClicked:root.section="avatar" }
    }
    ScrollView {
     Layout.fillWidth:true;Layout.fillHeight:true;clip:true;contentWidth:availableWidth
     ColumnLayout {
      width:parent.width;spacing:4
      RoundedField { id:displayName;objectName:"profileName";text:root.account.name||"";placeholderText:"Аты-жөні";Layout.fillWidth:true }
      RoundedField { id:email;objectName:"profileEmail";text:root.account.email||"";placeholderText:"Email";Layout.fillWidth:true }
      RoundedField { id:bio;text:root.account.bio||"";placeholderText:"Өзіңіз туралы";Layout.fillWidth:true }
      RoundedField { id:currentPassword;visible:email.text!==root.account.email;echoMode:TextInput.Password;placeholderText:"Ағымдағы құпиясөз";Layout.fillWidth:true }
     }
    }
   }
  }
  GridView {
   id:avatars;objectName:"profileAvatars";clip:true;cellWidth:Math.floor(width/5);cellHeight:76
   model:win.s.skinOptions;enabled:!win.s.accountBusy
   delegate:Rectangle {
    required property var modelData
    width:avatars.cellWidth-4;height:72;radius:10
    color:win.tint(win.positive,root.account.avatar===modelData.id?.18:.04)
    border.color:root.account.avatar===modelData.id?win.positive:win.line
    Column { anchors.centerIn:parent;spacing:1
     Mascot { width:48;height:48;skin:modelData.id;animate:false;musicListening:false;anchors.horizontalCenter:parent.horizontalCenter }
     Text { text:modelData.label;color:win.ink;font.pixelSize:9;width:avatars.cellWidth-8;horizontalAlignment:Text.AlignHCenter;elide:Text.ElideRight }
    }
    MouseArea { anchors.fill:parent;onClicked:win.act("account_avatar",{avatar:modelData.id}) }
   }
   ScrollBar.vertical:ScrollBar {}
  }
  ColumnLayout {
   spacing:4
   RoundedField { id:oldPassword;placeholderText:"Ескі құпиясөз";echoMode:TextInput.Password;Layout.fillWidth:true }
   RoundedField { id:newPassword;placeholderText:"Жаңа құпиясөз · 10 таңбадан";echoMode:TextInput.Password;Layout.fillWidth:true }
   RoundedField { id:confirmPassword;placeholderText:"Жаңа құпиясөзді қайталау";echoMode:TextInput.Password;Layout.fillWidth:true }
  }
  GridLayout {
   objectName:"compactMailSettings";columns:2;columnSpacing:5;rowSpacing:4
   RoundedField { id:smtpHost;objectName:"smtpHost";text:(win.s.accountMail||{}).host||"";placeholderText:"SMTP сервері";Layout.fillWidth:true;Layout.minimumWidth:0 }
   ComboBox { id:smtpPort;objectName:"smtpPort";model:["465 · TLS","587 · STARTTLS"];currentIndex:(win.s.accountMail||{}).port===587?1:0;Layout.preferredWidth:132;implicitHeight:30
    palette.button:win.raised;palette.buttonText:win.ink;palette.text:win.ink;palette.base:win.surface
   }
   RoundedField { id:smtpUser;objectName:"smtpUser";text:(win.s.accountMail||{}).user||"";placeholderText:"SMTP логині";Layout.fillWidth:true;Layout.minimumWidth:0 }
   RoundedField { id:smtpSender;objectName:"smtpSender";text:(win.s.accountMail||{}).sender||"";placeholderText:"Жіберуші email";Layout.fillWidth:true;Layout.minimumWidth:0 }
   RoundedField { id:smtpSecret;objectName:"smtpSecret";echoMode:TextInput.Password;placeholderText:"Қолданба құпиясөзі · сақтау үшін бос қалдырыңыз";Layout.columnSpan:2;Layout.fillWidth:true }
   Text { text:"Құпиясөзді қалпына келтіру хаттарына арналған";color:win.muted;font.pixelSize:10;Layout.columnSpan:2;Layout.fillWidth:true;elide:Text.ElideRight }
  }

 }
 RowLayout {
  Layout.fillWidth:true
  Text { text:win.s.accountBusy?"Сақталуда…":win.s.accountStatus||"";color:win.muted;font.pixelSize:10;Layout.fillWidth:true;elide:Text.ElideRight }
  ActionButton { objectName:"profileSave";visible:root.section!=="avatar";iconOnly:false;symbol:"check";text:"Сақтау";primary:true;enabled:!win.s.accountBusy;onClicked:{
   if(root.section==="password") {win.act("account_password",{old:oldPassword.text,new:newPassword.text,confirm:confirmPassword.text});oldPassword.clear();newPassword.clear();confirmPassword.clear()}
   else if(root.section==="mail") {win.act("account_mail_save",{host:smtpHost.text,port:smtpPort.currentIndex===1?587:465,user:smtpUser.text,sender:smtpSender.text,secret:smtpSecret.text});smtpSecret.clear()}
   else {win.act("account_save",{name:displayName.text,email:email.text,bio:bio.text,password:currentPassword.text});currentPassword.clear()}
  } }
  ActionButton { symbol:"close";text:root.logoutConfirm?"Шығуды растау":"Аккаунттан шығу";primary:root.logoutConfirm;enabled:!win.s.accountBusy;onClicked:{if(root.logoutConfirm)win.act("account_logout");else root.logoutConfirm=true} }
 }
}
