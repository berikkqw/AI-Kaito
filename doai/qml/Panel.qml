import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
Item {
    Loader { anchors.fill:parent;asynchronous:true;source:({home:"Home.qml",agents:"Agents.qml",mail:"Mail.qml",chat:"Chat.qml",notes:"Notes.qml",claude:"Claude.qml",timer:"TimerTab.qml",music:"Music.qml",inbox:"Inbox.qml",clipboard:"Clipboard.qml"})[win.s.tab]||"Chat.qml" }
}
