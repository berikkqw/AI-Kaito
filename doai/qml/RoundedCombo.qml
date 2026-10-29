import QtQuick
import QtQuick.Controls as Controls
Controls.ComboBox {
    id:control
    implicitHeight:42
    leftPadding:16;rightPadding:30;topPadding:10;bottomPadding:10
    background:Rectangle { radius:18;color:win.surface;border.color:win.ink;border.width:0.6 }
    contentItem:Text { text:control.displayText;color:win.ink;verticalAlignment:Text.AlignVCenter;font.pixelSize:12;elide:Text.ElideRight }
    popup:Controls.Popup {
        y:control.height+6;width:control.width;implicitHeight:Math.min(contentItem.implicitHeight+16,240);padding:8
        background:Rectangle { radius:20;color:win.surface;border.color:win.ink;border.width:0.8 }
        contentItem:ListView { clip:true;implicitHeight:contentHeight;model:control.popup.visible?control.delegateModel:null;currentIndex:control.highlightedIndex;Controls.ScrollIndicator.vertical:Controls.ScrollIndicator {} }
    }
}
