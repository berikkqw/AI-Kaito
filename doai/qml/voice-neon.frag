#version 440
layout(location=0) in vec2 qt_TexCoord0;
layout(location=0) out vec4 fragColor;
layout(std140,binding=0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    vec2 resolution;
    vec4 neonColor;
    float cornerRadius;
    float flatTop;
    float phase;
    float energy;
    float intensity;
};

void main() {
    vec2 size=max(resolution,vec2(1.));
    vec2 p=qt_TexCoord0*size-size*.5;
    vec2 halfSize=max(vec2(1.),size*.5-vec2(3.5));
    float r=clamp(cornerRadius-3.5,0.,min(halfSize.x,halfSize.y));
    if(flatTop>.5&&p.y<0.)r=0.;
    vec2 q=abs(p)-halfSize+vec2(r);
    float distanceToEdge=length(max(q,vec2(0.)))+min(max(q.x,q.y),0.)-r;
    float d=abs(distanceToEdge);
    // Continuous angle keeps the traveller on every shape during resizing.
    float angle=atan(p.y/halfSize.y,p.x/halfSize.x);
    float sweep=.5+.5*cos(angle-phase*6.2831853);
    float traveller=pow(sweep,10.);
    float response=clamp(energy,0.,1.);
    float brightness=.22+.78*response;
    float core=1.-smoothstep(.55+response*.25,1.3+response*.75,d);
    float halo=exp(-d*d/(3.+response*13.));
    float rim=(core*(.38+.62*traveller)+halo*(.15+.4*traveller))*brightness;
    float alpha=clamp(rim*intensity,0.,1.)*qt_Opacity;
    vec3 color=mix(neonColor.rgb,vec3(1.),core*traveller*(.22+.42*response));
    fragColor=vec4(color*alpha,alpha);
}
