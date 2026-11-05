import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
Item {
    Loader { anchors.fill:parent;asynchronous:false;source:({github:"GitHub.qml",dictionary:"Dictionary.qml",action_history:"ActionHistory.qml",study:"Study.qml",work:"WorkSessions.qml",phone:"PhonePairing.qml",personal:"Personal.qml",routines:"Routines.qml",screen_help:"ScreenHelp.qml",camera:"Camera.qml",home:"Home.qml",agents:"Agents.qml",mail:"Mail.qml",chat:"Chat.qml",notes:"Notes.qml",claude:"Claude.qml",timer:"TimerTab.qml",music:"Music.qml",inbox:"Inbox.qml",clipboard:"Clipboard.qml"})[win.panelTab]||"Chat.qml" }
}
