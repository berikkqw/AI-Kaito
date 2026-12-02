import QtQuick
import QtQuick.Controls
Button {
    id:root;property string source:"claude"
    readonly property var plan:win.s.plans[source]||({})
    readonly property var windows:plan.buckets&&plan.buckets.length?plan.buckets[0].windows:[]
    readonly property real remaining:windows.length?Math.min.apply(Math,windows.map(function(w){return w.resets&&w.resets<=win.s.now?-1:w.remaining})):-1
    readonly property string caption:(source==="codex"?"Codex":"Claude")+" "+(remaining>=0?Math.round(remaining)+"%":"—")
    implicitWidth:label.implicitWidth+22;implicitHeight:22
    hoverEnabled:true;focusPolicy:Qt.StrongFocus
    Accessible.name:caption+" · "+win.tr("remaining")
    contentItem:Row { spacing:4
        Rectangle { width:4;height:4;radius:2;color:root.remaining>=0?win.quotaColor(root.remaining):win.muted;anchors.verticalCenter:parent.verticalCenter }
        Text { id:label;text:root.caption;color:root.hovered||root.activeFocus?win.ink:win.muted;font.pixelSize:12;anchors.verticalCenter:parent.verticalCenter }
    }
    background:Rectangle { radius:11;color:root.down||root.hovered?win.hoverFill:win.raised;border.color:root.activeFocus?win.accent:win.line;antialiasing:true
        Behavior on color { ColorAnimation { duration:win.s.reduceMotion?0:120 } }
        Behavior on border.color { ColorAnimation { duration:win.s.reduceMotion?0:120 } }
    }
    CompactTip { visible:root.hovered;text:win.tr(root.remaining>=0?"remaining":"quota_unknown") }
}
