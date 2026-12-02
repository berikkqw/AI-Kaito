import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
ScrollView {
    id:root;clip:true
    property string category:"all"
    property bool editingDock:false
    readonly property var functions:[
        {id:"home",group:"assistant",icon:"home",tab:true},
        {id:"chat",group:"assistant",icon:"chat",tab:true},
        {id:"agents",group:"assistant",icon:"agents",tab:true},
        {id:"claude",group:"assistant",icon:"claude",tab:true},
        {id:"appearance",group:"assistant",icon:"spark"},
        {id:"whatsapp",group:"communication",icon:"whatsapp",tab:true},
        {id:"telegram",group:"communication",icon:"telegram",tab:true},
        {id:"instagram",group:"communication",icon:"instagram",tab:true},
        {id:"binance",group:"work",icon:"binance",tab:true},
        {id:"mail",group:"communication",icon:"mail",tab:true},
        {id:"inbox",group:"communication",icon:"inbox",tab:true},
        {id:"study",group:"work",icon:"study",dock:true},
        {id:"account",group:"assistant",icon:"personal"},
        {id:"work",group:"work",icon:"work",dock:true},
        {id:"business",group:"work",icon:"folder"},
        {id:"github",group:"work",icon:"github",tab:true},
        {id:"notes",group:"work",icon:"notes",tab:true},
        {id:"clipboard",group:"work",icon:"clipboard",tab:true},
        {id:"dictionary",group:"work",icon:"dictionary",dock:true},
        {id:"action_history",group:"work",icon:"action_history",dock:true},
        {id:"personal",group:"work",icon:"personal",dock:true},
        {id:"routines",group:"work",icon:"routines",dock:true},
        {id:"music",group:"devices",icon:"music",tab:true},
        {id:"timer",group:"devices",icon:"timer",tab:true},
        {id:"phone",group:"devices",icon:"phone",dock:true},
        {id:"camera",group:"devices",icon:"camera",tab:true},
        {id:"screen_help",group:"devices",icon:"screen_help",dock:true}
    ]
    function label(id) {
        if(id==="appearance")return win.t("Кейіпкерлер","Персонажи","Characters")
        if(id==="business")return win.t("Жұмыс орталығы","Рабочий центр","Work center")
        if(id==="account")return win.t("Менің профилім","Мой профиль","My profile")
        return win.tr("tab_"+id)
    }
    function categoryLabel(id) {
        if(id==="all")return win.t("Барлық функциялар","Все функции","All functions")
        if(id==="assistant")return win.t("Көмекші","Помощник","Assistant")
        if(id==="communication")return win.t("Байланыс","Общение","Communication")
        if(id==="work")return win.t("Оқу және жұмыс","Учёба и работа","Study and work")
        return win.t("Құрылғылар мен медиа","Устройства и медиа","Devices and media")
    }
    function open(row) {
        if(editingDock) { if(row.tab||row.dock)win.act("dock_toggle",{tab:row.id});return }
        if(row.tab)win.act("tab",{tab:row.id})
        else win.act(row.id)
    }
    ScrollBar.horizontal.policy:ScrollBar.AlwaysOff
    ColumnLayout { width:root.availableWidth;spacing:10
        RowLayout { Layout.fillWidth:true;spacing:5
            Repeater { model:[{id:"all",icon:"more"},{id:"assistant",icon:"agents"},{id:"communication",icon:"chat"},{id:"work",icon:"work"},{id:"devices",icon:"screen"}]
                ActionButton { required property var modelData;Layout.preferredWidth:32;Layout.preferredHeight:32;symbol:modelData.icon;text:root.categoryLabel(modelData.id);primary:root.category===modelData.id;onClicked:root.category=modelData.id }
            }
            Item { Layout.fillWidth:true }
            ActionButton { Layout.preferredWidth:32;Layout.preferredHeight:32;symbol:root.editingDock?"check":"pen";text:root.editingDock?win.t("Дайын","Готово","Done"):win.t("Төменгі панельді өзгерту","Настроить нижнюю панель","Customize bottom bar");primary:root.editingDock;onClicked:root.editingDock=!root.editingDock }
        }
        GridLayout { Layout.fillWidth:true;columns:Math.max(4,Math.floor(root.availableWidth/64));columnSpacing:8;rowSpacing:8
            Repeater { model:root.functions.filter(function(row){return root.category==="all"||row.group===root.category})
                DashboardTile { required property var modelData;Layout.fillWidth:true;Layout.preferredHeight:48;symbol:modelData.icon;text:root.label(modelData.id)
                    enabled:!root.editingDock||modelData.tab===true||modelData.dock===true
                    active:root.editingDock&&win.s.dockTabs.indexOf(modelData.id)>=0
                    subtitle:root.editingDock?(active?win.t("Панельден алу","Убрать с панели","Remove from bar"):win.t("Панельге қосу","Добавить на панель","Add to bar")):""
                    onClicked:root.open(modelData)
                }
            }
        }
    }
}
