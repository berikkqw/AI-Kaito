import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as Controls
Controls.ComboBox {
    Layout.minimumWidth:0
    id:control
    implicitHeight:32
    leftPadding:16;rightPadding:30;topPadding:6;bottomPadding:6
    background:Rectangle { radius:18;color:win.raised;border.color:win.line;border.width:1 }
    contentItem:Text { text:control.displayText;color:win.ink;verticalAlignment:Text.AlignVCenter;font.pixelSize:12;elide:Text.ElideRight }
    popup:Controls.Popup {
        y:control.height+6;width:control.width;implicitHeight:Math.min(contentItem.implicitHeight+16,240);padding:8
        background:Rectangle { radius:20;color:win.raised;border.color:win.line;border.width:0.8 }
        contentItem:ListView { clip:true;implicitHeight:contentHeight;model:control.popup.visible?control.delegateModel:null;currentIndex:control.highlightedIndex;Controls.ScrollIndicator.vertical:Controls.ScrollIndicator {} }
    }
}
