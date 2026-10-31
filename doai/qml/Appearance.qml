import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
ColumnLayout {
 spacing:8
 RowLayout { Layout.fillWidth:true
  ActionButton { symbol:"back";text:win.tr("addons");onClicked:win.act("addons") }
  Text { text:win.t("Кейіпкерлер","Персонажи","Characters");color:win.ink;font.pixelSize:15;font.weight:Font.DemiBold;Layout.fillWidth:true }
 }
 RowLayout { Layout.fillWidth:true;Layout.fillHeight:true;spacing:12
  ColumnLayout { Layout.preferredWidth:150;Layout.fillHeight:true
   Mascot { objectName:"appearancePreview";Layout.alignment:Qt.AlignHCenter;Layout.preferredWidth:132;Layout.preferredHeight:132;skin:win.s.skin;mood:win.characterMood;animate:!win.s.reduceMotion;speechLevel:win.character.speechLevel;reactionSerial:win.character.reactionSerial
    TapHandler { onTapped:win.act("poke");onLongPressed:win.act("pet") }
   }
   Text { Layout.fillWidth:true;text:win.t("Түрту · сипау","Нажать · погладить","Tap · pet");horizontalAlignment:Text.AlignHCenter;color:win.muted;font.pixelSize:11 }
   Item { Layout.fillHeight:true }
  }
  ScrollView { id:scroll;Layout.minimumWidth:270;Layout.preferredWidth:310;Layout.fillWidth:true;Layout.fillHeight:true;clip:true;ScrollBar.horizontal.policy:ScrollBar.AlwaysOff
   Flow { width:scroll.availableWidth;spacing:7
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

