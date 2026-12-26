#version 430
uniform vec2 res;
uniform float seed,u,t,bass,hit,high,gain,age,fade,strength,opacity;
uniform int treatment,gate,plate;
uniform sampler2D neg,letter,old;
layout(location=0)out vec4 C;
#define R(a) mat2(cos(a),sin(a),-sin(a),cos(a))
float h(vec2 p){vec3 q=fract(p.xyx*.1031); q+=dot(q,q.yzx+33.33); return fract((q.x+q.y)*q.z);}
float noise(vec2 p){vec2 i=floor(p),f=fract(p); f=f*f*(3.-2.*f);return mix(mix(h(i),h(i+vec2(1,0)),f.x),mix(h(i+vec2(0,1)),h(i+1.),f.x),f.y);}
float fb(vec2 p){float f=0.,a=.5;for(int i=0;i<6;i++){f+=noise(p)*a;p=R(.85)*p*2.08+1.7;a*=.51;}return f;}
float luma(vec3 c){return dot(c,vec3(.25,.64,.11));}
vec3 wash(float x,vec3 a,vec3 b,vec3 c){return mix(mix(a,b,smoothstep(.015,.65,x)),c,smoothstep(.56,1.,x));}
void main(){
 vec2 st=gl_FragCoord.xy/res, p=(st-.5)*vec2(res.x/res.y,1.);
 float frame=floor(t*24.),grain=(h(gl_FragCoord.xy+frame)-.5);
 float dirt=h(vec2(frame,seed));
 vec2 q=p+(vec2(dirt,h(vec2(4,frame)))-.5)*.0016;
 float mask=1.,k=sin(seed*123.9);
 if(gate==1){mask=step(max(abs(q.x)*.78,abs(q.y)),.427);q*=1.15;}
 if(gate==2){float id=round(q.x/.586);q.x-=id*.586;mask=step(abs(q.x),.284)*step(abs(q.y),.397)*step(abs(id),1.1);q*=1.23+id*.24;q.x+=id*(.26+.14*u);}
 if(gate==3){mask=1.-smoothstep(.444,.451,length(q));q*=1.105;}
 if(gate==4){mask=step(abs(q.y),.327)*step(abs(q.x),.83);q*=1.31;}
 if(gate==5){q.x=abs(q.x)-.26;q.x*=1.24;}
 float film=1.;
 if(gate==6){
  vec2 grid=vec2(k>0.?2.65:1.76,k>0.?3.23:3.15);
  vec2 id=round(q*grid);
  mask=step(abs(id.x),k>0.?2.:1.)*step(abs(id.y),1.);
  q=q*grid-id;mask*=step(abs(q.x),.488)*step(abs(q.y),.48);
  q*=vec2(1.57,.97)*mix(.46,1.,h(id+seed));
  q+=vec2(.14*id.x,.043*id.y);
  film=.51+.72*h(id+seed+floor(age*4.));
 }
 if(plate==1||plate==2){
  float speed=plate==2?.85:.16;
  q*=1./(1.045+speed*(k<0.?1.-u:u));
  q.x+=.07*k*(u-.5);q.y+=.025*(u-.5);
  if(plate==2)q=R(.14*(u-.5))*q;
 }
 vec2 uv=q*vec2(res.y/res.x,1.)+.5;
 vec3 c=texture(neg,uv).rgb;
 vec3 blur=textureLod(neg,uv,3.).rgb;
 if(plate==0)c=mix(c,textureLod(neg,uv,1.35).rgb,.23)+.103*blur;
 if(plate==3)c=mix(c,textureLod(neg,uv,1.8).rgb,.46)+.16*blur;
 float y=luma(c);
 float d=length(p),r=length(q);
 float vign=1.-smoothstep(.18,1.35,d)*.69;
 vec3 red=vec3(1.,.205,.045),ink=vec3(.013,.016,.021),bone=vec3(.97,.93,.84);
 if(treatment==1)c=wash(y,ink,vec3(.23,.48,.47),vec3(1.14,1.09,.87));
 if(treatment==2)c=wash(y,ink,vec3(.85,.153,.026),vec3(1.22,.96,.67));
 if(treatment==3)c=wash(y,vec3(.01,.017,.075),vec3(.08,.19,.93),vec3(1.,1.13,1.3));
 if(treatment==4)c=wash(1.-y,ink,vec3(.49,.43,.31),bone);
 if(treatment==5)c=wash(y,ink,vec3(.79,.51,.24),bone);
 if(treatment==6){
  float z=fb(q*6.+seed+u*.45);
  c=mix(c,red*1.45,smoothstep(.65,.72,z+y*.38)*smoothstep(.05,.7,y));
  c+=bone*exp(-90.*abs(z+y*.38-.7))*.76;
 }
 if(treatment==7){
  vec2 xy=R(.37)*gl_FragCoord.xy*.135;
  float dotp=smoothstep(.03,-.03,length(fract(xy)-.5)-sqrt(max(0.,1.-y))*.64);
  c=mix(ink,bone,dotp);
 }
 if(treatment==8){
  float edge=abs(y-luma(blur));c=bone*pow(edge*2.,.65)+vec3(.05,.17,.2)*y;
 }
 if(treatment==9){
  vec2 v=q*vec2(57.,120.);
  float z=fb(q*3.+seed+u*.14);
  float s=y*2.+z*3.+u;
  c=wash(fract(s),ink,vec3(.17,.27,.33),vec3(.86,.92,.85))*.78+red*step(4.,s)*.61;
 }
 c=c*(.84+.08*bass+.12*hit)+.047*blur+.16*max(blur-.48,0.)*vec3(1.4,.7,.31);
 c+=vec3(.053,.036,.022)*pow(max(0.,1.-abs(q.x-.85*k)),7.)*dirt;
 c*=vign*gain*mask*film;
 if(plate==1 || plate==2){
  float ar=sin(seed*8.);
  vec2 lp=vec2(.73*ar+(.29*u-.16),.16*cos(seed));
  vec2 dl=p-lp;
  float gl=pow(max(0.,1.-length(dl*vec2(.68,1.1))),4.);
  c+=mask*gl*vec3(1.,.62,.31)*(.085+hit*.16)*(.57+2.*luma(blur));
  if(ar<-.42){
   float particulate=fb(vec2(p.x*3.+u*.37+seed,p.y*3.5+u*.043));
   c+=mask*vec3(.18,.185,.17)*smoothstep(.52,.84,particulate)*(.63+.33*bass);
  }
 }
 
 for(int i=1;i<5;i++){
  float z=float(i);vec2 pp=p*(6.+13.*z)+vec2(seed+sin(z*5.)*.4*t,t*.37*z);
  vec2 id=floor(pp);float a=h(id);
  float size=.009*z+.034*h(id+6.);
  float b=length(fract(pp)-.5+.35*sin(id.yx*3.4+a*14.+t*.52));
  c+=bone*smoothstep(size,.0,b)*step(.91,a)*(.23+.3*high)*mask;
 }
 if(strength>0.){
  vec2 id=floor(gl_FragCoord.xy/vec2(8.+4.*floor(mod(seed,5.))));
  float m=noise(id*.135+seed),z=h(id+seed);
  vec2 flow=round(26.*(vec2(m,noise(id*.12+9.7))-.5)+p*12.)/res;
  vec3 hist=texture(old,st+flow).rgb;
  if(k>0.){
   float acid=fb(q*4.+u*.34+seed)+.125*luma(hist);
   float e=.26+.82*(1.-strength)+.31*age;
   c=mix(c,hist,smoothstep(e,e+.1,acid));
   c+=exp(-58.*abs(acid-e))*vec3(1.32,.38,.076)*strength;
  }else c=mix(c,hist,step(.36+.55*age,.72*m+.28*z)*strength);
 }
 vec2 pix=vec2(1./res.x,0.);
 vec2 a=texture(letter,st).rg*opacity;
 c*=1.-texture(letter,st+pix*2.).r*.38*opacity;
 c=mix(c,bone,a.x);c=mix(c,red,a.y);
 c=max(vec3(0),c-.019);
 c=pow(c,vec3(.966));
 c+=ink*.87+grain*(.04+.104*sqrt(clamp(luma(c),0.,1.)));
 if(dirt>.95)c+=step(abs(p.x-(dirt-.974)*39.),.0005)*.15;
 C=vec4(c*fade,1);
}
