#version 430
uniform vec2 res;
uniform float seed,u,t,bass,hit,high;
uniform int kind;
layout(location=0)out vec4 C;
#define R(a) mat2(cos(a),sin(a),-sin(a),cos(a))
#define PI 3.14159265
float h(vec2 p){vec3 q=fract(p.xyx*.1031);q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}
float noise(vec2 p){vec2 i=floor(p),f=fract(p); f=f*f*(3.-2.*f);return mix(mix(h(i),h(i+vec2(1,0)),f.x),mix(h(i+vec2(0,1)),h(i+1.),f.x),f.y);}
float fb(vec2 p){float f=0.,a=.5;for(int i=0;i<8;i++){f+=noise(p)*a;p=R(.85)*p*2.08+1.7;a*=.51;}return f;}
vec3 sun=normalize(vec3(.23*sin(seed),.041+.085*abs(cos(seed)),1));
vec3 cream=vec3(1.,.79,.56),ice=vec3(.48,.64,.72);
vec3 sky(vec3 ray){
 float d=distance(ray,sun);
 float haze=exp(-abs(ray.y)*6.);
 vec2 q=ray.xz/(.27+abs(ray.y));
 float cloud=fb(q*1.3+seed+vec2(t*.09,0));
 vec3 tint=mix(ice,cream,haze);
 vec3 bg=tint*(.11+.26*haze+1.02*exp(-d*3.));
 bg*=.29+.93*smoothstep(.18,.8,cloud);
 bg+=cream*(.64*exp(-d*21.)+2.5*smoothstep(.018,.016,d));
 for(int i=0;i<4;i++){
  float a=float(i);
  float y=fb(vec2(ray.x*5.+seed,a*5.+.5))*.25-.056-a*.015;
  bg=mix(bg,tint*(.19-a*.046)+cream*exp(-d*5.)*.33,smoothstep(.0,.002,y-ray.y));
 }
 return bg;
}
float surf(vec2 p){
 float r=length(p);
 float z=0.;float w=.5;
 for(int i=0;i<7;i++){
  p=R(1.41)*p*1.83;
  z+=w*abs(sin(p.x+.72*sin(p.y+t*.54)+t*.82));w*=.51;
 }
 if(kind==1)z=.2*z+.24*sin(r*14.-u*12.)*exp(-.31*r)+.18*sin(22.*r-2.*t)*exp(-r);
 return z;
}
vec3 lake(vec2 p){
 vec3 eye=vec3(.65*sin(seed+u*.52),.34+.18*cos(seed),-3.+u*1.3);
 vec3 rd=normalize(vec3(p.x,-p.y-.085+.19*sin(seed),.76));
 if(kind==1){eye.y=1.6;rd.yz=R(.92)*rd.yz;rd.y=-abs(rd.y);rd=normalize(rd);}
 if(rd.y>=0.)return sky(rd);
 float dis=-eye.y/rd.y;vec2 q=(eye+rd*dis).xz;
 vec2 e=vec2(.002+min(.09,.00021*dis),0);
 float a=surf(q);
 float b=surf(q+e.xy),d=surf(q+e.yx);
 vec3 N=normalize(vec3(a-b,e.x*(kind==1?6.:31.),a-d));
 vec3 ref=reflect(rd,N);
 float spec=pow(max(0.,dot(ref,sun)),220.);
 vec3 c=sky(ref)*(.3+.56*pow(1.-abs(dot(N,rd)),3.))+.028*ice+cream*spec*.85;
 c=mix(c,sky(vec3(rd.x,0,rd.z))*.85,1.-exp(-dis*.045));
 if(kind==1)c+=cream*.81*pow(clamp(1.-N.y,0.,1.),.69);
 return c;
}
vec3 drift(vec2 p){
 float x=0.,m=0.;vec2 uv=R(seed*.38+.22*u)*p;
 for(int i=0;i<36;i++){
  float fi=float(i),z=fract(h(vec2(fi,seed))+u*.119);
  float side=mod(fi,2.)*2.-1.;
  vec2 q=uv*(z+.09);
  vec2 pp=vec2((h(vec2(fi,73.))-.5)*.9,(h(vec2(61.,fi))-.5)*.64);
  vec2 v=q-pp*.9;
  float a=atan(v.y,v.x),r=length(v);
  float r0=.042+.036*h(vec2(fi,8.));
  float d=abs(r-r0*(1.+.07*sin(6.*a+fi+t*.52)));
  float focus=abs(z-.57-.26*sin(seed+u*2.));
  float w=.00058+.017*focus*focus;
  float l=exp(-d/w)*.00058/w;
  float lens=smoothstep(r0+.009,r0-.02,r);
  float fil=sin(19.*a+t+fi+53.*r);
  x+=(.2+pow(.5+.5*cos(a-1.2),4.))*l*1.91+lens*(.033+.048*fil*fil);
  float b=length(v-.019*vec2(cos(fi+u),sin(fi+u)));
  m+=exp(-abs(b-.009)/(w*1.8))*.00051/w;
 }
 return x*ice*1.4+cream*m;
}
float field(vec3 p){
 float z=length(p);
 float a=atan(p.y,p.x);float g=sin(seed);
 vec3 q=p;
 float sum=0.,w=.102;
 for(int i=0;i<5;i++){
  q.xy=R(.9+g)*q.xy;
  q.yz=R(.74-g*.41)*q.yz;
  sum+=w*dot(sin(q*4.+vec3(.18*t,-.23*t,.16*t)),cos(q.yzx*3.7));
  w*=.43;q*=2.03;
 }
 if(kind==4)return length(vec2(length(p.xy)-.84,p.z))-.238+sum*.6;
 if(kind==5)return p.y+.24+.08*sin(6.*p.x+u*5.)+sum;
 return z-.78+sum*.71;
}
vec3 liquid(vec2 p){
 vec3 eye=vec3(0,0,-2.77+u*.57);
 vec3 ray=normalize(vec3(p,.98));
 if(kind==5){eye=vec3(.9*sin(seed),1.3,-1.41);ray.yz=R(.84)*ray.yz;ray.y=-abs(ray.y);}
 eye.xz=R(.14*u)*eye.xz;ray.xz=R(.14*u)*ray.xz;
 float d=.05;
 for(int i=0;i<90;i++){
  float q=field(eye+d*ray);
  if(q<.001||d>8.)break;
  d+=q*.35;
 }
 if(d>7.7)return ice*.04;
 vec3 a=eye+d*ray;
 vec2 w=vec2(.0017,0);
 float f=field(a);if(f>.02)return ice*.03;
 vec3 N=normalize(vec3(field(a+w.xyy),field(a+w.yxy),field(a+w.yyx))-f);
 vec3 r=reflect(ray,N);
 float edge=pow(clamp(1.+dot(N,ray),0.,1.),3.);
 float l=pow(clamp(r.y*.5+.5,0.,1.),11.);
 vec3 c=ice*(.016+l*.54)+cream*(1.2*exp(-18.*abs(r.x-.62))+.3*exp(-9.*abs(r.y+.61)))+edge*ice*.61;
 c+=step(.947,r.z)*1.08;
 return c;
}
vec3 dunes(vec2 p){
 vec3 ro=vec3(.2,u*.21+1.5,-3.+4.*u);
 vec3 ray=normalize(vec3(p.x,-p.y-.21,.79));vec3 c=sky(ray);
 float d=.19;
 for(int i=0;i<80;i++){
  vec3 q=ro+ray*d;
  vec2 v=q.xz;
  float f=fb(v*.33+seed);
  float ht=q.y-.72*f-.29*sin(q.x+.8*f+seed);
  if(ht<.0009*d){
   vec2 w=vec2(.011,0);
   float b=fb(v*.33+seed+w),y=fb(v*.33+seed+w.yx);
   vec3 N=normalize(vec3(f-b,.015,f-y));
   float diff=max(0.,dot(N,sun));
   float a=fb(q.xz*22.);
   c=mix((vec3(.24,.28,.31)+cream*diff)*(.42+.78*a),c,1.-exp(-d*.044));break;
  }
  if(d>60.)break;d+=ht*.65;
 }
 return c;
}
void main(){
 vec2 p=(gl_FragCoord.xy-res*.5)/res.y;p=R(.074*sin(seed))*p;
 vec3 c;
 if(kind<=1)c=lake(p);else if(kind==2)c=drift(p);else if(kind==6)c=dunes(p);else c=liquid(p);
 C=vec4(c*(1.+.16*hit+.18*high),1.);
}
