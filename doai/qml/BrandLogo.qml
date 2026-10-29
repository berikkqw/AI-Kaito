import QtQuick
import QtQuick.VectorImage
Item {
    id:root
    property var agent: ({})
    property color ink:win.ink
    readonly property string brand: {
        var id=agent.catalogId||agent.id||"", name=(agent.name||"").toLowerCase();
        if(id==="claude_cli"||id==="anthropic"||name.indexOf("claude")>=0)return "claude";
        if(id==="grok_web"||name.indexOf("grok")>=0)return "grok";
        if(id==="codex")return "openai";
        if(id==="copilot")return "githubcopilot";
        if(id==="hermes")return "hermesagent";
        if(["ollama","gemini","opencode","cursor","amp","lmstudio"].indexOf(id)>=0)return id;
        return "";
    }
    VectorImage { anchors.fill:parent;visible:root.brand.length>0;source:root.brand?"../ui/icons/brand-"+root.brand+"-"+(Qt.colorEqual(root.ink,"#000000")?"light":"dark")+".svg":"";preferredRendererType:VectorImage.CurveRenderer }
    Icon { anchors.fill:parent;visible:!root.brand;name:"agents";color:root.ink }
}
