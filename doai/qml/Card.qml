import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
ColumnLayout {
    readonly property bool asking: !!win.s.approval.id
    ScrollView { Layout.fillWidth:true; Layout.fillHeight:true; clip:true
        TextArea { readOnly:true; text:asking?win.s.approval.text:win.s.card; color:win.ink; wrapMode:TextEdit.Wrap; selectByMouse:true; background:null; font.pixelSize:13 }
    }
    Text { visible:asking; text:win.s.approval.confirmAlways?win.tr("always_confirm"):win.tr("permission_timeout")+"  "+(win.s.approval.remaining||0)+"s"; color:win.muted; font.pixelSize:11; wrapMode:Text.Wrap; Layout.fillWidth:true }
    RowLayout { visible:asking; Layout.fillWidth:true
        ActionButton { text:win.tr("allow"); primary:true; Layout.fillWidth:true; onClicked:win.act("decision",{id:win.s.approval.id,allow:true,always:!!win.s.approval.confirmAlways,confirmed:!!win.s.approval.confirmAlways}) }
        ActionButton { text:win.tr("deny"); onClicked:win.act("decision",{id:win.s.approval.id,allow:false}) }
    }
    ActionButton { visible:asking&&win.s.approval.remember&&!win.s.approval.confirmAlways; text:win.tr("always"); Layout.fillWidth:true; onClicked:win.act("decision",{id:win.s.approval.id,allow:true,always:true}) }
    ActionButton { visible:!asking; text:win.tr("close"); onClicked:win.act("collapse") }
}
