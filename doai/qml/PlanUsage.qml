import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
ScrollView {
    id:root;clip:true
    readonly property var plan:win.s.plans[win.s.planSource]||({})
    readonly property var buckets:plan.buckets||[]
    readonly property var bucket:buckets[Math.max(0,Math.min(buckets.length-1,selection.currentIndex))]||({windows:[]})
    ColumnLayout { width:root.availableWidth;spacing:10
        RowLayout { Layout.fillWidth:true
            ActionButton { iconOnly:false;symbol:"claude";text:"Claude";primary:win.s.planSource==="claude";onClicked:win.act("plan",{source:"claude"}) }
            ActionButton { iconOnly:false;symbol:"hexagon";text:"Codex";primary:win.s.planSource==="codex";onClicked:win.act("plan",{source:"codex"}) }
            Item { Layout.fillWidth:true }
            Text { text:win.tr("remaining");color:win.muted;font.pixelSize:12 }
            ActionButton { visible:win.s.planSource==="codex";symbol:"refresh";text:win.tr("refresh");enabled:win.s.monitorCodex&&!win.s.planLoading;onClicked:win.act("plan_refresh") }
        }
        RoundedCombo { id:selection;visible:root.buckets.length>1;Layout.fillWidth:true;model:root.buckets;textRole:"name" }
        Text { text:(root.bucket.plan?root.bucket.plan+" · ":"")+(root.plan.updated?win.tr("updated_at")+" "+new Date(root.plan.updated*1000).toLocaleTimeString(Qt.locale(win.s.language),"HH:mm"):win.tr("quota_unreported"));color:win.muted;font.pixelSize:12;Layout.fillWidth:true;wrapMode:Text.Wrap }
        Repeater { model:root.bucket.windows||[]
            Rectangle { required property var modelData;Layout.fillWidth:true;implicitHeight:57;radius:14;color:win.raised;border.color:win.line
                RowLayout { anchors.fill:parent;anchors.margins:12;spacing:10
                    Text { text:win.duration(modelData.minutes);color:win.ink;font.pixelSize:12;Layout.preferredWidth:62 }
                    ColumnLayout { Layout.fillWidth:true;spacing:6
                        Rectangle { Layout.fillWidth:true;height:4;radius:2;color:win.line
                            Rectangle { width:parent.width*(modelData.resets&&modelData.resets<=win.s.now?0:modelData.remaining/100);height:4;radius:2;color:win.ink }
                        }
                        Text { text:win.tr("resets_at")+" · "+win.resetText(modelData.resets);color:win.muted;font.pixelSize:12;Layout.fillWidth:true;elide:Text.ElideRight }
                    }
                    Text { text:modelData.resets&&modelData.resets<=win.s.now?"—":Math.round(modelData.remaining)+"%";color:win.ink;font.pixelSize:18;Layout.preferredWidth:50;horizontalAlignment:Text.AlignRight }
                }
            }
        }
        Text { visible:!root.buckets.length;text:win.tr(win.s.planSource==="codex"?"codex_plan_help":"claude_plan_help");color:win.muted;Layout.fillWidth:true;wrapMode:Text.Wrap;font.pixelSize:12 }
        RoundedCheck { visible:win.s.planSource==="codex";text:win.tr("monitor_codex");checked:win.s.monitorCodex;onClicked:win.act("plan_monitor",{enabled:checked}) }
        Text { visible:win.s.planSource==="codex"&&(win.s.planLoading||win.s.planError.length>0);text:win.s.planLoading?win.tr("working"):win.s.planError;Layout.fillWidth:true;wrapMode:Text.Wrap;color:win.muted;font.pixelSize:12 }
        Row { spacing:6
            ActionButton { iconOnly:false;symbol:"claude";text:win.tr("open_agent");onClicked:win.act("launch_agent",{id:win.s.planSource==="codex"?"catalog_codex":"claude_cli"}) }
            ActionButton { visible:win.s.planSource==="claude";iconOnly:false;symbol:"link";text:win.tr("install_hooks");onClicked:win.act("install_hooks") }
        }
    }
}
