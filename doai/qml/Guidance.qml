import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
ColumnLayout {
    id:root;spacing:10
    function t(kk,ru,en){return win.s.language==="kk"?kk:win.s.language==="ru"?ru:en}
    Text { text:root.t("Экрандағы бағыт","Подсказки на экране","On-screen guidance");color:win.ink;font.pixelSize:14;font.weight:Font.DemiBold }
    Text { text:root.t("Нұсқау түсірілген суретке негізделген. Батырманы өзіңіз басасыз.","Подсказки основаны на снимке. Нажимайте кнопки самостоятельно.","Guidance is based on the captured screen. You click controls yourself.");color:win.muted;wrapMode:Text.Wrap;font.pixelSize:11;Layout.fillWidth:true }
    Rectangle { Layout.fillWidth:true;Layout.fillHeight:true;radius:18;color:win.raised
        Text { anchors.fill:parent;anchors.margins:14;verticalAlignment:Text.AlignVCenter;text:win.s.guide.steps.length?(win.s.guide.index+1)+" / "+win.s.guide.steps.length+"\n\n"+win.s.guide.steps[win.s.guide.index].text:root.t("Көрсетілетін қадам табылмады.","Подходящих шагов не найдено.","No visible step was identified.");textFormat:Text.PlainText;color:win.ink;font.pixelSize:14;wrapMode:Text.Wrap }
    }
    RowLayout { Layout.fillWidth:true
        ActionButton { symbol:"back";text:win.tr("back");enabled:win.s.guide.index>0;onClicked:win.act("guide_step",{delta:-1}) }
        ActionButton { Layout.fillWidth:true;symbol:"screen";iconOnly:false;text:root.t("8 секунд көрсету","Показать на 8 секунд","Highlight for 8 seconds");enabled:win.s.guide.steps.length>0;onClicked:win.act("guide_show") }
        ActionButton { symbol:"play";text:root.t("Келесі","Далее","Next");enabled:win.s.guide.index+1<win.s.guide.steps.length;onClicked:win.act("guide_step",{delta:1}) }
        ActionButton { symbol:"close";text:win.tr("close");onClicked:win.act("guide_close") }
    }
}
