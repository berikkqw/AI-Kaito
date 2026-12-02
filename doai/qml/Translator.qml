import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
ColumnLayout {
    id:root;spacing:6
    readonly property var t:win.s.utilities.translation
    property bool history:false
    RowLayout { Layout.fillWidth:true
        ActionButton { symbol:"translator";text:win.t("Аумақты аудару","Перевести область","Translate region");enabled:!root.t.busy;onClicked:win.act("translation_capture") }
        ActionButton { visible:root.t.busy;symbol:"stop";text:win.tr("stop");onClicked:win.act("translation_cancel") }
        RoundedField { Layout.fillWidth:true;placeholderText:win.t("Аударма тілі","Язык перевода","Target language");text:root.t.target;onTextEdited:win.act("translation_target",{target:text}) }
        ActionButton { symbol:root.history?"back":"action_history";text:win.t("Журнал","История","History");onClicked:root.history=!root.history }
    }
    Text { visible:root.t.busy||!!root.t.error;Layout.fillWidth:true;text:root.t.error||win.t("Аударылуда…","Перевод…","Translating…");color:win.muted;wrapMode:Text.Wrap }
    ScrollView { visible:!root.history;Layout.fillWidth:true;Layout.fillHeight:true;clip:true
        TextArea { readOnly:true;selectByMouse:true;wrapMode:TextEdit.Wrap;text:root.t.text;color:win.ink;font.pixelSize:14;background:null;placeholderText:win.t("Аумақты белгілеңіз. Мұнда тек аударма шығады.","Выделите область. Здесь появится только перевод.","Select a region. Only the translation appears here.") }
    }
    ListView { visible:root.history;Layout.fillWidth:true;Layout.fillHeight:true;clip:true;spacing:5;model:root.t.history
        delegate:Rectangle { required property var modelData;width:ListView.view.width;height:52;radius:12;color:win.raised
            Column { anchors.fill:parent;anchors.margins:7
                Text { width:parent.width;text:modelData.created+" · "+modelData.target;color:win.muted;font.pixelSize:10;elide:Text.ElideRight }
                Text { width:parent.width;text:modelData.text;color:win.ink;font.pixelSize:12;elide:Text.ElideRight;textFormat:Text.PlainText }
            }
            TapHandler { onTapped:{win.act("translation_select",{id:modelData.id});root.history=false} }
        }
    }
}
