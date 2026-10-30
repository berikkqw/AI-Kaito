import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import QtQuick.Dialogs
ColumnLayout {
    id:root;spacing:6
    function t(kk,ru,en){return win.s.language==="kk"?kk:win.s.language==="ru"?ru:en}
    FileDialog { id:document;title:root.t("Оқу құжаты","Учебный документ","Learning document");nameFilters:["Documents (*.pdf *.docx *.txt *.md)"];onAccepted:win.act("study_import",{url:selectedFile.toString()});onVisibleChanged:{win.dialogOpen=visible} }
    RowLayout { Layout.fillWidth:true
        Text { text:win.s.study.name||root.t("Оқу көмекшісі","Учебный помощник","Study helper");color:win.ink;font.pixelSize:14;font.weight:Font.DemiBold;elide:Text.ElideMiddle;Layout.fillWidth:true }
        ActionButton { symbol:"folder";text:win.tr("open");enabled:!win.s.study.loading&&!win.s.study.busy;onClicked:document.open() }
        ActionButton { symbol:"close";text:win.tr("clear_chat");onClicked:win.act("study_clear") }
    }
    Text { text:win.s.study.status||root.t("PDF, Word немесе мәтін таңдаңыз","Выберите PDF, Word или текст","Choose a PDF, Word or text file");color:win.muted;font.pixelSize:11;Layout.fillWidth:true;wrapMode:Text.Wrap;visible:text.length>0 }
    ScrollView { Layout.fillWidth:true;Layout.fillHeight:true;clip:true
        TextArea { text:win.s.study.answer;readOnly:true;selectByMouse:true;wrapMode:TextEdit.Wrap;color:win.ink;font.pixelSize:13;background:Rectangle { color:win.raised;radius:16 } padding:10 }
    }
    RowLayout { Layout.fillWidth:true
        Repeater { model:[{id:"summary",text:root.t("Конспект","Конспект","Notes")},{id:"explain",text:root.t("Түсіндір","Объясни","Explain")},{id:"quiz",text:root.t("Тексер","Проверь","Quiz")}]
            ActionButton { required property var modelData;iconOnly:false;symbol:modelData.id==="quiz"?"check":"notes";text:modelData.text;Layout.fillWidth:true;enabled:!!win.s.study.name&&!win.s.study.busy;onClicked:win.act("study_run",{operation:modelData.id}) }
        }
    }
    RowLayout { Layout.fillWidth:true
        RoundedField { id:question;Layout.fillWidth:true;placeholderText:root.t("Сұрақ не тест жауабы…","Вопрос или ответ на тест…","Question or quiz answer…");enabled:!win.s.study.busy;onAccepted:send.clicked() }
        ActionButton { id:send;symbol:"send";text:win.tr("send");primary:true;enabled:question.text.trim().length>0&&!!win.s.study.name&&!win.s.study.busy;onClicked:{win.act("study_run",{operation:win.s.study.exercise?"grade":"ask",question:question.text});question.text=""} }
    }
}
