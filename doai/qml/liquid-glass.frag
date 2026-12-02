#version 440
layout(location=0) in vec2 qt_TexCoord0;
layout(location=0) out vec4 fragColor;
layout(std140,binding=0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    float radius;
    float strength;
    float tilt;
    vec2 size;
};
void main() {
    vec2 p=qt_TexCoord0*size;
    float r=clamp(radius,0.,min(size.x*.5,size.y));
    // Flush top, circular lower corners, the same geometry as the HWND mask.
    vec2 q=abs(p-size*.5)-(size*.5-vec2(r));
    float roundDist=length(max(q,0.))+min(max(q.x,q.y),0.)-r;
    float d=p.y<r?max(abs(p.x-size.x*.5)-size.x*.5,-p.y):roundDist;
    float inside=1.-smoothstep(-.65,.35,d);
    float edge=exp(-abs(d+1.3)*1.6);
    float bevel=exp(-abs(d+4.)*.37)*.13;
    float light=.28+.5*pow(max(0.,1.-abs(qt_TexCoord0.x-(.25+tilt*.12))),3.);
    light+=.35*pow(qt_TexCoord0.y,8.);
    float alpha=clamp((edge*light+bevel)*strength*inside,0.,.8);
    vec3 hue=mix(vec3(.72,.85,1.),vec3(1.,.96,.91),qt_TexCoord0.x);
    fragColor=vec4(hue*alpha,alpha)*qt_Opacity;
}
