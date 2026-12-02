import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
ColumnLayout {
    spacing:6
    Text { text:win.t("Басты бетке 6 агентке дейін","До 6 агентов на главной","Up to 6 home agents");color:win.ink;font.pixelSize:14;font.weight:Font.DemiBold }
    Text { text:win.t("Белгілеу үшін басыңыз. Қайта бассаңыз алынады.","Нажмите для выбора или удаления.","Click to select or remove.");color:win.muted;font.pixelSize:11 }
    ListView { Layout.fillWidth:true;Layout.fillHeight:true;Layout.minimumHeight:0;clip:true;spacing:5;model:win.agentItems;ScrollBar.vertical:SlimScrollBar {}
        delegate:ItemDelegate { required property var modelData;width:ListView.view.width;height:42
            readonly property bool picked:win.s.homeAgentsCustom?(win.s.homeAgents||[]).indexOf(modelData.id)>=0:win.agentItems.filter(function(a){return a.kind!=="launcher"&&a.kind!=="setup"}).slice(0,6).some(function(a){return a.id===modelData.id})
            background:Rectangle { radius:13;color:parent.picked?win.hoverFill:win.raised;border.color:parent.picked?win.ink:win.line }
            contentItem:RowLayout { spacing:9;BrandLogo { agent:modelData;Layout.preferredWidth:24;Layout.preferredHeight:24 } Text { text:modelData.name;color:win.ink;font.pixelSize:12;elide:Text.ElideRight;Layout.fillWidth:true } Icon { visible:parent.parent.picked;name:"check";width:18;height:18;color:win.ink } }
            onClicked:win.act("home_agent_toggle",{id:modelData.id})
        }
    }
}
