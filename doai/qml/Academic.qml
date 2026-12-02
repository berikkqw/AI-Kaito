import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import QtQuick.Dialogs
ColumnLayout {
    id:root;objectName:"academicPage";spacing:5
    readonly property var state:win.s.academic||({})
    property string page:"agents"
    property string authPage:"login"
    property int editId:0
    readonly property bool signedIn:!!state.authenticated
    onSignedInChanged:if(!signedIn){page="agents";editId=0;if(agentName){agentName.clear();notes.clear();price.clear();latency.clear();quality.clear();category.clear();search.clear();categoryFilter.clear();historySearch.clear();recipient.clear();profilePassword.clear();oldPassword.clear();newPassword.clear();newConfirm.clear();smtpPassword.clear();resetCode.clear();resetPassword.clear();resetConfirm.clear();loginPassword.clear();signupConfirm.clear();sortBox.currentIndex=0;historyKind.currentIndex=0}}
    function weight(key){var weights=state.prefs.weights||{};return String(typeof weights[key]==="number"?weights[key]:1)}
    function l(kk,ru,en){return win.t(kk,ru,en)}
    function call(op,data){win.act("academic_"+op,data||{})}
    function edit(row){editId=row.id||0;agentName.text=row.name||"";price.text=row.price===undefined?"":String(row.price);latency.text=row.latency===undefined?"":String(row.latency);quality.text=row.quality===undefined?"":String(row.quality);notes.text=row.notes||"";category.text=row.category||"";page="edit"}
    function filter(){call("filter",{query:search.text,category:categoryFilter.text,sort:sortBox.values[sortBox.currentIndex]})}
    component Field:RoundedField { Layout.fillWidth:true;Layout.minimumWidth:0 }
    component LabelText:Text { Layout.fillWidth:true;color:win.muted;font.pixelSize:11;wrapMode:Text.Wrap;textFormat:Text.PlainText }
    FileDialog { id:saveReport;fileMode:FileDialog.SaveFile;nameFilters:[exportFormat.currentText.toUpperCase()+" (*."+exportFormat.currentText+")"];defaultSuffix:exportFormat.currentText;onVisibleChanged:win.dialogOpen=visible;onAccepted:root.call("export",{url:selectedFile.toString()}) }
    Dialog { id:deleteDialog;property int recordId:0;modal:true;title:root.l("Агентті өшіру?","Удалить агента?","Delete agent?");standardButtons:Dialog.Yes|Dialog.No;onVisibleChanged:win.dialogOpen=visible;onAccepted:root.call("delete",{id:recordId}) }
    Dialog { id:aiConsent;modal:true;width:Math.min(320,win.width-30);title:root.l("Деректерді ЖИ-ға жіберу","Отправить данные ИИ","Send data to AI");standardButtons:Dialog.Ok|Dialog.Cancel;onVisibleChanged:win.dialogOpen=visible;onAccepted:root.call("ai")
        contentItem:Text { width:280;wrapMode:Text.Wrap;text:root.l("Агент атаулары, сипаттамалары және өлшемдері қосылған ЖИ сервисіне жіберіледі.","Названия, описания и измерения агентов будут отправлены подключённому ИИ-сервису.","Agent names, notes and measurements will be sent to a connected AI service.");color:win.ink }
    }
    RowLayout { Layout.fillWidth:true
        ActionButton { symbol:"back";text:win.tr("addons");onClicked:win.act("addons") }
        Text { Layout.fillWidth:true;Layout.minimumWidth:0;text:root.l("Агенттерді салыстыру","Сравнение агентов","Agent comparison");color:win.ink;font.pixelSize:14;font.bold:true;elide:Text.ElideRight }
        ActionButton { visible:root.state.authenticated;symbol:"power";text:root.l("Аккаунттан шығу","Выйти из аккаунта","Sign out");onClicked:{root.call("logout");root.page="agents";root.authPage="login"} }
    }
    RowLayout { visible:root.state.authenticated;Layout.fillWidth:true;spacing:4
        Repeater { model:[{id:"agents",icon:"agents",label:root.l("Агенттер","Агенты","Agents")},{id:"compare",icon:"chart",label:root.l("Салыстыру","Сравнение","Compare")},{id:"history",icon:"action_history",label:root.l("Тарих","История","History")},{id:"profile",icon:"personal",label:root.l("Профиль","Профиль","Profile")},{id:"smtp",icon:"mail",label:"SMTP"}]
            ActionButton { required property var modelData;symbol:modelData.icon;text:modelData.label;primary:root.page===modelData.id;onClicked:root.page=modelData.id }
        }
        Item { Layout.fillWidth:true }
        ActionButton { visible:root.page==="agents";symbol:"plus";text:win.tr("add");onClicked:root.edit({}) }
    }
    ScrollView { id:scroll;Layout.fillWidth:true;Layout.fillHeight:true;clip:true;contentWidth:availableWidth;ScrollBar.horizontal.policy:ScrollBar.AlwaysOff
        ColumnLayout { width:scroll.availableWidth;spacing:7
            enabled:!root.state.busy
            ColumnLayout { visible:!root.state.authenticated;Layout.fillWidth:true;spacing:6
                RowLayout {
                    ActionButton { iconOnly:false;symbol:"personal";text:root.l("Кіру","Вход","Sign in");primary:root.authPage==="login";onClicked:root.authPage="login" }
                    ActionButton { iconOnly:false;symbol:"plus";text:root.l("Тіркелу","Регистрация","Register");primary:root.authPage==="register";onClicked:root.authPage="register" }
                }
                LabelText { text:root.l("Салыстыру деректері жеке аккаунтқа сақталады. Кайтоның бұрынғы функциялары өзгермейді.","Данные сравнения сохраняются в личном аккаунте. Прежние функции Кайто остаются доступны.","Comparison data belongs to your account. Existing Kaito features remain available.") }
                Field { id:signupName;visible:root.authPage==="register";placeholderText:root.l("Аты-жөні","Имя и фамилия","Full name") }
                Field { id:email;placeholderText:"Email";inputMethodHints:Qt.ImhEmailCharactersOnly }
                Field { id:loginPassword;visible:root.authPage!=="reset";placeholderText:root.l("Құпиясөз · 10+ таңба","Пароль · 10+ символов","Password · 10+ characters");echoMode:TextInput.Password }
                Field { id:signupConfirm;visible:root.authPage==="register";placeholderText:root.l("Құпиясөзді қайталау","Повторите пароль","Confirm password");echoMode:TextInput.Password }
                ActionButton { visible:root.authPage!=="reset";iconOnly:false;symbol:"check";text:root.authPage==="register"?root.l("Тіркелу","Зарегистрироваться","Register"):root.l("Кіру","Войти","Sign in");primary:true;onClicked:{root.call(root.authPage,{name:signupName.text,email:email.text,password:loginPassword.text,confirmation:signupConfirm.text});loginPassword.clear();signupConfirm.clear()} }
                ActionButton { visible:root.authPage==="login";iconOnly:false;symbol:"key";text:root.l("Құпиясөзді ұмыттыңыз ба?","Забыли пароль?","Forgot password?");onClicked:root.authPage="reset" }
                ColumnLayout { visible:root.authPage==="reset";Layout.fillWidth:true
                    ActionButton { iconOnly:false;symbol:"mail";text:root.l("Кодты поштаға жіберу","Отправить код на почту","Email reset code");onClicked:root.call("reset_request",{email:email.text}) }
                    LabelText { text:root.l("Код 10 минут жарамды. Алдын ала профильде SMTP бапталуы керек.","Код действует 10 минут. SMTP должен быть заранее настроен в профиле.","Code expires in 10 minutes. Configure SMTP in your profile beforehand.") }
                    Field { id:resetCode;placeholderText:root.l("8 таңбалы код","8-значный код","8-digit code");maximumLength:8 }
                    Field { id:resetPassword;placeholderText:root.l("Жаңа құпиясөз","Новый пароль","New password");echoMode:TextInput.Password }
                    Field { id:resetConfirm;placeholderText:root.l("Қайталау","Повтор","Confirm");echoMode:TextInput.Password }
                    ActionButton { iconOnly:false;symbol:"check";text:win.tr("save");onClicked:{root.call("reset",{email:email.text,code:resetCode.text,password:resetPassword.text,confirmation:resetConfirm.text});resetPassword.clear();resetConfirm.clear();resetCode.clear()} }
                }
            }
            ColumnLayout { visible:root.state.authenticated&&root.page==="agents";Layout.fillWidth:true;spacing:5
                RowLayout { Layout.fillWidth:true
                    Field { id:search;placeholderText:root.l("Іздеу","Поиск","Search");onAccepted:root.filter() }
                    ActionButton { symbol:"search";text:root.l("Іздеу","Поиск","Search");onClicked:root.filter() }
                    ActionButton { symbol:"spark";text:"TF-IDF · "+root.l("Интеллектуалды іздеу","Интеллектуальный поиск","Intelligent search");onClicked:root.call("search_ai",{query:search.text}) }
                }
                RowLayout { Layout.fillWidth:true
                    Field { id:categoryFilter;placeholderText:root.l("Санат сүзгісі","Фильтр категории","Category filter");onAccepted:root.filter() }
                    RoundedCombo { id:sortBox;Layout.preferredWidth:130;property var values:["name","price","latency","quality"];model:[root.l("Аты","Имя","Name"),root.l("Бағасы","Цена","Price"),root.l("Уақыты","Время","Latency"),root.l("Сапасы","Качество","Quality")];onActivated:root.filter() }
                }
                LabelText { text:root.l("Баға: USD / 1 млн кіріс токені · Уақыт: сек · Сапа: 0–100. Өз өлшемдеріңізді енгізіңіз.","Цена: USD / 1 млн входных токенов · Время: сек · Качество: 0–100. Введите свои измерения.","Price: USD / 1M input tokens · Time: seconds · Quality: 0–100. Enter your measurements.") }
                Repeater { model:root.state.rows||[]
                    Rectangle { required property var modelData;Layout.fillWidth:true;implicitHeight:66;radius:10;color:win.raised
                        RowLayout { anchors.fill:parent;anchors.margins:7
                            ColumnLayout { Layout.fillWidth:true;Layout.minimumWidth:0;spacing:2
                                Text { Layout.fillWidth:true;text:modelData.name;textFormat:Text.PlainText;color:win.ink;elide:Text.ElideRight;font.bold:true }
                                Text { Layout.fillWidth:true;text:"$"+modelData.price+" · "+modelData.latency+" s · "+modelData.quality+"/100";color:win.muted;font.pixelSize:11;elide:Text.ElideRight }
                                Text { Layout.fillWidth:true;text:modelData.category;textFormat:Text.PlainText;color:win.muted;font.pixelSize:10;elide:Text.ElideRight }
                            }
                            ActionButton { symbol:"pen";text:root.l("Өзгерту","Изменить","Edit");onClicked:root.edit(modelData) }
                            ActionButton { symbol:"trash";text:win.tr("delete");onClicked:{deleteDialog.recordId=modelData.id;deleteDialog.open()} }
                        }
                    }
                }
                LabelText { visible:!(root.state.rows||[]).length;text:root.l("Жазба жоқ. + арқылы агент қосыңыз.","Нет записей. Добавьте агента через +.","No records. Add an agent with +.") }
            }
            ColumnLayout { visible:root.state.authenticated&&root.page==="edit";Layout.fillWidth:true;spacing:5
                Field { id:agentName;placeholderText:root.l("Агент / модель атауы","Название агента / модели","Agent / model name") }
                Field { id:price;placeholderText:root.l("Баға: USD / 1 млн кіріс токені","Цена: USD / 1 млн входных токенов","USD / 1M input tokens") }
                Field { id:latency;placeholderText:root.l("Жауап уақыты, секунд","Время ответа, секунды","Response time, seconds") }
                Field { id:quality;placeholderText:root.l("Сапа, 0–100","Качество, 0–100","Quality, 0–100") }
                Field { id:category;placeholderText:root.l("Санат: мысалы, код","Категория: например, код","Category: e.g. coding") }
                Field { id:notes;placeholderText:root.l("Тест / дереккөзі / сипаттама","Тест / источник / описание","Benchmark / source / notes");maximumLength:2000 }
                RowLayout {
                    ActionButton { iconOnly:false;symbol:"check";primary:true;text:win.tr("save");onClicked:root.call("save",{id:root.editId,name:agentName.text,price:price.text,latency:latency.text,quality:quality.text,category:category.text,notes:notes.text}) }
                    ActionButton { iconOnly:false;symbol:"back";text:root.l("Тізім","Список","List");onClicked:root.page="agents" }
                }
            }
            ColumnLayout { visible:root.state.authenticated&&root.page==="compare";Layout.fillWidth:true;spacing:6
                LabelText { text:root.l("Салмақтар: баға / уақыт / сапа. Кемінде біреуі > 0.","Веса: цена / время / качество. Хотя бы один > 0.","Weights: price / latency / quality. At least one > 0.") }
                RowLayout { Layout.fillWidth:true
                    Field { id:weightPrice;text:root.weight("price");placeholderText:root.l("Баға","Цена","Price") }
                    Field { id:weightLatency;text:root.weight("latency");placeholderText:root.l("Уақыт","Время","Latency") }
                    Field { id:weightQuality;text:root.weight("quality");placeholderText:root.l("Сапа","Качество","Quality") }
                    ActionButton { symbol:"check";primary:true;text:root.l("Салыстыру","Сравнить","Compare");onClicked:root.call("compare",{weights:{price:Number(weightPrice.text),latency:Number(weightLatency.text),quality:Number(weightQuality.text)}}) }
                }
                LabelText { visible:!!root.state.result.count;text:root.l("Агент саны: ","Количество агентов: ","Agents: ")+(root.state.result.count||0)+" · "+root.l("Орташа сапа: ","Среднее качество: ","Mean quality: ")+Number(root.state.result.averageQuality||0).toFixed(1) }
                Repeater { model:root.state.result.rows||[]
                    ColumnLayout { required property var modelData;Layout.fillWidth:true;spacing:3
                        Text { Layout.fillWidth:true;text:modelData.name+" — "+Number(modelData.score).toFixed(2)+" / 100";textFormat:Text.PlainText;color:win.ink;elide:Text.ElideRight }
                        Rectangle { Layout.fillWidth:true;implicitHeight:8;radius:4;color:win.raised
                            Rectangle { width:parent.width*modelData.score/100;height:8;radius:4;color:win.accent }
                        }
                        LabelText { text:"$"+modelData.price+" · "+modelData.latency+" s · "+modelData.quality+"/100" }
                    }
                }
                LabelText { visible:!!root.state.result.count;text:root.l("Төмен баға/уақыт және жоғары сапа тиімді. Балл осы тізім ішінде есептеледі; тең балл — тең нәтиже. Енгізілген өлшемдер тексерілмеген, салмақ өзгерсе жеңімпаз өзгеруі мүмкін.","Меньше цена/время и выше качество — лучше. Баллы относительны внутри списка; равные баллы означают ничью. Данные не проверены; веса могут изменить результат.","Lower price/time and higher quality are better. Scores are relative to this list; equal scores are ties. Inputs are unverified; changing weights can change the winner.") }
                TextArea { visible:!!root.state.result.ai;Layout.fillWidth:true;text:root.state.result.ai||"";textFormat:TextEdit.PlainText;readOnly:true;selectByMouse:true;wrapMode:TextEdit.Wrap;color:win.ink;background:null;font.pixelSize:12 }
                LabelText { visible:!!root.state.exported;text:root.state.exported||"" }
            }
            ColumnLayout { visible:root.state.authenticated&&root.page==="history";Layout.fillWidth:true
                Field { id:historySearch;placeholderText:root.l("Тарихтан іздеу","Поиск по истории","Search history");onAccepted:root.call("history_filter",{query:text,kind:historyKind.values[historyKind.currentIndex]}) }
                RoundedCombo { id:historyKind;Layout.fillWidth:true;property var values:["","comparison","ai","search","mail","export","account"];model:[root.l("Барлығы","Все","All"),"Comparison","AI","Search","Mail","Export","Account"];onActivated:root.call("history_filter",{query:historySearch.text,kind:values[currentIndex]}) }
                Repeater { model:root.state.history||[]
                    ActionButton { required property var modelData;Layout.fillWidth:true;iconOnly:false;symbol:modelData.kind==="ai"?"spark":"action_history";text:new Date(modelData.created*1000).toLocaleString()+" · "+modelData.title;onClicked:{root.call("history_open",{id:modelData.id});if(modelData.kind==="comparison"||modelData.kind==="ai")root.page="compare"} }
                }
            }
            ColumnLayout { visible:root.state.authenticated&&root.page==="profile";Layout.fillWidth:true
                Field { id:profileName;placeholderText:root.l("Аты-жөні","Имя","Name");text:root.state.profile.name||"" }
                Field { id:profileEmail;placeholderText:"Email";text:root.state.profile.email||"" }
                Field { id:profileBio;placeholderText:root.l("Өзіңіз туралы","О себе","About you");text:root.state.profile.bio||"" }
                Field { id:profilePassword;placeholderText:root.l("Поштаны ауыстыру үшін құпиясөз","Пароль для смены почты","Password to change email");echoMode:TextInput.Password }
                RowLayout {
                    ActionButton { iconOnly:false;symbol:"check";text:win.tr("save");onClicked:{root.call("profile",{name:profileName.text,email:profileEmail.text,bio:profileBio.text,password:profilePassword.text});profilePassword.clear()} }
                    ActionButton { iconOnly:false;symbol:"key";text:root.l("Құпиясөз","Пароль","Password");onClicked:root.page="password" }
                }
            }
            ColumnLayout { visible:root.state.authenticated&&root.page==="password";Layout.fillWidth:true
                Field { id:oldPassword;placeholderText:root.l("Ескі құпиясөз","Старый пароль","Current password");echoMode:TextInput.Password }
                Field { id:newPassword;placeholderText:root.l("Жаңа құпиясөз","Новый пароль","New password");echoMode:TextInput.Password }
                Field { id:newConfirm;placeholderText:root.l("Қайталау","Повтор","Confirm");echoMode:TextInput.Password }
                ActionButton { iconOnly:false;symbol:"check";text:win.tr("save");onClicked:{root.call("password",{old:oldPassword.text,password:newPassword.text,confirmation:newConfirm.text});oldPassword.clear();newPassword.clear();newConfirm.clear()} }
            }
            ColumnLayout { visible:root.state.authenticated&&root.page==="smtp";Layout.fillWidth:true
                LabelText { text:root.l("SMTP құпиясөзі Windows Credential Manager-де сақталады. Кодтар мен есептер тек батырманы басқанда жіберіледі.","Пароль SMTP хранится в Windows Credential Manager. Коды и отчёты отправляются только по нажатию.","SMTP password stays in Windows Credential Manager. Codes and reports send only on explicit request.") }
                Field { id:smtpHost;placeholderText:"SMTP host";text:(root.state.prefs.smtp||{}).host||"" }
                RoundedCombo { id:smtpPort;model:["465 · TLS","587 · STARTTLS"];currentIndex:(root.state.prefs.smtp||{}).port===587?1:0 }
                Field { id:smtpUser;placeholderText:root.l("SMTP логин","SMTP логин","SMTP username");text:(root.state.prefs.smtp||{}).user||"" }
                Field { id:smtpSender;placeholderText:root.l("Жіберуші email","Email отправителя","Sender email");text:(root.state.prefs.smtp||{}).sender||"" }
                Field { id:smtpPassword;placeholderText:root.l("Қолданба құпиясөзі","Пароль приложения","App password");echoMode:TextInput.Password }
                ActionButton { iconOnly:false;symbol:"check";text:win.tr("save");onClicked:{root.call("smtp",{host:smtpHost.text,port:smtpPort.currentIndex===0?465:587,user:smtpUser.text,sender:smtpSender.text,password:smtpPassword.text});smtpPassword.clear()} }
            }
            ColumnLayout { visible:root.state.authenticated&&root.page==="mail";Layout.fillWidth:true
                Field { id:recipient;placeholderText:root.l("Алушының email мекенжайы","Email получателя","Recipient email") }
                LabelText { text:root.l("Ағымдағы салыстыру есебі мәтін және JSON ретінде жіберіледі.","Текущий отчёт сравнения отправится текстом и файлом JSON.","The current comparison is sent as text and a JSON attachment.") }
                ActionButton { iconOnly:false;symbol:"mail";text:root.l("Есепті жіберу","Отправить отчёт","Send report");onClicked:root.call("mail",{recipient:recipient.text}) }
            }
        }
    }
    RowLayout { visible:root.signedIn&&root.page==="compare"&&!!root.state.result.count;enabled:!root.state.busy;Layout.fillWidth:true
        ActionButton { symbol:"spark";text:root.l("ЖИ түсіндірмесі","Объяснение ИИ","AI explanation");onClicked:aiConsent.open() }
        RoundedCombo { id:exportFormat;model:["txt","json","csv","html"];Layout.preferredWidth:85 }
        ActionButton { symbol:"folder";text:root.l("Есепті сақтау","Сохранить отчёт","Export report");onClicked:saveReport.open() }
        ActionButton { symbol:"external";enabled:!!root.state.exported;text:root.l("Есепті ашу","Открыть отчёт","Open report");onClicked:root.call("open_report") }
        ActionButton { symbol:"mail";text:root.l("Поштаға жіберу","Отправить по почте","Email report");onClicked:root.page="mail" }
        Item { Layout.fillWidth:true }
    }
    RowLayout { visible:root.state.busy;Layout.fillWidth:true
        Text { Layout.fillWidth:true;text:win.tr("working");color:win.muted }
        ActionButton { visible:!!root.state.canCancel;symbol:"stop";text:win.tr("stop");onClicked:root.call("cancel") }
    }
    Text { visible:!!root.state.error||!!root.state.notice;Layout.fillWidth:true;text:root.state.error||root.state.notice||"";color:root.state.error?win.negative:win.positive;font.pixelSize:11;wrapMode:Text.Wrap }
}
