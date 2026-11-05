import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
Button {
 id:tile
 property string symbol:""
 property string subtitle:""
 property bool active:false
 hoverEnabled:true
 Accessible.name:text
 implicitHeight:48
 background:Rectangle {
  radius:Math.min(20,height/2);color:win.dark?"#1B1C24":"#F0F0F6";border.color:tile.active?"#A8ADB6":tile.hovered?"#656B76":win.line
  gradient:Gradient { GradientStop { position:0;color:tile.hovered?(win.dark?"#30333A":"#E6E8EC"):(win.dark?"#24262C":"#F5F4FA") } GradientStop { position:1;color:win.raised } }
  Behavior on border.color { ColorAnimation { duration:win.s.reduceMotion?0:160 } }
 }
 contentItem:Item {
 RowLayout { anchors.centerIn:parent;width:tile.text.length>0?parent.width:28;spacing:tile.text.length>0?7:0
  Rectangle { Layout.minimumWidth:28;Layout.maximumWidth:28;Layout.preferredWidth:28;Layout.minimumHeight:28;Layout.maximumHeight:28;Layout.preferredHeight:28;radius:14;color:tile.symbol==="binance"?"#302A16":win.dark?"#30333A":"#E3E5EA";Layout.alignment:Qt.AlignCenter
   Icon { anchors.centerIn:parent;name:tile.symbol;width:18;height:18;color:tile.symbol==="binance"?"#F0B90B":win.ink }
  }
  ColumnLayout { visible:tile.text.length>0;spacing:3;Layout.fillWidth:true
   Text { text:tile.text;color:win.ink;font.pixelSize:11;Layout.fillWidth:true;elide:Text.ElideRight }
   Text { visible:tile.subtitle.length>0;text:tile.subtitle;color:win.muted;font.pixelSize:10;Layout.fillWidth:true;elide:Text.ElideRight;maximumLineCount:2;wrapMode:Text.Wrap }
  }
 }
 }
 padding:7
 scale:down?.96:1
 Behavior on scale { NumberAnimation { duration:win.s.reduceMotion?0:140;easing.type:Easing.OutCubic } }
}
