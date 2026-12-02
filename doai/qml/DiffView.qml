import QtQuick
import QtQuick.Controls
ListView {
    id:root
    property string text:""
    clip:true;spacing:1
    function rows(value) {
        var oldLine=0,newLine=0
        return value.split("\n").map(function(line) {
            var match=/^@@ -(\d+)(?:,\d+)? \+(\d+)/.exec(line)
            var before="",after="",kind="context"
            if(match) { oldLine=Number(match[1]);newLine=Number(match[2]);kind="header" }
            else if(line.startsWith("---")||line.startsWith("+++")) kind="header"
            else if(line.startsWith("+")) { after=newLine++;kind="add" }
            else if(line.startsWith("-")) { before=oldLine++;kind="remove" }
            else if(line.startsWith(" ")&&oldLine) { before=oldLine++;after=newLine++ }
            return {text:line,oldNumber:before,newNumber:after,kind:kind}
        })
    }
    model:rows(text)
    delegate:Rectangle { required property var modelData;required property int index;width:root.width;height:line.implicitHeight+8;radius:4
        color:modelData.kind==="add"?win.surface:modelData.kind==="remove"?win.surface:win.raised
        Component.onCompleted:if(index<12&&!win.s.reduceMotion) reveal.start()
        SequentialAnimation { id:reveal;PropertyAction { target:line;property:"opacity";value:0 } PauseAnimation { duration:Math.min(index,11)*30 } NumberAnimation { target:line;property:"opacity";to:1;duration:120 } }
        Text { x:5;y:4;width:30;text:modelData.oldNumber;color:win.muted;font.family:"Consolas";font.pixelSize:12;horizontalAlignment:Text.AlignRight }
        Text { x:39;y:4;width:30;text:modelData.newNumber;color:win.muted;font.family:"Consolas";font.pixelSize:12;horizontalAlignment:Text.AlignRight }
        Text { id:line;x:80;y:4;width:parent.width-88;text:modelData.text;color:modelData.kind==="add"?win.ink:modelData.kind==="remove"?win.ink:win.ink;wrapMode:Text.WrapAnywhere;font.family:"Consolas";font.pixelSize:12 }
    }
    ScrollBar.vertical:SlimScrollBar {}
}
