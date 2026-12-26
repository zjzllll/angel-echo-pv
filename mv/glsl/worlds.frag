#version 330
in vec2 v_uv;
out vec4 fragColor;

uniform vec2 u_res;
uniform float u_time;
uniform float u_seed;
uniform int u_world;
uniform sampler2D u_sim;
uniform int u_use_sim;

const float PI = 3.14159265359;
vec3 BONE = vec3(0.847,0.824,0.769);
vec3 VERD = vec3(0.306,0.486,0.478);
vec3 AMBER= vec3(0.776,0.482,0.235);
vec3 ABYSS= vec3(0.094,0.239,0.271);
vec3 COB  = vec3(0.14,0.28,0.72);

float hash11(float p){ p=fract(p*0.1031); p*=p+33.33; p*=p+p; return fract(p); }
float hash21(vec2 p){ vec3 p3=fract(vec3(p.xyx)*0.1031); p3+=dot(p3,p3.yzx+33.33); return fract((p3.x+p3.y)*p3.z); }
vec2 hash22(vec2 p){
    vec3 p3=fract(vec3(p.xyx)*vec3(0.1031,0.1030,0.0973));
    p3+=dot(p3,p3.yzx+33.33);
    return fract((p3.xx+p3.yz)*p3.zy);
}
float noise(vec2 p){
    vec2 i=floor(p), f=fract(p);
    vec2 u=f*f*(3.0-2.0*f);
    return mix(mix(hash21(i),hash21(i+vec2(1,0)),u.x), mix(hash21(i+vec2(0,1)),hash21(i+vec2(1,1)),u.x), u.y);
}
float fbm(vec2 p){
    float v=0.0, a=0.5;
    mat2 m=mat2(0.80,-0.60,0.60,0.80);
    for(int i=0;i<5;i++){ v+=a*noise(p); p=m*p*2.03+vec2(7.1,3.7); a*=0.5; }
    return v;
}
vec2 voronoi(vec2 p){
    vec2 n=floor(p), f=fract(p);
    float f1=8.0, f2=8.0;
    for(int j=-1;j<=1;j++) for(int i=-1;i<=1;i++){
        vec2 g=vec2(i,j); vec2 o=hash22(n+g);
        o=0.5+0.42*sin(u_time*0.45+6.2831*o);
        vec2 r=g+o-f;
        float d=dot(r,r);
        if(d<f1){f2=f1;f1=d;} else if(d<f2){f2=d;}
    }
    return vec2(sqrt(f1),sqrt(f2));
}
float filmSpectral(float opd){
    // smooth spectral response approximated to muted verdigris, copper, slate
    float r=0.5+0.5*cos(opd*6.2831);
    float g=0.5+0.5*cos(opd*6.2831-2.1);
    float b=0.5+0.5*cos(opd*6.2831-4.2);
    vec3 c=vec3(r,g,b);
    return length(c);
}
vec3 toneDark(vec3 c){
    c = c/(1.0+c*0.65);
    // preserve neutral silver highlights rather than oversaturated rainbow
    return clamp(c,0.0,1.0);
}
float sdBox(vec3 p, vec3 b){ vec3 q=abs(p)-b; return length(max(q,0.0))+min(max(q.x,max(q.y,q.z)),0.0); }
float sdTorus(vec3 p, vec2 t){ vec2 q=vec2(length(p.xz)-t.x,p.y); return length(q)-t.y; }

// World 4: birefringent crystal gyroid prism lattice SDF
float mapCrystal(vec3 p){
    float rep=3.2;
    p = mod(p+rep*0.5, rep)-rep*0.5;
    float d1=abs(dot(p,normalize(vec3(1,1,1))))-0.36;
    float d2=abs(p.x)+abs(p.y)-1.15;
    float g=abs(sin(p.x*2.2+u_time*0.2)*cos(p.y*2.2)+sin(p.y*2.2)*cos(p.z*2.2)+sin(p.z*2.2)*cos(p.x*2.2))*0.22-0.045;
    return max(min(d1*0.8,d2*0.5),g);
}
float ferro_h(vec2 q){
    float h=0.0;
    for(int i=0;i<2;i++){
        vec2 v=voronoi(q*(6.2+float(i)*2.4)+vec2(float(i)*3.7, float(i)*1.9));
        h=max(h, exp(-v.x*v.x*11.0)*(1.0-float(i)*0.28));
    }
    return h;
}
vec3 calcNormal(vec3 p){
    vec2 e=vec2(0.002,0);
    return normalize(vec3(mapCrystal(p+e.xyy)-mapCrystal(p-e.xyy), mapCrystal(p+e.yxy)-mapCrystal(p-e.yxy), mapCrystal(p+e.yyx)-mapCrystal(p-e.yyx)));
}

void main(){
    vec2 uv = v_uv;
    vec2 p = (gl_FragCoord.xy - 0.5*u_res)/u_res.y;
    float t=u_time;
    float s=u_seed*0.137;
    vec3 col=vec3(0.02,0.025,0.03);

    if(u_world==0){
        // 0 Thin-film optical interference on a large curved soap-film lens
        vec2 q=p*1.55+vec2(t*0.035,-t*0.022);
        vec2 warp=vec2(fbm(q*1.4+vec2(t*0.04,0)),fbm(q*1.4+vec2(0,t*0.03+4.2)));
        float film=fbm(q+ (warp-0.5)*1.8);
        float r=length((p-vec2(0.08*sin(s),0.04*cos(s)))*vec2(0.78,1.18));
        float dome=smoothstep(1.05,0.72,r);
        float fres=pow(clamp(r,0.0,1.2),3.2);
        float opd = 0.25 + film*1.35 + r*r*0.55 + t*0.018;
        float ph=opd*PI*3.2;
        vec3 raw=vec3(0.5+0.5*cos(ph),0.5+0.5*cos(ph-2.05),0.5+0.5*cos(ph-4.1));
        // Pearlescent mineral palette: pearl bone, verdigris, oxidized copper
        vec3 irid=mix(vec3(0.85,0.82,0.76), VERD*1.6, smoothstep(0.2,0.85,raw.g));
        irid=mix(irid, AMBER*1.45, smoothstep(0.6,1.0,raw.r)*0.55);
        irid=mix(irid, raw*0.7+BONE*0.5, 0.25);
        float spec=pow(max(0.0,1.0-abs(film-0.56)*8.0),5.0);
        float rim=exp(-pow((r-0.86)*26.0,2.0))*dome;
        col = irid*(0.18+0.52*dome+0.22*fres) + BONE*spec*0.5*dome + BONE*rim*0.65;
    } else if(u_world==1){
        // 1 Schlieren heat convection: optical gradients of refractive index field
        vec2 q=p*2.6;
        q.x += sin(q.y*1.4 - t*0.7)*0.45;
        vec2 sp=vec2(q.x*2.2, q.y*1.4+t*1.15);
        float n0=fbm(sp), nx=fbm(sp+vec2(0.02,0)), ny=fbm(sp+vec2(0,0.02));
        vec2 grad=vec2(nx-n0,ny-n0)/0.02;
        float knife=dot(grad,normalize(vec2(0.85,0.52)));
        float plume=exp(-abs(p.x - 0.24*sin(p.y*3.6+t*0.7))*2.6)*smoothstep(-0.95,0.85,p.y);
        float plume2=exp(-abs(p.x+0.48-0.15*cos(p.y*5.0-t*0.6))*5.0)*0.55;
        float val=smoothstep(0.06,0.95,abs(knife))*(0.28+0.85*(plume+plume2));
        float glow=smoothstep(0.5,0.8,n0)*(plume+plume2)*0.22;
        col=mix(vec3(0.015,0.018,0.021),BONE,clamp(val*0.95,0.0,1.0)) + VERD*glow + AMBER*plume2*0.04;
    } else if(u_world==2){
        // 2 Ferrofluid Rosensweig peaks: glossy hexagonal lattice under magnetic field
        vec2 fq=p+vec2(0.05*sin(t*0.18),0.04*cos(t*0.14));
        float peak=ferro_h(fq);
        float e=0.006;
        float hx=ferro_h(fq+vec2(e,0.0));
        float hy=ferro_h(fq+vec2(0.0,e));
        vec3 n=normalize(vec3((peak-hx)*28.0, (peak-hy)*28.0, 1.0));
        vec3 L=normalize(vec3(-0.45,0.6,0.7));
        vec3 H=normalize(L+vec3(0,0,1));
        float spec=pow(max(dot(n,H),0.0),36.0);
        float fres=pow(1.0-max(n.z,0.0),3.0);
        col = vec3(0.012,0.016,0.018) + BONE*spec*1.4 + mix(VERD,BONE,0.5)*fres*0.38 + AMBER*peak*0.05;
    } else if(u_world==3){
        // 3 Pool caustics projected on carved limestone relief
        vec2 q=p*4.2+vec2(fbm(p*2.0+t*0.06),fbm(p*2.0-t*0.05))*1.5;
        vec2 v=voronoi(q);
        float caustic=pow(1.0-clamp((v.y-v.x)*3.8,0.0,1.0),4.0);
        float stone = fbm(p*9.0);
        float grooves = abs(sin(p.x*18.0 + fbm(p*3.0)*4.0));
        float relief = 0.55 + 0.25*stone + 0.2*smoothstep(0.1,0.0,grooves);
        float poolMask = smoothstep(0.95,0.25,length(p*vec2(0.85,1.25)));
        col = mix(vec3(0.015,0.022,0.024), mix(ABYSS,BONE,0.42), caustic*0.9*poolMask) * relief;
        col += VERD*caustic*0.25*poolMask;
    } else if(u_world==4){
        // 4 Birefringent crystal prism raymarch with internal absorption
        vec3 ro=vec3(sin(t*0.12+s)*1.4, cos(t*0.09)*0.7, -5.5+t*0.28);
        vec3 rd=normalize(vec3(p*1.05,1.0));
        float tr=0.0; bool hit=false; int steps=0;
        for(int i=0;i<42;i++){
            vec3 pos=ro+rd*tr; pos.xz*=mat2(cos(0.3),-sin(0.3),sin(0.3),cos(0.3));
            float d=mapCrystal(pos*1.15);
            steps=i; tr+=d*0.72;
            if(abs(d)<0.006){hit=true;break;}
            if(tr>14.0) break;
        }
        float fres=float(steps)/42.0;
        col=vec3(0.012,0.015,0.018);
        if(hit){
            vec3 pos=ro+rd*tr; vec3 n=calcNormal(pos*1.15);
            float nd=abs(dot(n,-rd));
            float ir = 0.5+0.5*sin(nd*14.0+pos.x*3.0+t*0.2);
            vec3 tint=mix(VERD,BONE,smoothstep(0.2,0.8,ir));
            tint=mix(tint,AMBER,0.25*(0.5+0.5*cos(pos.z)));
            col=tint*(0.12+0.45*pow(1.0-nd,2.0))+BONE*pow(max(0.0,dot(reflect(rd,n),normalize(vec3(-0.4,0.8,0.4)))),24.0)*0.9;
            col*=exp(-tr*0.08);
        } else { col=mix(VERD*0.08,vec3(0.01),fres); }
    } else if(u_world==5){
        // 5 Coherent two-point interference hyperbolic lithography on silver paper
        vec2 a=vec2(-0.55+0.08*sin(t*0.25),0.1*sin(t*0.2));
        vec2 b=vec2(0.55+0.08*cos(t*0.23),-0.1*sin(t*0.3));
        float d1=length(p-a), d2=length(p-b);
        float phase=(d1-d2)*105.0 + t*3.0 + fbm(p*2.5)*4.0;
        float fringe=0.5+0.5*cos(phase);
        float beam=exp(-0.7*length(p));
        float ink=smoothstep(0.3,0.7,fringe)*beam;
        float paper=0.94+0.06*noise(gl_FragCoord.xy*0.7);
        col=mix(vec3(0.02), BONE*paper, ink*0.88+0.04);
    } else if(u_world==6){
        // 6 Airy diffraction / optical aperture rings on photographic plate
        float k = 38.0 + 12.0*sin(t*0.3);
        float r = length(p-vec2(0.12*sin(s),0.05*cos(s)))*k;
        // Airy approximation (sin x / x)^2 modulated by oblique aperture non-circularity
        float x=max(r,0.001); float airy=(sin(x)/x)*(sin(x)/x)*pow(x,0.65);
        float rings=0.5+0.5*cos(r*2.2+fbm(p*4.0)*3.0);
        float core=exp(-r*r*0.018)*2.2;
        float halo=airy*0.55*rings;
        float vig=exp(-length(p)*1.8);
        col=(BONE*(core+halo)+VERD*halo*0.35)*vig;
        col+=vec3(0.015,0.017,0.02);
    } else if(u_world==7){
        // 7 Marangoni black-oil meniscus cells with metallic rim
        vec2 q=p*5.2;
        q += vec2(fbm(q*0.6+t*0.08), fbm(q*0.6-t*0.07+3.1))*1.8;
        vec2 v=voronoi(q);
        float edge=v.y-v.x;
        float rim=smoothstep(0.11,0.0,edge);
        float cellLight=0.5+0.5*sin(v.x*12.0+t*0.4);
        float spec=exp(-pow((edge-0.035)*34.0,2.0));
        col = vec3(0.015,0.02,0.023) + mix(VERD,AMBER,0.35)*rim*0.32 + BONE*spec*0.52*(0.4+0.6*cellLight);
        col += ABYSS*cellLight*0.22*(1.0-rim);
    } else if(u_world==8){
        // 8 Chladni resonance plate: nodal lines where bone sand gathers
        vec2 q=p*vec2(1.6,1.0)*5.5;
        q+=0.35*vec2(fbm(q*0.5+t*0.1),fbm(q*0.5-t*0.1));
        float a1=2.0+mod(u_seed,4.0)+sin(t*0.12)*1.2;
        float b1=3.0+mod(u_seed*1.7,5.0)+cos(t*0.09)*1.5;
        float ch = cos(a1*q.x)*cos(b1*q.y) - cos(b1*q.x)*cos(a1*q.y);
        float nodal = exp(-abs(ch)*18.0);
        float grain = hash21(floor(gl_FragCoord.xy*0.75)) ;
        float sand = nodal*smoothstep(0.25,0.85,grain+nodal*0.5);
        // metal plate micro brushing
        float brush = noise(vec2(p.x*120.0, p.y*2.0))*0.04;
        col = vec3(0.025+brush) + BONE*sand*1.15 + AMBER*exp(-abs(ch)*5.0)*0.06;
    } else if(u_world==9){
        // 9 Gray-Scott reaction-diffusion relief (state in u_sim R=U,G=V)
        vec2 suv = uv;
        vec2 texel=1.0/u_res;
        // sample sim texture with centered aspect mapping
        vec2 tuv=vec2(uv.x, (uv.y-0.5)*(u_res.y/544.0)+0.5);
        vec2 st=texture(u_sim, clamp(tuv,0.0,1.0)).rg;
        float v=st.g;
        float vx=texture(u_sim,tuv+vec2(1.0/512.0,0)).g - texture(u_sim,tuv-vec2(1.0/512.0,0)).g;
        float vy=texture(u_sim,tuv+vec2(0,1.0/288.0)).g - texture(u_sim,tuv-vec2(0,1.0/288.0)).g;
        vec3 n=normalize(vec3(-vx*26.0,-vy*26.0,1.0));
        vec3 L=normalize(vec3(-0.5,0.6,0.65));
        float diff=max(dot(n,L),0.0); float spec=pow(max(dot(n,normalize(L+vec3(0,0,1))),0.0),28.0);
        float rim=smoothstep(0.12,0.34,v)*(1.0-smoothstep(0.34,0.46,v));
        col=vec3(0.014,0.018,0.019) + mix(VERD*0.65,BONE*0.85,diff)*(0.18+0.65*smoothstep(0.05,0.35,v)) + BONE*spec*0.9 + AMBER*rim*0.25;
    } else if(u_world==10){
        // 10 Gravitational lensing of distant starfield around invisible mass
        vec2 c=p-vec2(0.08*sin(t*0.1),0.04*cos(t*0.13));
        float r=max(length(c),0.01);
        float rs=0.30+0.04*sin(t*0.2);
        vec2 src = c*(1.0 - (rs*rs)/(r*r)); // point-mass lens equation mapped to source plane
        float ang=atan(c.y,c.x);
        // procedural starfield on source grid
        vec2 sc = src*8.0;
        vec2 id=floor(sc); vec2 f=fract(sc)-0.5;
        float h=hash21(id);
        vec2 off=(hash22(id)-0.5)*0.6;
        float star=exp(-length(f-off)*120.0)*step(0.89,h);
        // Einstein ring glow and stretched arcs
        float ein=exp(-pow((r-rs)*42.0,2.0));
        float arcs = pow(0.5+0.5*cos(ang*19.0+t*0.4+noise(id)*8.0),12.0)*exp(-pow((r-rs)*14.0,2.0));
        col=vec3(0.008,0.01,0.014)+BONE*(star*1.6+ein*0.45+arcs*0.22)+VERD*ein*0.12;
        // slight photon ring shimmer
        col+=BONE*exp(-pow((r-rs*1.015)*180.0,2.0))*0.32;
    } else {
        // 11 Mach-Zehnder wavefront contour map on matte dark glass (engraved contour lines)
        float w = fbm(p*2.4+vec2(t*0.06,-t*0.04));
        float field = length(p-vec2(0.2,0.1))*4.0 - length(p+vec2(0.25,-0.1))*3.7 + w*2.4 + t*0.25;
        float frac=abs(fract(field)-0.5);
        float contour=smoothstep(0.045,0.0,frac);
        float fine=smoothstep(0.018,0.0,abs(fract(field*4.0)-0.5))*0.2;
        float mask=exp(-dot(p,p)*1.4);
        col=vec3(0.016,0.019,0.022) + mix(VERD,BONE,0.55)*(contour*0.7+fine)*mask;
    }

    // Subtle analog vignette and film grain in shader for physicality
    float vig = smoothstep(1.25,0.35,length(p*vec2(0.85,1.15)));
    col *= mix(0.35,1.0,vig);
    float g = (hash21(gl_FragCoord.xy + fract(t)*173.0)-0.5)*0.026;
    col += g;
    fragColor = vec4(clamp(col,0.0,1.0),1.0);
}
