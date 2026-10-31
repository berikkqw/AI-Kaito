#version 440
layout(location=0) in vec2 qt_TexCoord0;
layout(location=0) out vec4 fragColor;
layout(std140,binding=0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    float frame;
    float jaw;
    float eyelid;
    float lookX;
    float lookY;
    vec4 landmarks;
    vec4 eyes;
    float masked;
    float hairSway;
    float mouthRound;
    float mouthWide;
    float blush;
};
layout(binding=1) uniform sampler2D source;
vec4 cell(vec2 uv,float f) {
    uv=clamp(uv,vec2(.001),vec2(.999));
    return texture(source,(uv+vec2(mod(f,4.),floor(f/4.)))/vec2(4.,2.));
}
vec4 eyeWarp(vec4 original,vec2 uv,vec2 center) {
    vec2 d=uv-center;
    float area=1.-smoothstep(.72,1.,length(d/vec2(.098,.090)));
    if(area<=0.)return original;
    vec2 moved=d-vec2(lookX*.016,lookY*.010);
    float opening=max(.07,1.-eyelid*.93);
    vec2 sampled=vec2(moved.x,moved.y/opening);
    vec4 skin=cell(center+vec2(sign(.51-center.x)*.08,d.y),frame);
    float feature=1.-smoothstep(.055,.067,abs(sampled.y));
    vec4 eye=mix(skin,cell(center+sampled,frame),feature);
    return mix(original,eye,area);
}
void main() {
    vec2 uv=qt_TexCoord0;
    float crown=1.-smoothstep(.28,.62,uv.y);
    float fringe=smoothstep(.29,.43,abs(uv.x-.51))*(1.-smoothstep(.60,.88,uv.y));
    uv.x-=hairSway*max(crown,fringe);
    uv.y-=hairSway*.25*crown*sin(uv.x*8.);
    vec4 color=cell(uv,frame);
    if(frame<.5) {
        color=eyeWarp(color,uv,eyes.xy);
        if(masked<.5)color=eyeWarp(color,uv,eyes.zw);
    }
    if(frame>.5 && frame<2.5) {
        // Emotions affect the face only; keep the silhouette and hair anchored.
        float faceArea=1.-smoothstep(.78,1.,length((uv-vec2(.51,.77))/vec2(.34,.20)));
        color=mix(cell(uv,0.),color,faceArea);
    }
    if(jaw>.001 && frame<.5) {
        vec2 d=uv-landmarks.xy;
        float area=1.-smoothstep(.72,1.,length(d/vec2(.082,.075)));
        if(masked>.5) {
            // Kakashi speaks behind his mask; never paint a mouth over it.
            color=cell(uv-vec2(0.,jaw*.008*area),frame);
        } else if(area>0.) {
            float opening=.12+.88*jaw;
            vec2 mouthUV=landmarks.zw+vec2(d.x/(1.-mouthRound*.28+mouthWide*.24),d.y/opening);
            vec4 lips=cell(mouthUV,6.);
            // Outside the compressed mouth use the original cheek gradient.
            vec4 skin=mix(cell(landmarks.xy+vec2(-.075,d.y),0.),
                          cell(landmarks.xy+vec2(.075,d.y),0.),clamp(d.x/.15+.5,0.,1.));
            float mouthArea=1.-smoothstep(.047,.055,abs(d.y/opening));
            vec4 animated=mix(skin,lips,mouthArea);
            color=mix(color,animated,area*smoothstep(0.,.10,jaw));
        }
    }
    float cheek=exp(-pow((uv.x-.28)/.065,2.)-pow((uv.y-.84)/.035,2.))
               +exp(-pow((uv.x-.74)/.065,2.)-pow((uv.y-.84)/.035,2.));
    color.rgb=mix(color.rgb,vec3(.98,.43,.51)*color.a,clamp(cheek*blush*.28,0.,.35));
    fragColor=color*qt_Opacity;
}
