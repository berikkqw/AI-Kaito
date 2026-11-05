import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
ColumnLayout {
    id:root
    property var answers: ({})
    function setAnswer(question,value) { var next=Object.assign({},answers);next[question]=value;answers=next }
    ScrollView { Layout.fillWidth:true;Layout.fillHeight:true;clip:true
        ColumnLayout { width:parent.width;spacing:8
            Repeater { model:win.s.approval.questions||[]
                ColumnLayout { required property var modelData; id:questionRow; Layout.fillWidth:true
                    Text { text:questionRow.modelData.question;color:win.ink;wrapMode:Text.Wrap;Layout.fillWidth:true }
                    Repeater { model:questionRow.modelData.options||[]
                        RoundedCheck { required property var modelData; text:modelData.label;Layout.fillWidth:true
                            checked:(root.answers[questionRow.modelData.question]||"").split(", ").indexOf(modelData.label)>=0
                            onToggled: { var question=questionRow.modelData.question; var chosen=(root.answers[question]||"").split(", ").filter(x=>x.length>0);if(!questionRow.modelData.multiSelect) chosen=[];chosen=chosen.filter(x=>x!==modelData.label);if(checked)chosen.push(modelData.label);root.setAnswer(question,chosen.join(", ")) }
                        }
                    }
                    RoundedField { placeholderText:win.tr("answer");Layout.fillWidth:true;onTextEdited:root.setAnswer(questionRow.modelData.question,text) }
                }
            }
        }
    }
    Text { text:(win.s.approval.remaining||0)+"s";color:win.muted }
    RowLayout { ActionButton { iconOnly:false; text:win.tr("send");primary:true;onClicked:win.act("question_answer",{id:win.s.approval.id,answers:root.answers}) } ActionButton { iconOnly:false; text:win.tr("cancel");onClicked:win.act("decision",{id:win.s.approval.id,allow:false}) } }
}
