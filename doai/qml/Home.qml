import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
ColumnLayout {
    id:root;spacing:9
    readonly property var selected:win.activeAgentRow
    readonly property var shortcuts:win.s.homeAgentsCustom?(win.s.homeAgents||[]).map(function(id){return win.agentItems.find(function(a){return a.id===id})}).filter(function(a){return !!a}):win.agentItems.filter(function(a){return a.kind!=="launcher"&&a.kind!=="setup"}).slice(0,6)
    RowLayout { Layout.fillWidth:true;Layout.minimumHeight:125;Layout.maximumHeight:125;Layout.preferredHeight:125;spacing:9

    Rectangle {
        Layout.fillWidth:true;Layout.preferredWidth:310;Layout.fillHeight:true;radius:win.corner;color:win.raised;border.color:win.tint(win.accent,0.22)
        Rectangle { anchors.fill:parent;radius:parent.radius;opacity:win.lightStrength*(win.dark?.2:.14);gradient:Gradient { orientation:Gradient.Horizontal;GradientStop { position:0;color:win.illuminationColor } GradientStop { position:1;color:"transparent" } } }
        GlowFrame { anchors.fill:parent;radius:win.corner;light:win.illuminationColor;strength:win.lightStrength*.55 }
        Mascot { objectName:"homeMusicMascot";x:13;anchors.verticalCenter:parent.verticalCenter;width:66;height:66;skin:win.s.skin;mood:win.characterMood;animate:!win.s.reduceMotion;gazeX:win.character.gazeX;gazeY:win.character.gazeY;speechLevel:win.character.speechLevel;speechMouth:win.character.speechMouth;speechRound:win.character.speechRound;speechWide:win.character.speechWide;reactionSerial:win.character.reactionSerial
            TapHandler { onTapped:win.act("poke");onLongPressed:win.act("pet") }
        }
        ColumnLayout { x:90;y:13;width:parent.width-103;height:parent.height-26;spacing:6
            RowLayout { Layout.fillWidth:true;spacing:6
                Image { objectName:"homeAlbumCover";visible:!!win.nowPlaying.artwork;source:win.nowPlaying.artwork||"";Layout.preferredWidth:22;Layout.preferredHeight:22;sourceSize.width:48;sourceSize.height:48;fillMode:Image.PreserveAspectFit;asynchronous:true }
                Rectangle { width:6;height:6;radius:3;color:win.statusColor(root.selected) }
                Text { text:win.s.name||"Kaito";color:win.muted;font.pixelSize:11;font.letterSpacing:1;elide:Text.ElideRight;Layout.fillWidth:true }
            }
            Text { objectName:"homeNowPlaying";text:win.nowPlaying.session||win.nowPlaying.playing?(win.nowPlaying.playing?"♫ ":win.t("Пауза · ","Пауза · ","Paused · "))+win.nowPlaying.title:win.t("Қайдан бастаймыз?","С чего начнём?","Let’s begin");Layout.fillWidth:true;maximumLineCount:2;elide:Text.ElideRight;wrapMode:Text.Wrap;color:win.ink;font.pixelSize:13;font.weight:Font.DemiBold
                TapHandler { enabled:!!win.nowPlaying.title;onTapped:win.act("tab",{tab:"music"}) }
            }
            Item { Layout.fillHeight:true }
            RowLayout { Layout.fillWidth:true;spacing:5
                ActionButton { symbol:"chat";text:win.tr("tab_chat");primary:true;width:33;onClicked:win.act("chat_new",{mode:"general",agent:win.s.activeAgent}) }
                ActionButton { symbol:"study";text:win.tr("tab_study");accent:win.sectionColor("study");tinted:true;width:33;onClicked:win.act("chat_new",{mode:"study",agent:win.s.activeAgent}) }
                ActionButton { symbol:"folder";text:win.tr("tab_work");accent:win.sectionColor("work");tinted:true;width:33;onClicked:win.act("workspace_open") }
            }
        }
    }
    Rectangle {
        Layout.preferredWidth:166;Layout.fillHeight:true;radius:win.corner;color:win.raised;border.color:win.line
        ColumnLayout { anchors.fill:parent;anchors.margins:10;spacing:6
            RowLayout { Layout.fillWidth:true
                Icon { name:"agents";color:win.muted;Layout.preferredWidth:16;Layout.preferredHeight:16 }
                Item { Layout.fillWidth:true }
                ActionButton { width:23;height:23;symbol:"plus";text:win.tr("agent_catalog");onClicked:win.act("catalog") }
                ActionButton { width:23;height:23;symbol:"more";text:win.tr("tab_agents");onClicked:win.act("home_agents") }
            }
            GridLayout { columns:3;columnSpacing:6;rowSpacing:6;Layout.fillWidth:true
                Repeater { model:root.shortcuts
                    Button { id:agentButton;required property var modelData;Layout.fillWidth:true;Layout.preferredWidth:42;implicitHeight:32;hoverEnabled:true;Accessible.name:modelData.name
                        background:Rectangle { radius:11;color:win.glass?win.tint(win.ink,.04):win.dark?"#0A0D13":"#EEF1F6";border.color:win.s.activeAgent===modelData.id?win.tint(win.brandColor(modelData),0.6):win.line
                            Rectangle { anchors.fill:parent;radius:parent.radius;gradient:Gradient { GradientStop { position:0;color:win.tint(win.brandColor(agentButton.modelData),agentButton.hovered?.18:.09) } GradientStop { position:1;color:"transparent" } } }
                            GlowFrame { anchors.fill:parent;radius:11;light:win.brandColor(agentButton.modelData);strength:win.s.activeAgent===agentButton.modelData.id?win.lightStrength*.45:0 }
                            Behavior on color { ColorAnimation { duration:win.s.reduceMotion?0:150 } }
                        }
                        contentItem:Item { BrandLogo { anchors.centerIn:parent;agent:modelData;width:20;height:20 } }
                        Rectangle { anchors.right:parent.right;anchors.top:parent.top;anchors.margins:4;width:5;height:5;radius:2.5;color:win.statusColor(modelData) }
                        onClicked:{win.focusedAgentId=modelData.id;win.act(modelData.kind==="launcher"?"launch_agent":"select_agent",{id:modelData.id})}
                        CompactTip { visible:agentButton.hovered;text:modelData.name+" · "+win.statusText(modelData) }
                    }
                }
            }
            Item { Layout.fillHeight:true }
        }
    }
    }

}
