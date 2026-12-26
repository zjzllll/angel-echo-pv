#version 330
in vec2 v_uv;
out vec4 fragColor;
uniform sampler2D u_prev;
uniform vec2 u_texel;
uniform float u_feed;
uniform float u_kill;
uniform float u_reset;

void main(){
    if(u_reset > 0.5){
        // non-lattice organic random blobs using value noise, avoids square seed artifacts
        vec2 q=v_uv*vec2(95.0,40.0);
        vec2 i=floor(q), f=fract(q); vec2 u=f*f*(3.0-2.0*f);
        float a=fract(sin(dot(i,vec2(12.9898,78.233)))*43758.5453);
        float b=fract(sin(dot(i+vec2(1,0),vec2(12.9898,78.233)))*43758.5453);
        float c=fract(sin(dot(i+vec2(0,1),vec2(12.9898,78.233)))*43758.5453);
        float d=fract(sin(dot(i+vec2(1,1),vec2(12.9898,78.233)))*43758.5453);
        float n=mix(mix(a,b,u.x),mix(c,d,u.x),u.y);
        float v=smoothstep(0.74,0.84,n);
        fragColor = vec4(1.0-v*0.5, v, 0.0, 1.0);
        return;
    }
    vec2 c = texture(u_prev, v_uv).rg;
    vec2 lap = -c;
    lap += 0.20*texture(u_prev,v_uv+vec2(u_texel.x,0)).rg;
    lap += 0.20*texture(u_prev,v_uv-vec2(u_texel.x,0)).rg;
    lap += 0.20*texture(u_prev,v_uv+vec2(0,u_texel.y)).rg;
    lap += 0.20*texture(u_prev,v_uv-vec2(0,u_texel.y)).rg;
    lap += 0.05*texture(u_prev,v_uv+u_texel).rg;
    lap += 0.05*texture(u_prev,v_uv-u_texel).rg;
    lap += 0.05*texture(u_prev,v_uv+vec2(u_texel.x,-u_texel.y)).rg;
    lap += 0.05*texture(u_prev,v_uv+vec2(-u_texel.x,u_texel.y)).rg;
    float u=c.x, v=c.y;
    float uvv = u*v*v;
    float f=u_feed, k=u_kill;
    float du=1.0*lap.x - uvv + f*(1.0-u);
    float dv=0.5*lap.y + uvv - (f+k)*v;
    u += du*1.0; v += dv*1.0;
    fragColor = vec4(clamp(u,0.0,1.0),clamp(v,0.0,1.0),0.0,1.0);
}
