import QtQuick
import QtQuick.Controls
Button {
    id:root
    property var agent:({})
    readonly property string caption:(agent.name||"Claude").replace(" Code","")+" "+(agent.usage>=0?Math.round(100-agent.usage)+"%":"—")
    implicitWidth:label.implicitWidth+25;implicitHeight:23
    Accessible.name:caption+" · "+win.tr("remaining")
    contentItem:Row {
        spacing:5
        Rectangle { width:4;height:4;radius:2;color:root.agent.usage>=0?win.ink:win.muted;anchors.verticalCenter:parent.verticalCenter }
        Text { id:label;text:root.caption;color:win.muted;font.pixelSize:10;anchors.verticalCenter:parent.verticalCenter }
    }
    background:Rectangle { radius:12;color:root.hovered?win.hoverFill:win.raised;border.color:win.line }
    CompactTip { visible:root.hovered;text:root.agent.usage>=0?win.tr("remaining")+" · "+win.tr("quota_five"):win.tr("quota_unknown") }
}
