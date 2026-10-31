import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
ColumnLayout {
 spacing:8
 RowLayout { Layout.fillWidth:true
  ActionButton { symbol:"back";text:win.tr("addons");onClicked:win.act("addons") }
  Text { text:win.t("Кейіпкерлер","Персонажи","Characters");color:win.ink;font.pixelSize:15;font.weight:Font.DemiBold;Layout.fillWidth:true }
  ActionButton { objectName:"companionFocus";symbol:"shield";text:win.t("Назар режимі","Не беспокоить","Focus mode");primary:win.s.companionFocus===true;onClicked:win.act("companion_focus",{enabled:!win.s.companionFocus}) }
  ActionButton { objectName:"companionSleep";symbol:"moon";text:win.t("Автоматты ұйқы","Автоматический сон","Automatic sleep");primary:win.s.companionSleep!==false;onClicked:win.act("companion_sleep",{enabled:!win.s.companionSleep}) }
  ActionButton { symbol:"personal";text:win.t("Жеке жад","Личная память","Personal memory");onClicked:win.act("personal") }
 }
 RowLayout { Layout.fillWidth:true;Layout.fillHeight:true;spacing:12
  ScrollView { id:characterControls;objectName:"characterControls";Layout.preferredWidth:160;Layout.fillHeight:true;clip:true;ScrollBar.horizontal.policy:ScrollBar.AlwaysOff
  ColumnLayout { width:characterControls.availableWidth;spacing:7
   Mascot { objectName:"appearancePreview";Layout.alignment:Qt.AlignHCenter;Layout.preferredWidth:132;Layout.preferredHeight:132;skin:win.s.skin;mood:win.characterMood;animate:!win.s.reduceMotion;gazeX:win.character.gazeX;gazeY:win.character.gazeY;speechLevel:win.character.speechLevel;speechMouth:win.character.speechMouth;speechRound:win.character.speechRound;speechWide:win.character.speechWide;reactionSerial:win.character.reactionSerial
    TapHandler { onTapped:win.act("poke");onLongPressed:win.act("pet") }
   }
   Text { Layout.fillWidth:true;text:win.t("Түрту · сипау","Нажать · погладить","Tap · pet");horizontalAlignment:Text.AlignHCenter;color:win.muted;font.pixelSize:11 }
   Flow { Layout.fillWidth:true;spacing:3
    Repeater { model:[{id:"shy",icon:"heart",kk:"Ұялу",ru:"Смущение",en:"Shy"},{id:"surprised",icon:"spark",kk:"Таңғалу",ru:"Удивление",en:"Surprised"},{id:"happy",icon:"heart",kk:"Қуану",ru:"Радость",en:"Happy"},{id:"offended",icon:"bolt",kk:"Ренжу",ru:"Злость",en:"Angry"},{id:"thinking",icon:"chat",kk:"Ойлану",ru:"Думает",en:"Thinking"},{id:"sleepy",icon:"moon",kk:"Ұйқы",ru:"Сон",en:"Sleepy"},{id:"special",icon:"spark",kk:"Қабілет",ru:"Особенность",en:"Signature"}]
     ActionButton { required property var modelData;width:27;height:26;symbol:modelData.icon;text:win.t(modelData.kk,modelData.ru,modelData.en);onClicked:win.act("character_emotion",{emotion:modelData.id}) }
    }
   }
   Text { visible:win.s.companionFocus===true;Layout.fillWidth:true;wrapMode:Text.Wrap;font.pixelSize:10;color:win.muted;text:win.t("Тек таймер, еске салғыш және ♥ чаттар белгі береді.","Сигнал: таймеры, напоминания и чаты ♥.","Alerts: timers, reminders and ♥ chats.") }
   Item { Layout.fillHeight:true }
  }
  }
  ScrollView { id:scroll;Layout.minimumWidth:270;Layout.preferredWidth:310;Layout.fillWidth:true;Layout.fillHeight:true;clip:true;ScrollBar.horizontal.policy:ScrollBar.AlwaysOff
   Grid { width:scroll.availableWidth;columns:3;spacing:7
    Repeater { model:win.s.skinOptions||[]
     Button { id:choice;required property var modelData;implicitWidth:88;implicitHeight:99;hoverEnabled:true;Accessible.name:modelData.label
      background:Rectangle { radius:15;color:win.dark?"#15191F":"#E8ECF0";border.color:win.s.skin===choice.modelData.id?choice.modelData.primary:win.line;border.width:win.s.skin===choice.modelData.id?2:1 }
      contentItem:Column { spacing:2
       Mascot { anchors.horizontalCenter:parent.horizontalCenter;width:67;height:67;skin:choice.modelData.id;animate:choice.hovered&&!win.s.reduceMotion;mood:choice.hovered?"happy":"idle" }
       Text { width:parent.width;text:choice.modelData.label;color:win.ink;horizontalAlignment:Text.AlignHCenter;font.pixelSize:10;elide:Text.ElideRight }
      }
      onClicked:win.act("skin",{skin:modelData.id})
     }
    }
   }
  }
 }
}
