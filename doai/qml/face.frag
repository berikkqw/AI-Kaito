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
    // Continuous UV deformation: never paste a circular patch of cheek over eyes.
    // Zero gaze and open lids are exactly the unmodified atlas.
    vec2 offset=vec2(lookX*.010,lookY*.006)*area;
    offset.y-=d.y*eyelid*.68*area;
    return cell(uv-offset,frame);
}
void main() {
    vec2 uv=qt_TexCoord0;
    float crown=1.-smoothstep(.28,.62,uv.y);
    float fringe=smoothstep(.29,.43,abs(uv.x-.51))*(1.-smoothstep(.60,.88,uv.y));
    uv.x-=hairSway*max(crown,fringe);
    uv.y-=hairSway*.25*crown*sin(uv.x*8.);
    // Move the lower face continuously. Never resample a bounded circular
    // patch around the mouth: small atlas textures expose its sampling seam.
    float speaking=frame<.5?clamp(jaw,0.,1.):0.;
    float lowerFace=smoothstep(.75,.93,uv.y);
    uv.y-=speaking*.006*lowerFace;
    uv.x=.51+(uv.x-.51)/(1.+speaking*.025*lowerFace);
    vec4 color=cell(uv,frame);
    // Keep original eyes intact; head transform supplies gaze without circular patches.
    if(frame>.5 && frame<2.5) {
        // Emotions affect the face only; keep the silhouette and hair anchored.
        float faceArea=1.-smoothstep(.78,1.,length((uv-vec2(.51,.77))/vec2(.34,.20)));
        color=mix(cell(uv,0.),color,faceArea);
    }
    float cheek=exp(-pow((uv.x-.28)/.065,2.)-pow((uv.y-.84)/.035,2.))
               +exp(-pow((uv.x-.74)/.065,2.)-pow((uv.y-.84)/.035,2.));
    color.rgb=mix(color.rgb,vec3(.98,.43,.51)*color.a,clamp(cheek*blush*.28,0.,.35));
    if(speaking>.01 && masked<.5) {
        vec2 m=uv-landmarks.xy;
        // Feather a small rectangular skin repair over the baked neutral lip.
        // No circular face patch and no black ellipse pasted on the portrait.
        float repair=(1.-smoothstep(.070,.087,abs(m.x)))
                    *(1.-smoothstep(.016,.030,abs(m.y)))*smoothstep(0.,.12,speaking);
        vec4 skin=cell(vec2(uv.x,landmarks.y-.036),0.);
        color=mix(color,skin,repair);
        float w=.057+.014*clamp(mouthWide,0.,1.)-.005*clamp(mouthRound,0.,1.);
        float x=clamp(m.x/w,-1.,1.);
        float curve=max(0.,1.-x*x);
        float top=-.004*curve;
        float bottom=(.004+.028*speaking)*curve;
        float aa=max(fwidth(m.y),.0015);
        float mouth=(1.-smoothstep(w-aa,w+aa,abs(m.x)))
                   *smoothstep(top-aa,top+aa,m.y)*(1.-smoothstep(bottom-aa,bottom+aa,m.y));
        vec3 lip=mix(vec3(.38,.17,.15),vec3(.68,.29,.30),smoothstep(top,bottom,m.y));
        float tongue=smoothstep(bottom*.42,bottom*.9,m.y)*curve;
        lip=mix(lip,vec3(.93,.49,.51),tongue*.72);
        color.rgb=mix(color.rgb,lip*color.a,mouth*smoothstep(0.,.13,speaking));
    }
    fragColor=color*qt_Opacity;
}
