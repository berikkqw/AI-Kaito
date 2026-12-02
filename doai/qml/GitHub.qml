import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import QtQuick.Dialogs
ScrollView {
    id:root
    clip:true
    readonly property var ghState:win.s.github||({})
    Component.onCompleted:win.act("github_account")
    FileDialog { id:pick;nameFilters:["ZIP (*.zip)"];onVisibleChanged:win.dialogOpen=visible;onAccepted:win.act("github_select",{url:selectedFile.toString()}) }
    ColumnLayout {
        width:root.availableWidth-6
        RowLayout {
            Icon { name:"github";color:win.ink;width:24;height:24 }
            Text { text:root.ghState.owner?"GitHub · "+root.ghState.owner:"GitHub";color:win.ink;Layout.fillWidth:true }
            ActionButton { iconOnly:false;enabled:!root.ghState.busy;text:win.t("Кіру","Войти","Sign in");onClicked:win.act("github_login") }
        }
        ActionButton { iconOnly:false;Layout.fillWidth:true;symbol:"folder";text:win.t("Git үшін жұмыс жобасын таңдау","Выбрать рабочий проект для Git","Select a workspace project for Git");onClicked:win.act("workspace_open") }
        Text { Layout.fillWidth:true;wrapMode:Text.Wrap;color:win.muted;font.pixelSize:11;text:win.t("«Кайто, гит мәртебесі» · «гит соңғы коммиттер»","«Кайто, гит статус» · «гит последние коммиты»","“Kaito, Git status” · “Git history”") }
        ActionButton { iconOnly:false;Layout.fillWidth:true;symbol:"folder";enabled:!root.ghState.busy;text:root.ghState.filename||win.t("ZIP архивін осында тастаңыз","Перетащите ZIP сюда","Drop a ZIP here");onClicked:pick.open() }
        RoundedField { id:repo;Layout.fillWidth:true;placeholderText:win.t("Репозиторий атауы","Имя репозитория","Repository name");maximumLength:80 }
        ActionButton { iconOnly:false;primary:true;enabled:!!root.ghState.owner&&!!root.ghState.path&&!root.ghState.busy&&/^[A-Za-z0-9][A-Za-z0-9_.-]{0,79}$/.test(repo.text);text:win.t("Жеке репозиторий құру","Создать приватный репозиторий","Create private repository");onClicked:win.act("github_publish",{repo:repo.text}) }
        Text { Layout.fillWidth:true;wrapMode:Text.WrapAnywhere;color:win.muted;font.pixelSize:11;text:root.ghState.busy?win.tr("working"):root.ghState.status||"" }
    }
}

