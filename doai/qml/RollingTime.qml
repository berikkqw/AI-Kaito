import QtQuick
Row {
    id:root
    property string value:"0:00"
    height:52
    Repeater { model:root.value.length
        Item { required property int index;width:root.value.charAt(index)===":"?12:25;height:52;clip:true
            property string digit:root.value.charAt(index)
            onDigitChanged:if(!win.s.reduceMotion&&win.s.level>0) roll.restart()
            Text { id:number;text:parent.digit;color:win.ink;font.family:"Segoe UI Variable";font.pixelSize:42;font.weight:Font.Light }
            NumberAnimation { id:roll;target:number;property:"y";from:-18;to:0;duration:180;easing.type:Easing.OutCubic }
        }
    }
}
