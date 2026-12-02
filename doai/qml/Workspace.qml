import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import QtQuick.Dialogs
ScrollView {
 id:root;clip:true
 readonly property var state:win.s.workspace||({projects:[],routes:{},comparison:[],plan:[]})
 readonly property var selected:state.projects.find(function(r){return r.id===root.state.current})||({memory:"",tasks:"",chats:[]})
 readonly property var agents:win.agentItems.filter(function(r){return r.kind!=="launcher"&&r.kind!=="setup"})
 FolderDialog { id:folder;onAccepted:folderPath.text=selectedFolder.toString();onVisibleChanged:win.dialogOpen=visible }
 ColumnLayout { width:root.availableWidth;spacing:9
  RowLayout { Layout.fillWidth:true
   Icon { name:"folder";color:win.accent;Layout.preferredWidth:22;Layout.preferredHeight:22 }
   Text { text:win.t("Жұмыс кеңістігі","Рабочее пространство","Workspace");color:win.ink;font.pixelSize:15;font.weight:Font.DemiBold;elide:Text.ElideRight;Layout.fillWidth:true }
   ActionButton { visible:root.state.busy;symbol:"stop";text:win.tr("cancel");onClicked:win.act("task_cancel") }
   ActionButton { symbol:"routines";text:win.tr("tab_routines");onClicked:win.act("routines") }
   ActionButton { symbol:"close";text:win.tr("close");onClicked:win.act("tab",{tab:"chat"}) }
  }
  RoundedCheck { text:win.t("Тапсырмаға агентті автоматты таңдау","Автовыбор агента для задачи","Choose an agent for each task");checked:root.state.auto;onToggled:win.act("workspace_auto",{enabled:checked}) }
  Repeater { model:[{id:"code",label:win.t("Код","Код","Code")},{id:"study",label:win.t("Оқу","Учёба","Study")},{id:"writing",label:win.t("Мәтін","Текст","Writing")},{id:"vision",label:win.t("Экран","Экран","Screen")}]
   RowLayout { required property var modelData;Layout.fillWidth:true
    Text { text:modelData.label;color:win.muted;Layout.preferredWidth:70 }
    RoundedCombo { Layout.fillWidth:true;model:[{id:"",name:win.t("Авто","Авто","Auto")}].concat(root.agents.filter(function(r){return modelData.id!=="vision"||r.id==="ollama"||r.id==="anthropic"}));textRole:"name";valueRole:"id";currentIndex:Math.max(0,model.findIndex(function(r){return r.id===root.state.routes[modelData.id]}));onActivated:win.act("workspace_route",{category:modelData.id,agent:currentValue}) }
   }
  }
  Text { text:win.t("Жобалар","Проекты","Projects");color:win.ink;font.pixelSize:13;font.weight:Font.DemiBold;Layout.topMargin:3 }
  RoundedCombo { Layout.fillWidth:true;model:root.state.projects;textRole:"name";valueRole:"id";currentIndex:root.state.projects.findIndex(function(r){return r.id===root.state.current});onActivated:win.act("workspace_select",{id:currentValue}) }
  RowLayout { Layout.fillWidth:true
   RoundedField { id:projectName;placeholderText:win.t("Жаңа жоба","Новый проект","New project");Layout.fillWidth:true }
   ActionButton { symbol:"plus";text:win.tr("add");enabled:projectName.text.trim().length>0;onClicked:{win.act("workspace_create",{name:projectName.text,folder:folderPath.text});projectName.text=""} }
  }
  RowLayout { Layout.fillWidth:true
   RoundedField { id:folderPath;placeholderText:win.t("Жоба папкасы (міндетті емес)","Папка проекта (необязательно)","Project folder (optional)");Layout.fillWidth:true }
   ActionButton { symbol:"folder";text:win.tr("open");onClicked:folder.open() }
  }
  ColumnLayout { visible:!!root.state.current;Layout.fillWidth:true
   Text { text:root.selected.folder||"";color:win.muted;elide:Text.ElideMiddle;Layout.fillWidth:true }
   TextArea { id:memory;Layout.fillWidth:true;Layout.preferredHeight:70;text:root.selected.memory||"";color:win.ink;placeholderText:win.t("Жобаның жеке жады · компьютерде сақталады","Память проекта · хранится локально","Project memory · stored locally");wrapMode:TextEdit.Wrap }
   TextArea { id:tasks;Layout.fillWidth:true;Layout.preferredHeight:70;text:root.selected.tasks||"";color:win.ink;placeholderText:win.t("Тапсырмалар","Задачи","Tasks");wrapMode:TextEdit.Wrap }
   RowLayout {
    ActionButton { symbol:"check";text:win.tr("save");onClicked:win.act("workspace_save",{memory:memory.text,tasks:tasks.text}) }
    ActionButton { symbol:"chat";text:win.t("Осы чатты қосу","Привязать этот чат","Link this chat");onClicked:win.act("workspace_link") }
    ActionButton { symbol:"folder";text:win.tr("open");enabled:!!root.selected.folder;onClicked:win.act("workspace_folder") }
   }
   Repeater { model:root.selected.chats||[]
    Button { required property string modelData;text:(win.s.chatThreads||[]).find(function(r){return r.id===modelData})?.title||modelData.slice(0,8);onClicked:win.act("workspace_chat",{id:modelData}) }
   }
  }
  Text { text:win.t("Соңғы жауапты сақтау","Сохранить последний ответ","Export last answer");color:win.ink;font.pixelSize:14 }
  Flow { Layout.fillWidth:true;spacing:4
   Repeater { model:["docx","pdf","xlsx","pptx","md"]
    Button { required property string modelData;text:modelData.toUpperCase();enabled:!root.state.busy;onClicked:win.act("workspace_export",{format:modelData}) }
   }
  }
  Text { text:win.t("Екі агентті салыстыру","Сравнить двух агентов","Compare two agents");color:win.ink;font.pixelSize:14 }
  RowLayout { Layout.fillWidth:true
   RoundedCombo { id:first;Layout.fillWidth:true;model:root.agents;textRole:"name";valueRole:"id" }
   RoundedCombo { id:second;Layout.fillWidth:true;model:root.agents;textRole:"name";valueRole:"id";currentIndex:1 }
  }
  TextArea { id:question;Layout.fillWidth:true;Layout.preferredHeight:65;color:win.ink;placeholderText:win.t("Бір сұрақ — екі жауап","Один вопрос — два ответа","One question, two answers");wrapMode:TextEdit.Wrap }
  ActionButton { symbol:"agents";iconOnly:false;text:win.t("Салыстыру","Сравнить","Compare");enabled:!root.state.busy&&question.text.length>0&&first.currentValue!==second.currentValue;onClicked:win.act("workspace_compare",{first:first.currentValue,second:second.currentValue,prompt:question.text}) }
  Repeater { model:root.state.comparison
   ColumnLayout { required property var modelData;Layout.fillWidth:true
    Text { text:modelData.agent;color:win.accent;font.bold:true }
    TextArea { text:modelData.answer;readOnly:true;selectByMouse:true;wrapMode:TextEdit.Wrap;Layout.fillWidth:true;color:win.ink }
   }
  }
  ActionButton { symbol:"folder";iconOnly:false;text:win.t("Жұмыс үстелін реттеу жоспары","План уборки рабочего стола","Preview desktop organization");enabled:!root.state.busy;onClicked:win.act("workspace_plan") }
  Repeater { model:root.state.plan
   Text { required property var modelData;text:modelData.source+" → "+modelData.destination;color:win.muted;wrapMode:Text.Wrap;Layout.fillWidth:true;font.pixelSize:11 }
  }
  RowLayout { visible:root.state.plan.length>0
   ActionButton { symbol:"check";iconOnly:false;text:win.t("Әр қадамды растау","Подтвердить каждый шаг","Review each step");enabled:!root.state.busy;onClicked:win.act("workspace_execute") }
   ActionButton { symbol:"close";text:win.tr("cancel");onClicked:win.act("workspace_dismiss_plan") }
  }
  Text { text:root.state.error||root.state.result||"";color:root.state.error?win.negative:win.muted;wrapMode:Text.Wrap;Layout.fillWidth:true }
 }
}
