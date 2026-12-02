import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
ColumnLayout {
    readonly property bool asking: !!win.s.approval.id
    ScrollView { Layout.fillWidth:true; Layout.fillHeight:true; clip:true
        TextArea { readOnly:true; text:asking?win.s.approval.text:win.s.card; color:win.ink; wrapMode:TextEdit.Wrap; selectByMouse:true; background:null; font.pixelSize:13 }
    }
    RowLayout { visible:asking;Layout.fillWidth:true
        Canvas { id:ring;Layout.preferredWidth:28;Layout.preferredHeight:28
            property real remaining:win.s.approval.remaining||0
            onRemainingChanged:requestPaint()
            onPaint: { var ctx=getContext("2d");ctx.reset();ctx.lineWidth=3;ctx.strokeStyle=win.raised;ctx.beginPath();ctx.arc(14,14,11,0,Math.PI*2);ctx.stroke();ctx.strokeStyle=win.accent;ctx.beginPath();ctx.arc(14,14,11,-Math.PI/2,-Math.PI/2+Math.PI*2*Math.min(1,remaining/win.s.hookTimeout));ctx.stroke() }
        }
        Text { text:win.s.approval.confirmAlways?win.tr("always_confirm"):win.tr("permission_timeout")+"  "+(win.s.approval.remaining||0)+"s";color:win.muted;font.pixelSize:12;wrapMode:Text.Wrap;Layout.fillWidth:true }
    }
    RowLayout { visible:asking; Layout.fillWidth:true
        ActionButton { iconOnly:false; text:win.tr("allow"); primary:true; Layout.fillWidth:true; onClicked:win.act("decision",{id:win.s.approval.id,allow:true,always:!!win.s.approval.confirmAlways,confirmed:!!win.s.approval.confirmAlways}) }
        ActionButton { iconOnly:false; text:win.tr("deny"); onClicked:win.act("decision",{id:win.s.approval.id,allow:false}) }
    }
    ActionButton { iconOnly:false; visible:asking&&win.s.approval.remember&&!win.s.approval.confirmAlways; text:win.tr("always"); Layout.fillWidth:true; onClicked:win.act("decision",{id:win.s.approval.id,allow:true,always:true}) }
    ActionButton { iconOnly:false; visible:!asking; text:win.tr("close"); onClicked:win.act("collapse") }
}
