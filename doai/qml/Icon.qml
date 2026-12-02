import QtQuick
import QtQuick.Window
Item {
    id: root
    property string name: "home"
    property color color: name==="binance"?"#F0B90B":"#FFFFFF"
    property real strokeWidth:1.6
    implicitWidth: 24; implicitHeight: 24
    readonly property var paths: ({
        chart:"M3 2 V22 H23 M7 18 V12 H10 V18 M13 18 V7 H16 V18 M19 18 V3 H22 V18",
        instagram_dm:"M22 2 L9 15 M22 2 L15 22 L9 15 L2 9 Z",
        translator:"M3 4 H13 M8 2 V4 M5 4 Q5 12 13 14 M11 4 Q11 12 3 14 M13 22 L18 9 L23 22 M15 18 H21",
        alarms:"M5 8 Q5 3 12 3 Q19 3 19 8 V16 L21 19 H3 L5 16 Z M9 21 H15 M1 3 L4 1 M20 1 L23 3",
        person:"M12 3 A4 4 0 1 0 12 11 A4 4 0 1 0 12 3 M4 22 V19 Q4 14 12 14 Q20 14 20 19 V22",
        key:"M9 3 A6 6 0 1 0 9 15 A6 6 0 1 0 9 3 M14 13 L22 21 M18 17 L21 14 M20 19 L23 16 M7 7 H8",
        sun:"M12 7 A5 5 0 1 0 12 17 A5 5 0 1 0 12 7 M12 1 V3 M12 21 V23 M1 12 H3 M21 12 H23 M4 4 L6 6 M18 18 L20 20 M4 20 L6 18 M18 6 L20 4",
        crop:"M8 3 H17 Q21 3 21 7 V16 M16 21 H7 Q3 21 3 17 V8",
        github:"M12 0a12 12 0 0 0-3.79 23.39c.6.11.82-.26.82-.58v-2.23c-3.34.73-4.04-1.42-4.04-1.42-.55-1.39-1.34-1.76-1.34-1.76-1.09-.75.08-.73.08-.73 1.21.09 1.84 1.24 1.84 1.24 1.07 1.83 2.81 1.3 3.5.99.11-.78.42-1.3.76-1.6-2.67-.3-5.47-1.34-5.47-5.93 0-1.31.47-2.38 1.24-3.22-.13-.3-.54-1.52.12-3.18 0 0 1.01-.32 3.3 1.23a11.5 11.5 0 0 1 6 0c2.29-1.55 3.3-1.23 3.3-1.23.66 1.66.25 2.88.12 3.18.77.84 1.24 1.91 1.24 3.22 0 4.6-2.81 5.63-5.49 5.93.43.37.82 1.1.82 2.22v3.29c0 .32.22.7.83.58A12 12 0 0 0 12 0Z",
        up:"M6 15 L12 9 L18 15",
        binance:"M16.624 13.9202l2.7175 2.7154-7.353 7.353-7.353-7.352 2.7175-2.7164 4.6355 4.6595 4.6356-4.6595zm4.6366-4.6366L24 12l-2.7154 2.7164L18.5682 12l2.6924-2.7164zm-9.272.001l2.7163 2.6914-2.7164 2.7174v-.001L9.2721 12l2.7164-2.7154zm-9.2722-.001L5.4088 12l-2.6914 2.6924L0 12l2.7164-2.7164zM11.9885.0115l7.353 7.329-2.7174 2.7154-4.6356-4.6356-4.6355 4.6595-2.7174-2.7154 7.353-7.353z",
        whatsapp:"M12 2.5 C6.75 2.5 2.5 6.75 2.5 12 C2.5 13.8 3 15.4 3.85 16.8 L2.5 21.5 L7.3 20.2 C8.7 21 10.3 21.5 12 21.5 C17.25 21.5 21.5 17.25 21.5 12 C21.5 6.75 17.25 2.5 12 2.5 Z",
        telegram:"M21.8 3.4 Q22.2 3.2 22 4 L18.7 20.1 Q18.5 21.2 17.6 20.6 L12.4 16.8 L9.8 19.3 Q9.4 19.8 9.3 19 L9.6 14.1 L18.7 5.9 L7.4 12.9 L2.6 11.3 Q1.5 10.9 2.6 10.4 Z",
        instagram:"M7 3 H17 Q21 3 21 7 V17 Q21 21 17 21 H7 Q3 21 3 17 V7 Q3 3 7 3 M12 8 A4 4 0 1 0 12 16 A4 4 0 1 0 12 8 M17 6 H18",
        dictionary:"M3 4 H10 Q12 4 12 7 Q12 4 15 4 H21 V20 H15 Q12 20 12 22 Q12 20 9 20 H3 Z M12 7 V21 M6 8 H9 M15 8 H18 M6 12 H9 M15 12 H18",
        action_history:"M3 11 A9 9 0 1 1 5 18 M3 4 V11 H10 M12 7 V13 L16 15",
        study:"M2 8 L12 3 L22 8 L12 13 Z M6 10 V17 Q12 22 18 17 V10 M22 8 V17",
        work:"M4 6 H20 Q22 6 22 8 V19 Q22 21 20 21 H4 Q2 21 2 19 V8 Q2 6 4 6 M8 6 V3 H16 V6 M2 12 Q12 17 22 12 M12 12 V16",
        phone:"M7 2 H17 Q19 2 19 4 V20 Q19 22 17 22 H7 Q5 22 5 20 V4 Q5 2 7 2 M9 5 H15 M11 19 H13",
        personal:"M12 3 A4 4 0 1 0 12 11 A4 4 0 1 0 12 3 M4 21 V19 Q4 14 12 14 Q20 14 20 19 V21",
        routines:"M5 3 H10 V8 H5 Z M14 16 H19 V21 H14 Z M7.5 8 V15 Q7.5 18.5 14 18.5 M14 3 L20 7 L14 11 Z",
        screen_help:"M4 3 H20 Q22 3 22 5 V16 Q22 18 20 18 H4 Q2 18 2 16 V5 Q2 3 4 3 M8 22 H16 M12 18 V22 M7 8 L10 11 L7 14 M13 14 H17",
        back:"M15 4 L7 12 L15 20",
        forward:"M9 4 L17 12 L9 20", download:"M12 3 V16 M6 10 L12 16 L18 10 M4 17 V21 H20 V17",
        camera:"M5 7 H7 L9 4 H15 L17 7 H19 Q22 7 22 10 V18 Q22 21 19 21 H5 Q2 21 2 18 V10 Q2 7 5 7 Z M12 10 A4 4 0 1 0 12 18 A4 4 0 1 0 12 10", call:"M5 3 H9 L11 8 L8 11 Q10 15 14 17 L17 14 L22 16 V20 Q22 23 18 22 Q4 19 2 6 Q2 3 5 3", bolt:"M13 2 L4 14 H11 L10 22 L21 9 H13 Z", heart:"M12 21 C-7 9 5 -2 12 6 C19 -2 31 9 12 21 Z", radio:"M4 8 H20 Q22 8 22 10 V19 Q22 21 20 21 H4 Q2 21 2 19 V10 Q2 8 4 8 M4 8 L19 2 M7 12 A3 3 0 1 0 7 18 A3 3 0 1 0 7 12 M14 13 H19 M14 17 H19", shuffle:"M3 5 H6 Q9 5 12 12 Q15 19 18 19 H22 M18 15 L22 19 L18 23 M3 19 H6 Q9 19 12 12 Q15 5 18 5 H22 M18 1 L22 5 L18 9", repeat:"M20 7 H7 Q3 7 3 12 Q3 17 7 17 H20 M16 3 L20 7 L16 11 M16 13 L20 17 L16 21", search:"M10 3 A7 7 0 1 0 10 17 A7 7 0 1 0 10 3 M15 15 L22 22", folder:"M2 6 H9 L11 9 H22 V20 H2 Z", external:"M14 2 H22 V10 M22 2 L11 13 M10 4 H3 V21 H20 V14",
        pin:"M8 3 H16 M9 3 V10 L5 15 H19 L15 10 V3 M12 15 V22", spark:"M12 2 Q13 10 22 12 Q13 14 12 22 Q10 14 2 12 Q10 10 12 2", send:"M12 20 V4 M5 11 L12 4 L19 11",
        settings:"M12 3 L15 5 L18 5 L20 9 L19 12 L20 15 L18 19 L15 19 L12 21 L9 19 L6 19 L4 15 L5 12 L4 9 L6 5 L9 5 Z M12 8 A4 4 0 1 0 12 16 A4 4 0 1 0 12 8",
        language:"M12 2 A10 10 0 1 0 12 22 A10 10 0 1 0 12 2 M2 12 H22 M12 2 C5 9 5 15 12 22 M12 2 C19 9 19 15 12 22",
        check:"M5 12 L10 17 L20 6", trash:"M4 6 H20 M9 6 V3 H15 V6 M6 6 L7 21 H17 L18 6 M10 10 V17 M14 10 V17",
        stop:"M6 6 H18 V18 H6 Z", refresh:"M20 10 A8 8 0 1 0 18 18 M20 4 V10 H14",
        shield:"M12 2 L21 6 V12 Q20 19 12 22 Q4 19 3 12 V6 Z M8 12 L11 15 L16 9",
        screen:"M3 3 H21 V17 H3 Z M8 21 H16 M12 17 V21", link:"M9 15 L15 9 M9 8 L12 5 Q17 0 21 4 Q25 8 20 13 L17 16 M15 16 L12 19 Q7 24 3 20 Q-1 16 4 11 L7 8",
        power:"M12 2 V12 M6 5 A9 9 0 1 0 18 5", more:"M4 12 H5 M11 12 H12 M18 12 H19",
        down:"M5 9 L12 16 L19 9", moon:"M20 15 A9 9 0 1 1 9 3 Q7 17 20 15", info:"M12 2 A10 10 0 1 0 12 22 A10 10 0 1 0 12 2 M12 10 V17 M12 6 V7",
        agents: "M8 7 A3 3 0 1 0 8 13 A3 3 0 1 0 8 7 M17 4 A2 2 0 1 0 17 8 A2 2 0 1 0 17 4 M3 21 V19 Q3 15 8 15 Q13 15 13 19 V21 M16 11 Q21 11 21 16 V18",
        mail: "M5 5 H19 Q22 5 22 8 V17 Q22 20 19 20 H5 Q2 20 2 17 V8 Q2 5 5 5 M3 7 L12 13 L21 7",
        home: "M3 11 L12 3 L21 11 M5 10 V21 H10 V15 H14 V21 H19 V10",
        claude: "M5 4 H19 Q22 4 22 7 V17 Q22 20 19 20 H5 Q2 20 2 17 V7 Q2 4 5 4 M6 8 L10 12 L6 16 M13 16 H18",
        music:"M9 18 V5 L20 3 V16 M9 8 L20 6 M9 18 C9 22 2 22 2 19 C2 16 9 15 9 18 M20 16 C20 20 13 20 13 17 C13 14 20 13 20 16",
        chat: "M5 4 H19 Q21 4 21 6 V15 Q21 17 19 17 H10 L4 21 V17 Q2 17 2 15 V6 Q2 4 5 4",
        timer: "M6 3 H18 M6 21 H18 M7 3 Q7 8 12 12 Q17 16 17 21 M17 3 Q17 8 12 12 Q7 16 7 21",
        inbox: "M5 4 H19 L22 16 V21 H2 V16 Z M2 16 H8 L10 19 H14 L16 16 H22",
        clipboard: "M8 4 H6 Q4 4 4 6 V19 Q4 22 7 22 H17 Q20 22 20 19 V6 Q20 4 18 4 H16 M9 2 H15 Q16 2 16 3 V5 Q16 6 15 6 H9 Q8 6 8 5 V3 Q8 2 9 2 Z M8 11 H16 M8 15 H14",
        notes: "M5 2 H16 L20 6 V22 H5 Z M16 2 V7 H20 M8 11 H17 M8 15 H17 M8 19 H14",
        volume: "M3 9 H7 L12 4 V20 L7 15 H3 Z M16 8 Q20 12 16 16 M19 4 Q26 12 19 20",
        hexagon: "M12 2 L21 7 V17 L12 22 L3 17 V7 Z M12 8 A4 4 0 1 0 12 16 A4 4 0 1 0 12 8",
        pen: "M4 20 L6 14 L17 3 L21 7 L10 18 Z M6 14 L10 18 M15 5 L19 9",
        mic: "M9 4 Q12 0 15 4 V12 Q12 16 9 12 Z M6 10 V12 Q6 18 12 18 Q18 18 18 12 V10 M12 18 V22 M8 22 H16",
        paperclip: "M9 16 L17 8 Q21 4 18 2 Q16 0 12 4 L4 12 Q0 16 4 20 Q8 24 12 20 L20 12 M7 16 L15 8",
        close: "M6 6 L18 18 M18 6 L6 18", play: "M7 3 L21 12 L7 21 Z",
        pause: "M8 4 V20 M16 4 V20", next: "M4 4 L16 12 L4 20 Z M20 4 V20",
        previous: "M20 4 L8 12 L20 20 Z M4 4 V20", plus: "M12 4 V20 M4 12 H20"
    })
    // SVG paths stay vector; render at the physical display resolution.
    Image {
        anchors.centerIn: parent
        width: Math.min(root.width,root.height); height: width
        sourceSize: Qt.size(Math.max(1,Math.ceil(width*Screen.devicePixelRatio)),Math.max(1,Math.ceil(height*Screen.devicePixelRatio)))
        smooth: true; mipmap: true
        source: root.name==="music"?"../ui/icons/music-color.svg":"data:image/svg+xml;utf8,"+encodeURIComponent('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><path d="'+(root.paths[root.name]||root.paths.notes)+'" fill="'+((root.name==="github"||root.name==="telegram"||root.name==="binance")?root.color:'none')+'" stroke="'+((root.name==="github"||root.name==="telegram"||root.name==="binance")?'none':root.color)+'" stroke-width="'+root.strokeWidth+'" stroke-linecap="round" stroke-linejoin="round"/>'+(root.name==="whatsapp"?'<path fill="'+root.color+'" d="M7.5 6.7 Q6.5 7.2 6.8 9.2 C7.4 12.9 10.5 16 14.3 17 Q16.2 17.3 17.2 15.6 L17.4 14.4 L14.3 12.9 L13.2 14 C11.3 13.1 10.1 11.8 9.2 10 L10.3 8.8 L9.1 6.2 Z"/>':'')+'</svg>')
    }
}
