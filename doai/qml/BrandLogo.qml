import QtQuick
import QtQuick.Window
Item {
    id:root
    property var agent: ({})
    property color ink:win.ink
    property string brandName:""
    property bool nativeColor:true
    readonly property string brand: {
        var id=brandName||agent.brand||agent.catalogId||agent.id||"", name=(agent.name||"").toLowerCase();
        if(id==="claude")return "claude";
        if(id==="openai")return "openai";
        if(id==="github"||id==="githubcopilot")return "githubcopilot";
        if(id==="hermesagent")return "hermesagent";
        if(id==="claude_cli"||id==="anthropic"||name.indexOf("claude")>=0)return "claude";
        if(id==="grok"||id==="grok_web"||name.indexOf("grok")>=0)return "grok";
        if(id==="codex")return "openai";
        if(id==="copilot")return "githubcopilot";
        if(id==="hermes")return "hermesagent";
        if(["ollama","gemini","opencode","cursor","amp","lmstudio"].indexOf(id)>=0)return id;
        return "";
    }
    readonly property bool colored:nativeColor&&["claude","openai","gemini","githubcopilot","hermesagent","amp","lmstudio"].indexOf(brand)>=0
    Image { anchors.fill:parent;sourceSize.width:Math.max(1,Math.ceil(width*Screen.devicePixelRatio));sourceSize.height:Math.max(1,Math.ceil(height*Screen.devicePixelRatio));fillMode:Image.PreserveAspectFit;smooth:true;mipmap:true;visible:root.brand.length>0;source:root.brand?"../ui/icons/brand-"+root.brand+"-"+(root.colored?"color":root.ink.r+root.ink.g+root.ink.b<1.5?"light":"dark")+".svg":"" }
    Icon { anchors.fill:parent;visible:!root.brand;name:"agents";color:root.ink }
}
