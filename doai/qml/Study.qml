import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import QtQuick.Dialogs
ColumnLayout {
    id:root;spacing:6
    property bool finding:false
    property string folderUrl:""
    property int cardIndex:0
    property bool revealed:false
    readonly property var cards:win.s.study.cards||[]
    readonly property string cardsKey:JSON.stringify(cards)
    onCardsKeyChanged:{cardIndex=0;revealed=false}
    FolderDialog { id:folder;onAccepted:root.folderUrl=selectedFolder.toString();onVisibleChanged:win.dialogOpen=visible }

    function t(kk,ru,en){return win.s.language==="kk"?kk:win.s.language==="ru"?ru:en}
    FileDialog { id:document;title:root.t("Оқу құжаты","Учебный документ","Learning document");nameFilters:["Documents (*.pdf *.docx *.txt *.md)"];onAccepted:win.act("study_import",{url:selectedFile.toString()});onVisibleChanged:{win.dialogOpen=visible} }
    RowLayout { Layout.fillWidth:true
        Text { text:win.s.study.name||root.t("Оқу көмекшісі","Учебный помощник","Study helper");color:win.ink;font.pixelSize:14;font.weight:Font.DemiBold;elide:Text.ElideMiddle;Layout.fillWidth:true }
        ActionButton { symbol:root.finding?"back":"search";text:root.t("Папкадан іздеу","Поиск в папке","Search folder");onClicked:root.finding=!root.finding }
        ActionButton { symbol:"folder";text:win.tr("open");enabled:!win.s.study.loading&&!win.s.study.busy;onClicked:document.open() }
        ActionButton { symbol:"close";text:win.tr("clear_chat");onClicked:win.act("study_clear") }
    }
    RowLayout { visible:!root.finding&&!root.cards.length&&!win.s.draftReady;Layout.fillWidth:true
        RoundedField { id:topic;objectName:"studyTopic";Layout.fillWidth:true;maximumLength:1500;placeholderText:root.t("Қай тақырыпты оқимыз?","Какую тему изучаем?","What shall we learn?");onAccepted:learn.clicked() }
        ActionButton { id:learn;symbol:"study";text:root.t("Тақырыпты түсіндір","Объяснить тему","Explain topic");enabled:topic.text.trim().length>0&&!win.s.study.busy&&!win.s.busy;onClicked:win.act("study_topic",{topic:topic.text}) }
    }
    RowLayout { visible:root.finding;Layout.fillWidth:true
        ActionButton { symbol:"folder";text:root.folderUrl||root.t("Папка таңдаңыз","Выберите папку","Choose folder");onClicked:folder.open() }
        RoundedField { id:search;Layout.fillWidth:true;placeholderText:root.t("Папка ішінен іздеу…","Искать в папке…","Search in folder…");onAccepted:find.clicked() }
        ActionButton { id:find;symbol:"search";text:win.tr("search");enabled:root.folderUrl.length>0&&search.text.trim().length>=2&&!win.s.folderSearch.busy;onClicked:win.act("folder_search",{url:root.folderUrl,query:search.text}) }
    }
    Text { visible:root.finding;text:win.s.folderSearch.status||root.t("Таңдалған папкада жергілікті іздеу","Локальный поиск в выбранной папке","Local search in the selected folder");color:win.muted;font.pixelSize:11;Layout.fillWidth:true;wrapMode:Text.Wrap }
    ListView { visible:root.finding;Layout.fillWidth:true;Layout.fillHeight:true;clip:true;spacing:5;model:win.s.folderSearch.results||[]
        delegate:ItemDelegate { required property var modelData;required property int index;width:ListView.view.width;height:78
            background:Rectangle { radius:13;color:parent.hovered?win.surface:win.raised }
            contentItem:Column { spacing:4
                Text { width:parent.width;text:modelData.name+" · "+modelData.label;textFormat:Text.PlainText;color:win.ink;font.pixelSize:12;elide:Text.ElideMiddle }
                Text { width:parent.width;text:modelData.snippet;textFormat:Text.PlainText;color:win.muted;font.pixelSize:11;wrapMode:Text.Wrap;maximumLineCount:3;elide:Text.ElideRight }
            }
            onClicked:{win.act("study_hit",{index:index});root.finding=false;question.text=search.text}
        }
        ScrollBar.vertical:SlimScrollBar {}
    }
    Text { visible:!root.finding&&text.length>0;text:win.s.study.status||(win.s.study.name?"":root.t("PDF, Word немесе мәтін таңдаңыз","Выберите PDF, Word или текст","Choose a PDF, Word or text file"));color:win.muted;font.pixelSize:11;Layout.fillWidth:true;wrapMode:Text.Wrap }
    ScrollView { visible:!root.finding&&!root.cards.length;Layout.fillWidth:true;Layout.fillHeight:true;clip:true
        TextArea { text:win.s.study.answer;readOnly:true;selectByMouse:true;wrapMode:TextEdit.Wrap;color:win.ink;font.pixelSize:13;background:Rectangle { color:win.raised;radius:16 } padding:10 }
    }
    Rectangle { visible:!root.finding&&root.cards.length>0;Layout.fillWidth:true;Layout.fillHeight:true;radius:18;color:win.raised;border.color:win.line
        ScrollView { anchors.fill:parent;anchors.margins:12;anchors.bottomMargin:38;clip:true
            TextArea { text:root.cards.length?(root.revealed?root.cards[Math.min(root.cardIndex,root.cards.length-1)].answer:root.cards[Math.min(root.cardIndex,root.cards.length-1)].question):"";readOnly:true;wrapMode:TextEdit.Wrap;color:win.ink;font.pixelSize:14;background:null }
        }
        Row { anchors.bottom:parent.bottom;anchors.bottomMargin:5;anchors.horizontalCenter:parent.horizontalCenter;spacing:10
            ActionButton { symbol:"back";text:root.t("Алдыңғы","Назад","Previous");enabled:root.cardIndex>0;onClicked:{root.cardIndex--;root.revealed=false} }
            ActionButton { symbol:"refresh";iconOnly:false;text:(root.cardIndex+1)+" / "+root.cards.length+" · "+root.t("Аудару","Перевернуть","Flip");onClicked:root.revealed=!root.revealed }
            ActionButton { symbol:"play";text:root.t("Келесі","Дальше","Next");enabled:root.cardIndex<root.cards.length-1;onClicked:{root.cardIndex++;root.revealed=false} }
        }
    }
    ActionButton { visible:!root.finding&&win.s.draftReady;symbol:"pen";iconOnly:false;text:root.t("Жауап өрісіне қою","Вставить в поле ответа","Put in reply field");enabled:!win.s.study.busy;onClicked:win.act("apply_reply_draft") }
    RowLayout { visible:!root.finding&&!win.s.draftReady;Layout.fillWidth:true
        Repeater { model:[{id:"summary",text:root.t("Конспект","Конспект","Notes")},{id:"explain",text:root.t("Түсіндір","Объясни","Explain")},{id:"quiz",text:root.t("Тест","Тест","Quiz")},{id:"cards",text:root.t("Карта","Карточки","Cards")}]
            ActionButton { required property var modelData;iconOnly:false;symbol:modelData.id==="quiz"?"check":"notes";text:modelData.text;Layout.fillWidth:true;enabled:!!win.s.study.name&&!win.s.study.busy;onClicked:win.act("study_run",{operation:modelData.id}) }
        }
    }
    RowLayout { visible:!root.finding&&!root.cards.length&&!win.s.draftReady;Layout.fillWidth:true
        RoundedField { id:question;Layout.fillWidth:true;placeholderText:root.t("Сұрақ не тест жауабы…","Вопрос или ответ на тест…","Question or quiz answer…");enabled:!win.s.study.busy;onAccepted:send.clicked() }
        ActionButton { id:send;symbol:"send";text:win.tr("send");primary:true;enabled:question.text.trim().length>0&&!!win.s.study.name&&!win.s.study.busy;onClicked:{win.act("study_run",{operation:win.s.study.exercise?"grade":"ask",question:question.text});question.text=""} }
    }
}
