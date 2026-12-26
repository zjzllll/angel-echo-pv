#version 430
uniform vec2 res;
uniform float seed,u,t,bass,hit;
uniform int kind;
layout(location=0)out vec4 C;
#define R(a) mat2(cos(a),sin(a),-sin(a),cos(a))
float h(vec2 p){vec3 q=fract(p.xyx*.1031); q+=dot(q,q.yzx+33.33); return fract((q.x+q.y)*q.z);}
float noise(vec2 p){vec2 i=floor(p),f=fract(p); f=f*f*(3.-2.*f);return mix(mix(h(i),h(i+vec2(1,0)),f.x),mix(h(i+vec2(0,1)),h(i+1.),f.x),f.y);}
float fb(vec2 p){float f=0.,a=.5;for(int i=0;i<7;i++){f+=noise(p)*a;p=R(.85)*p*2.08+1.7;a*=.51;}return f;}
float box(vec3 p, vec3 b){vec3 d=abs(p)-b;return min(0.,max(d.x,max(d.y,d.z)))+length(max(d,0.));}
float trap;
float de(vec3 p){
 vec3 v=p;float s=1.; trap=1.;
 if(kind==0 || kind==3){
  float n=3.+floor(mod(seed,7.));
  p.z+=seed;
  if(kind==0){
  float a=atan(p.y,p.x)+.05*p.z*sin(seed);
  a=abs(mod(a,6.283185/n)-3.14159/n);
  p.xy=length(p.xy)*vec2(cos(a),sin(a));
  }else p.x=abs(p.x);
  p.z=mod(p.z+2.,4.)-2.;
  p.x-=2.4;
  if(kind==3){p.xy=R(.28*sin(seed))*p.xy;p.y*=.58+.39*cos(seed*.35);}
  if(kind==0)p.yz=R(.44*sin(seed))*p.yz;
  for(int i=0;i<6;i++){
   p=abs(p);
   if(p.x<p.y)p.xy=p.yx;if(p.x<p.z)p.xz=p.zx;if(p.y<p.z)p.yz=p.zy;
   p=p*2.25-vec3(1.51,.92+.2*sin(seed),.58);
   p.xy=R(.16*sin(seed))*p.xy;
   s*=2.25; trap=min(trap,length(p)*.7);
  }
  return box(p,vec3(1.2,.88,.98))/s;
 }
 if(kind==1){
  p.x=abs(p.x);p.z+=floor(seed)*7.;vec2 id=floor(p.xz*2.);
  vec2 g=fract(p.xz*2.)-.5;
  float y= .96+1.7*h(id)*h(id+31.)-min(2.,.36*id.x);
  return min(.017,.5*box(vec3(g.x,2.*(p.y-y-3.),g.y),vec3(.48,6.,.48)));
 }
 if(kind==2){
  p.xz=R(seed+u*.5)*p.xz;p.xy=R(.42*sin(seed))*p.xy;
  vec3 w=p;float dr=1.,r=1.,pw=3.+mod(floor(seed),8.);
  for(int i=0;i<9;i++){
   r=max(.00001,length(w));if(r>2.3)break;
   trap=min(trap,r);
   float a=acos(clamp(w.z/r,-1.,1.))*pw,b=atan(w.y,w.x)*pw;
   dr=pow(r,pw-1.)*pw*dr+1.;
   w=pow(r,pw)*vec3(sin(a)*cos(b),sin(a)*sin(b),cos(a))+p+vec3(.16*sin(seed),.09*cos(seed),.11*sin(t));
  }
  return .5*log(r)*r/dr;
 }
 if(kind==9){
  p.x=abs(p.x);p.xy=R(.15*sin(seed))*p.xy;p.y=abs(p.y)-1.6;
  p.z=mod(p.z+1.,2.)-1.;
  for(int i=0;i<6;i++){
   p=2.*clamp(p,-1.,1.)-p;
   float r=dot(p,p);float k=clamp(1./r,1.,3.);
   trap=min(trap,r);p=p*k*2.15+v*.05-vec3(1.33,.7,.65);s*=2.15*k;
  }return length(p)/s-.00045;
 }
 p.xy=R(u*.36)*p.xy;p.xz=R(seed+u*.6)*p.xz;
 for(int i=0;i<8;i++){
  p=abs(p);p.xy=R(.36+sin(seed)*.45)*p.xy;p.yz=R(.74+.1*cos(t*.8))*p.yz;
  p=2.03*p-vec3(.78,.83,1.); s*=2.03;trap=min(trap,length(p)*.8);
 }
 return box(p,vec3(1.45))/s;
}
vec3 canyon(vec3 o,vec3 r){
 vec2 p=o.xz+.43*seed; p.x=o.x;
 vec2 cell=floor(p),st=sign(r.xz),inv=1./max(abs(r.xz),vec2(.000001));
 vec2 end=(.5+st*(cell+.5-p))*inv;
 float d=0.;vec3 n=vec3(0,-1,0);float id=0.;
 for(int i=0;i<120;i++){
  vec2 a=vec2(abs(cell.x+.5),cell.y);float z=min(end.x,end.y);
  float y=1.51-min(1.,max(0.,a.x-1.))*(.4+3.2*h(a)*h(a+1.18))-.16*h(a+16.);
  if(o.y+d*r.y>y){id=h(a);break;}
  if(o.y+z*r.y>y){d=(y-o.y)/r.y;n=vec3(0,-1,0);id=h(a);break;}
  d=z;
  if(end.x<end.y){end.x+=inv.x;cell.x+=st.x;n=vec3(-st.x,0,0);}
  else{end.y+=inv.y;cell.y+=st.y;n=vec3(0,0,-st.y);}
 }
 vec3 pt=o+d*r;
 float sun=max(0.,dot(r,normalize(vec3(.05,-.09,1.))));
 float sky=.21+.65*fb(r.xy*5.+seed)+pow(sun,51.)*.73+pow(sun,500.)*2.;
 float al=.03+.55*(.25+id)*(.4+fb((pt.xy+pt.z*vec2(.84,.12))*8.))*(.2+.8*max(0.,dot(n,normalize(vec3(.4,-1.,.26)))));
 float c=mix(al,sky,1.-exp(-.058*d));
 return vec3(.72,.87,.92)*c+vec3(1,.36,.1)*pow(sun,41.)*.31;
}
void main(){
 vec2 xy=(gl_FragCoord.xy-.5*res)/res.y;
 float a=sin(seed*45.);float tt=u*(1.6+abs(a)*2.3)+seed*.38;
 vec3 ro=vec3(.12*a,.08*cos(seed),tt),rd=normalize(vec3(xy,.64+.2*sin(seed*4.)));
 rd.xy=R(kind==0?seed+u*.22:0.)*rd.xy;
 if(kind==3){
  rd.xy=R(1.15*sin(seed)+u*.19)*rd.xy;
  rd.xz=R(.4*cos(seed*1.73))*rd.xz;
 }
 if(kind==0)ro.y+=.34*sin(seed*3.14);
 if(kind==4||kind==2){ro.z=(kind==4?-2.35:-3.22)+u*.85;
 if(sin(seed*17.)<0.){ro.z+=kind==4?.58:1.02;ro.x=.32*sin(seed);ro.y=.34*cos(seed);}rd=normalize(vec3(xy,.91));}
 if(kind==1){ro.y=.44*sin(seed)+.21;rd.y+=.29*cos(seed*3.3);rd.xy=R(.42*sin(seed*4.))*rd.xy;rd=normalize(rd);C=vec4(canyon(ro*2.,rd),1.);return;}
 vec3 L=normalize(vec3(.14*a,-.15,1.));
 if(kind==1)L=normalize(vec3(.05,-.02,1.));
 if(kind==4||kind==2)L=normalize(vec3(.65,-1.,-.39));
 float sh=max(0.,dot(rd,L));
 float d=.02+.035*h(gl_FragCoord.xy+t),r=0.,ao=1.,glow=0.;vec3 p;
 for(int i=0;i<100;i++){
  p=ro+d*rd;r=de(p);
  if(kind==1){
   vec2 cell=fract(2.*p.xz);
   vec2 exitdist=(step(vec2(0.),rd.xz)-cell)/rd.xz*.5;
   float limit=min(exitdist.x,exitdist.y);
   float y=.96+1.7*h(floor(vec2(abs(p.x),p.z+floor(seed)*7.)*2.))*h(floor(vec2(abs(p.x),p.z+floor(seed)*7.)*2.)+31.)-min(2.,.36*floor(abs(p.x)*2.));
   if(p.y<y-.003)r=max(r,min(limit+.002,(y-p.y)/max(rd.y,.00001)));
   else r=de(p);
  }glow+=.008*exp(-r*6.);
  if(r<min(.00048*d,.009)||d>32.)break;
  d+=r*.81;
 }
 float m=trap; float sun=pow(sh,28.)*.65+pow(sh,420.)*.72+pow(sh,3000.)*3.;
 float sky=.13+sun+max(0.,-rd.y)*.46;
 if(kind==1)sky*=.3+1.25*fb(rd.xy*6.+seed);
 if(kind==4||kind==2)sky=.015+.15*exp(-dot(xy,xy)*3.);
 float light=sky;float spec=0.;
 if(d<32.){
  vec2 e=vec2(.00055*d,0.);
  vec3 n=normalize(vec3(de(p+e.xyy)-de(p-e.xyy),de(p+e.yxy)-de(p-e.yxy),de(p+e.yyx)-de(p-e.yyx)));
  float occ=clamp(.35*de(p+n*.03)/.03+.65*de(p+n*.26)/.26,.01,1.);
  float al=.25+.6*fb((p.xy+p.z*vec2(.65,.8))*14.);
  float df=max(0.,dot(n,L));
  spec=pow(max(0.,dot(reflect(rd,n),L)),18.)*occ;
  float f=pow(1.-abs(dot(n,rd)),3.);
  light=al*(.08+.34*m+df*1.4+f*.54)*occ*occ+2.*spec;
  if(kind==1)light+=.25*occ;
  float fog=1.-exp(-d*(kind==4?.013:.086));
  light=mix(light,sky,fog);
 }
 if(kind==4||kind==2)light*=2.1;light+=glow*.062+sun*(.13+.16*bass);
 vec3 c=vec3(.62,.79,.81)*light+vec3(.55,.32,.18)*light*light*.55+vec3(.006,.01,.013);
 c+=vec3(1.,.49,.18)*spec*.46;
 C=vec4(c,1.);
}
