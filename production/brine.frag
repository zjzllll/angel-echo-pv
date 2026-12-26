#version 430
uniform vec2 res;
uniform float t,u,seed,hit,high,bass;
uniform int kind;
layout(location=0) out vec4 C;
#define R(a) mat2(cos(a),sin(a),-sin(a),cos(a))
float h(vec2 p){vec3 q=fract(p.xyx*.1031);q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}
float noise(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h(i),h(i+vec2(1,0)),f.x),mix(h(i+vec2(0,1)),h(i+1.),f.x),f.y);}
float fb(vec2 p){float f=0.,a=.5;for(int i=0;i<8;i++){f+=noise(p)*a;p=R(.85)*p*2.08+1.7;a*=.51;}return f;}
vec2 cell(vec2 p,float f){
 vec2 id=floor(p),q=fract(p);
 vec2 dm=vec2(9.);
 for(int x=-1;x<=1;x++)for(int y=-1;y<=1;y++){
  vec2 i=vec2(x,y);
  vec2 r=i-q+.5+.42*sin(f+6.28*vec2(h(i+id),h(i+id+45.)));
  float d=dot(r,r);
  dm=vec2(min(dm.x,d),min(dm.y,max(dm.x,d)));
 }
 return sqrt(dm);
}
void main(){
 vec2 v=(gl_FragCoord.xy-.5*res)/res.y,p=v;
 float f=.27*t+seed,x=0.,m=0.,r=length(v),a=atan(v.y,v.x);
 float g=h(gl_FragCoord.xy+floor(t*30.));
 float s=sin(seed),n=3.+mod(floor(seed*4.),14.);
 if(kind==0){
  p=R(seed+u*.13)*p*(1.3+.7*s)+seed;
  vec2 q=vec2(fb(p+f*.13),fb(p+.4));
  float z=fb(p+q+u*.1);
  float h=abs(fract(z*26.+u*.8)-.5);
  x=.26*z+.58*(1.-smoothstep(.01,.105,h));
  m=smoothstep(.48,.5,z)*.4;
 }
 if(kind==1){
  p.x*=1.+.3*sin(seed);
  p.y+=.17*sin(seed*.37);
 
  float y=-p.y+.06;
  if(y<0.)y=abs(y)*1.7+.095*(noise(p*vec2(31,560)+t)-.5);
  float mountain=.19*fb(vec2(p.x*3.+seed,3.))-.027;
  float sky=smoothstep(mountain,mountain+.003,y);
  float light=0.;
  for(int i=0;i<17;i++){
   float z=(float(i)+g)/17.;
   vec2 q=vec2(p.x/(1.+y*1.7)+z*.3+s,z*.39+f*.13);
   float b=fb(q*3.);
   float h=.13+.26*sin(b*6.+f*.4);
   light+=pow(b,3.)*exp(-abs(y-h)*7.)*smoothstep(h-.03,h+.03,y)*noise(q*vec2(156.,3.));
  }
  x=sky*(.09+light*.98+.35*exp(-7.*y)+pow(g,275.)*.64);
  x+=.19*fb(vec2(p.x*24.,p.y*32.))*(1.-sky)*y*4.;
  if(p.y>.06)x*=.47;
 }
 if(kind==2 || kind==7){
  p=R(u*.21+seed)*p*(4.+n*.44);r*=1.+.4*s;p*=1.+.26*s;
  float z=0.;
  for(int i=0;i<8;i++){
   float b=3.14159*float(i)/n;
   vec2 q=R(b)*p;
   z+=sin(q.x*(2.2+sin(seed))+.26*sin(f*3.))*cos(q.y*(3.+cos(seed*3.))+.4*cos(f));
  }
  if(kind==7)z=sin(r*61.+.4*sin(t*4.))*sin(a*n)+cos(r*28.+n+u*2.)*sin(a*3.)*.6;
  float width=kind==2?.28:.072;
  x=exp(-abs(z)/width)*(.52+g*.82)+.26*exp(-abs(z)*.78);
  x*=smoothstep(1.08,.27,r);m=pow(x,3.);
 }
 if(kind==3){
  float y=p.y+.06+.3*s+.06*u;
  vec2 q=vec2(p.x+.3*s,.31+.24*cos(seed*7.))/max(.018,abs(y));
  float b=fb(q*vec2(2.,4.)+vec2(seed,t*.8));
  float z=fb(q*vec2(5.,16.)+b+f*.52);
  float sh=exp(-abs(p.x+.31*s-(z-.5)*.56)*5.);
  x=(.07+pow(z+.15,5.)*(1.45+sh*4.))*exp(-abs(y)*2.5);
  if(y<0.)x=.45*fb(p*6.+seed)*sh+.17;
  x+=sh*.75*exp(-abs(y)*15.);
 }
 if(kind==4){
  p=R(.41*s)*p*(.93+.34*cos(seed*4.));
  p.y+=.19*cos(p.x*3.+seed);
 
  for(int i=0;i<40;i++){
   float z=float(i)/39.;vec2 q=vec2(p.x*1.6+seed,z*2.+u*.51);
   float y=.63*z-.31+.65*(fb(q*1.9)-.5);
   float d=p.y-y;
   if(d>0.)x=.026+.14*(1.-z);
   x+=.81*exp(-abs(d)*420.)+.16*exp(-abs(d)*42.);
  }
 }
 if(kind==5){
  p*=1.9+.86*s;
  vec2 q=vec2(fb(p+seed),fb(p-f*.3));
  vec2 w=vec2(fb(p+3.*q+1.65+u*.14),fb(p+3.*q+seed));
  float z=fb(p+3.*w+u*.31);
  x=pow(z,3.)*2.3+.28*w.y;
  m=.52*pow(w.x,2.);
 }
 if(kind==6){
  vec2 q=p*(4.+n*.68)+seed;
  vec2 c=cell(q+.44*fb(q+f),f*1.6);
  float d=c.y-c.x;
  x=.1+.62*exp(-abs(d)*36.)+.24*pow(sin(d*19.+f),8.)+.3*exp(-c.x*8.);
  x*=.36+fb(q);m=.25*exp(-c.x*7.);
 }
 vec3 col=vec3(.76,.88,.91)*x+vec3(.71,.42,.22)*x*x*.49+m*vec3(.71,.24,.03);
 C=vec4(col*(.93+.12*bass+.085*hit),1.);
}
