import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
ColumnLayout {
 id:root;spacing:6
 property string kind: "meeting"
 RowLayout {
  ActionButton {symbol:"mail";text:win.tr("tab_mail");onClicked:win.act("mail")}
  ActionButton {symbol:"folder";text:win.t("Файлдар","Файлы","Files");onClicked:win.act("send",{text:win.t("Құжаттар аш","Открой документы","open documents")})}
  Text {text:win.t("Жұмыс орталығы","Рабочий центр","Work center");color:win.ink;font.bold:true;Layout.fillWidth:true}
 }
 RowLayout {
  Repeater {model:[{k:"meeting",kk:"Кездесу",ru:"Встреча",en:"Meeting"},{k:"client",kk:"Клиент",ru:"Клиент",en:"Client"},{k:"income",kk:"Кіріс",ru:"Доход",en:"Income"},{k:"expense",kk:"Шығыс",ru:"Расход",en:"Expense"}]
   ActionButton {required property var modelData;iconOnly:false;text:win.t(modelData.kk,modelData.ru,modelData.en);primary:root.kind===modelData.k;onClicked:{root.kind=modelData.k;detail.text=""}}
  }
 }
 Text {text:win.t("Баланс","Баланс","Balance")+": "+((win.s.business||{}).balance||"0.00")+" ₸";color:win.ink}
 RowLayout {
  RoundedField {id:title;Layout.fillWidth:true;placeholderText:win.t("Атауы / аты","Название / имя","Title / name")}
  RoundedField {id:amount;visible:root.kind==="income"||root.kind==="expense";Layout.preferredWidth:100;placeholderText:"₸"}
 }
 RowLayout {
  RoundedField {id:detail;Layout.fillWidth:true;placeholderText:root.kind==="meeting"?"2026-11-05 15:30":win.t("Байланыс / ескерту","Контакт / заметка","Contact / note")}
  ActionButton {symbol:"plus";onClicked:win.act("business_add",{kind:root.kind,title:title.text,detail:detail.text,amount:amount.text})}
 }
 Text {visible:!!win.s.businessError;text:win.s.businessError||"";color:win.ink}
 ListView {id:list;Layout.fillWidth:true;Layout.fillHeight:true;clip:true;spacing:5;model:(win.s.business||{}).rows||[]
  delegate:Rectangle {required property var modelData;width:list.width;height:visible?54:0;visible:modelData.kind===root.kind;radius:14;color:win.raised;border.color:win.line
   Column {anchors.fill:parent;anchors.margins:8
    Text {text:modelData.title;textFormat:Text.PlainText;color:win.ink;font.bold:true}
    Text {text:modelData.detail+((modelData.kind==="income"||modelData.kind==="expense")?" · "+modelData.amountText+" ₸":"");textFormat:Text.PlainText;color:win.muted;elide:Text.ElideRight;width:parent.width}
   }
  }
 }
}
