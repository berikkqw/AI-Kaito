import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
ColumnLayout {
    id:root;spacing:6
    function t(kk,ru,en){return win.s.language==="kk"?kk:win.s.language==="ru"?ru:en}
    RowLayout { Layout.fillWidth:true
        Icon { name:"screen";color:win.accent;width:20;height:20 }
        Text { text:root.t("Claude · экран талдауы","Claude · анализ экрана","Claude · screen analysis");color:win.ink;font.pixelSize:13;font.weight:Font.DemiBold;Layout.fillWidth:true;elide:Text.ElideRight }
        ActionButton { symbol:"close";text:win.tr("cancel");onClicked:win.act("screen_discard") }
    }
    Text { Layout.fillWidth:true;wrapMode:Text.Wrap;font.pixelSize:11;color:win.muted;text:root.t("Экрандағы сұрақты, мәтінді не суретті белгілеңіз. Claude тек сол бөлікті талдайды.","Выделите вопрос, текст или изображение. Claude проанализирует только эту область.","Select a question, text or image on your screen. Claude analyzes only that area.") }
    RoundedField { id:goal;Layout.fillWidth:true;placeholderText:root.t("Сұрағыңыз (міндетті емес)","Ваш вопрос (необязательно)","Your question (optional)");maximumLength:1500 }
    RowLayout { Layout.fillWidth:true;spacing:5
        ActionButton { Layout.fillWidth:true;iconOnly:false;primary:true;symbol:"screen";text:root.t("Аумақты белгілеу","Выделить область","Select area");enabled:!win.s.busy;onClicked:win.act("screen_vision",{operation:"help",goal:goal.text}) }
        ActionButton { symbol:"language";text:root.t("Белгілеп аудару","Выделить и перевести","Select and translate");enabled:!win.s.busy;onClicked:win.act("screen_vision",{operation:"translate",goal:goal.text}) }
        ActionButton { symbol:"spark";text:root.t("Қайда басуды көрсет","Показать, куда нажать","Show where to click");enabled:!win.s.busy;onClicked:win.act("screen_vision",{operation:"guide",goal:goal.text}) }
    }
    Text { Layout.fillWidth:true;text:root.t("Esc — бас тарту · Claude аккаунты қажет","Esc — отмена · нужен аккаунт Claude","Esc to cancel · Claude account required");color:win.muted;font.pixelSize:10;elide:Text.ElideRight }
    Item { Layout.fillHeight:true }
}
