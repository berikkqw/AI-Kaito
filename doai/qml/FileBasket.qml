import QtQuick
import QtQuick.Layouts
Rectangle {
    radius:22;color:win.dark?"#FA111418":"#FAFFFFFF";border.color:win.line;border.width:1
    readonly property color accent:({yuji:"#F4A3A4",sakura:"#F4A3A4",naruto:"#EEC66C",gojo:"#BCB9EA",levi:"#A8BDAB",mikasa:"#DDA4AC"})[win.s.skin]||"#B4B9D1"
    ColumnLayout { anchors.centerIn:parent;spacing:6
        Item { width:150;height:142;Layout.alignment:Qt.AlignHCenter
            Rectangle { x:26;y:118;width:98;height:12;radius:40;color:"#22000000" }
            Mascot { x:27;y:0;width:96;height:96;skin:win.s.skin;mood:"happy";animate:!win.s.reduceMotion;gazeY:0.8 }
            Image { x:20;y:78;width:110;height:56;sourceSize:Qt.size(330,168);smooth:true;source:"data:image/svg+xml;utf8,"+encodeURIComponent('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 110 56"><defs><linearGradient id="p" x2="0" y2="1"><stop stop-color="#fff9f0"/><stop offset="1" stop-color="'+parent.parent.parent.accent+'"/></linearGradient></defs><path d="M17 12 Q10 12 14 26 L19 44 Q21 51 31 51 H79 Q89 51 91 44 L96 26 Q100 12 93 12Z" fill="url(#p)" stroke="#594957" stroke-width="2"/><rect x="14" y="8" width="82" height="13" rx="6.5" fill="#51434f"/><rect x="18" y="10" width="74" height="5" rx="3" fill="#786473"/><path d="M39 19 L43 3 Q44 1 47 2 L67 7 Q70 8 69 11 L66 20" fill="#fffdf8" stroke="#B4A6B0" stroke-width="1.5"/><path d="M49 9 L61 12 M48 13 L58 16" stroke="#B4A6B0" stroke-width="2" stroke-linecap="round"/><ellipse cx="17" cy="24" rx="8" ry="6" fill="#FFDCC6" stroke="#BB8A7C" stroke-width="1.5"/><ellipse cx="93" cy="24" rx="8" ry="6" fill="#FFDCC6" stroke="#BB8A7C" stroke-width="1.5"/><path d="M50 34 Q55 40 60 34" fill="none" stroke="#786473" stroke-width="2" stroke-linecap="round"/><circle cx="45" cy="32" r="1.5" fill="#786473"/><circle cx="65" cy="32" r="1.5" fill="#786473"/></svg>') }
            SequentialAnimation on y { running:win.dropping&&!win.s.reduceMotion;loops:Animation.Infinite;NumberAnimation { to:-4;duration:450;easing.type:Easing.InOutSine } NumberAnimation { to:0;duration:450;easing.type:Easing.InOutSine } }
        }
        Text { text:win.t("Файлды осында тастаңыз","Перетащите файл сюда","Drop a file here");color:win.ink;font.pixelSize:15;Layout.alignment:Qt.AlignHCenter }
        Text { text:"PDF · Images · Docs · TXT";color:win.muted;font.pixelSize:11;Layout.alignment:Qt.AlignHCenter }
    }
}
