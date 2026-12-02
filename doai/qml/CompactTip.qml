import QtQuick
import QtQuick.Controls
ToolTip {
    id:tip
    delay:450;timeout:4000
    implicitWidth:Math.min(280,label.implicitWidth+20);padding:10
    x: { if(!parent)return 0;var p=parent.mapToItem(win.contentItem,0,0);return Math.max(20,Math.min(p.x,win.width-20-implicitWidth))-p.x }
    y: { if(!parent)return 0;var p=parent.mapToItem(win.contentItem,0,0);return Math.max(10,Math.min(p.y<80?p.y+parent.height+4:p.y-implicitHeight-4,win.height-25-implicitHeight))-p.y }
    contentItem:Text { id:label;text:tip.text;color:win.ink;font.pixelSize:12;wrapMode:Text.Wrap }
    background:Rectangle { color:win.glass?"#ED202735":win.raised;radius:10;border.color:win.line;border.width:1;antialiasing:true }
    enter:Transition { NumberAnimation { property:"opacity";from:0;to:1;duration:win.s.reduceMotion?0:100 } }
    exit:Transition { NumberAnimation { property:"opacity";from:1;to:0;duration:win.s.reduceMotion?0:70 } }
}
