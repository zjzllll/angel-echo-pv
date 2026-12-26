#version 430
uniform float seed,t,u,bass,hit,high,scale;
uniform int kind;
uniform sampler2D specimen;
out vec3 tint;
#define PI 3.14159265
#define T 6.2831853
#define R(a) mat2(cos(a),sin(a),-sin(a),cos(a))
float h(float x){uint v=floatBitsToUint(x);v^=v>>16;v*=0x7feb352du;v^=v>>15;v*=0x846ca68bu;v^=v>>16;return float(v)/4294967295.;}
vec2 cs(float a){return vec2(cos(a),sin(a));}
vec3 ring(float a,float b,float r){return vec3(cs(a)*(1.+r*cos(b)),r*sin(b));}
void main(){
 float i=float(gl_VertexID),s=h(i+1.),j=h(i+1930.),k=h(i+397.7),q=h(i+345.23);
 float a=T*s,b=T*j,sg=q>.5?1.:-1.,w=sin(seed*17.53),f=t*.49+seed;
 float n=floor(3.+12.*fract(seed*.38));float ph=floor(j*106.)/106.*T;
 vec3 p=vec3(0.);vec3 col=mix(vec3(.51,.83,.92),vec3(1.,.81,.55),k);
 float br=.118,zoom=.83+.34*cos(seed*1.49)+u*.35;
 if(kind==0){
  float y=s*3.-1.5;
  float r=.024+(.04+.74*pow(abs(y*.91),2.))*pow(j,.65);
  p=vec3(r*cs(ph*7.+f+y*3.),y);p=p.xzy;p.x+=sin(y*4.+f)*.17;
 }
 if(kind==1){
  float y=s*s,rd=sin(s*1.65)*(.78+.14*cos(17.*b))+sin(s*16.+f)*.05;
  p=vec3(rd*cs(b),y-.57).xzy;
  if(k<.4)p=vec3((.55+.11*sin(s*7.+f+ph))*cs(ph+.3*s),.39+s*1.7).xzy;
  p.y+=.1*cos(f*3.+s*2.);
 }
 if(kind==2){
  float ph2=floor(j*56.)/56.*T;
  float r=.51+.36*pow(s,4.)+.05*sin(a*5.);
  p=vec3(cs(ph2)*r*cos(a),sin(a)*r);
  if(q<.63)p=vec3(cs(b)*cos(a),sin(a))*(.61+.053*cos(b*n)*sin(9.*a+f));
 }
 if(kind==3){
  float z=exp(-.202*a*3.);
  p=vec3(cs(a*3.)*(.87+.35*cos(ph))*z*1.6,.6*z*sin(ph));
  p.x-=.42;
 }
 if(kind==4){
  float l=sg*ph*.27;
  p=vec3(sin(l)*s*1.45, .69-cos(l)*s*1.64,.31*sin(l*7.+s*6.+f)*s);
  p.xy+=cs(l*5.+f)*pow(k,8.)*.096;
 }
 if(kind==5 || kind==8){
  float v=floor(j*72.)/72.;
  float y=.43-.78*sin(1.57*v);
  p=vec3(sg*(.018+pow(v,.78)*1.38)*s,y*s-.23*sin(PI*s)+.43*pow(s,7.)*(1.-v),.48*sin(f*2.+v*3.)*s*s);
  if(kind==8){p.xy=R(-sg*.34)*p.xy;p.y+=.39;
    p.xy+=cs(k*T)*pow(s,16.)*.048;}
  p.y+=sin((s*62.+v*3.)*T)*q*.016;
  br=.205;
 }
 if(kind==6){
  float y=s*3.8-1.9;
  p=vec3(y,cos(4.*y+ph+f)*.24,sin(7.*y+ph)*.32);
  p.yz=R(sin(y*2.+f)*3.)*p.yz;
 }
 if(kind==7){
  p=vec3(4.*s-2.,.16*sin(a*2.+f+b)+.28*cos(a+b+f)+.064*sin(14.*a+ph),j*2.-1.);
  p.y+=.03*sin(6.*ph+a*15.+f);br=.265;
 }
 if(kind==9){
  float r=.37+.05*cos(ph*9.+f);
  p=vec3(cs(a)*cos(b),sin(b))*r;
  p.x+=sg*(.39+.18*cos(f*2.));p.y+=sin(a*4.+ph*3.)*.048;
 }
 if(kind==10){
  float y=s*2.-1.;
  p=vec3(sin(10.*y+ph)*cos(6.*y+ph+f),y,cos(13.*y+ph)*.7);
  p.xz*=.16+abs(y);p.xz=R(y*4.+f)*p.xz;
 }
 if(kind==11){
  float z=round((s-.5)*46.)/23.;
  p=vec3(sin(z*4.+f)*.2,z,cos(z*4.+f)*.22);
  p.x+=sin(b)*(.2+.42*cos(z*2.));
  p.z+=.35*cos(b);p.y+=.14*cos(b)*cos(z*2.);
 }
 if(kind==12){
  p=ring(a,ph,.019);p.xz=R(floor(k*7.)*.42+f*.8)*p.xz;p.yz=R(floor(k*7.)*.37)*p.yz;
  p*=.77;
 }
 if(kind==13){
  float x=round((j-.5)*80.)/40.;
  p=vec3(x*1.7,(s-.5)*(.36+1.71*pow(abs(cos(x*4.6+f*.25)),5.)),k*.26);
  p.y+=.08*cos(x*31.);p.x+=.012*cos(b*51.);
 }
 if(kind==14){
  p=ring(a,a*n+ph*.45,.26+.14*sin(ph+f))*.74;p.z+=sin(3.*a+f)*.34;
 }
 if(kind==15){
  p=vec3(cs(b)*s*1.28,k*2.-1.);
  p.y+=.35*sin(p.x*6.+f+p.z*1.3);
  p.xz=R(p.y*2.+f)*p.xz;br=.28;
 }
 if(kind==16){
  vec2 uv=vec2(s,j);vec3 src=textureLod(specimen,uv,0.).rgb;
  float l=dot(src,vec3(.25,.6,.15));
  float depth=textureLod(specimen,uv,3.).g;
  p=vec3((uv-.5)*vec2(3.3,1.48),(depth-.47)*.69);
  float m=smoothstep(.63,.93,k)*u*u;
  p+=vec3(cos(17.*j+f),sin(8.*s+f),2.)*m*.6;
  p.xz=R(w*.65*(u-.46))*p.xz;p.yz=R(.24*(u-.5))*p.yz;
  col=mix(vec3(.7,.91,1.),vec3(1.,.67,.37),l)*(.045+pow(l,1.25)*1.8);
  br=.49;zoom=1.07+.24*u;
 }else{
  if(w>.28){
   p.xy=R(.47*w*sin(4.*p.z+f))*p.xy;
   p.z+=.26*cos(n*p.y+u*2.);
  }
  if(w<-.47){
   float off=floor(k*3.)-1.;
   p*=.62;p.x+=off*.88;p.y+=off*.18*cos(f);
   p.yz=R(off*.76)*p.yz;
  }
  if(kind==12||kind==7||kind==13||kind==15||kind==10)br*=2.2;
  p+=vec3(h(i+93.),h(i+25.),h(i+812.))*.018;
  p*=1.+.058*bass+.012*hit;
  p.xz=R((kind==5||kind==8?.22:.75)*w+(u-.5)*1.2)*p.xz;
  p.yz=R(.45*sin(seed+u*.78))*p.yz;
  p.xy=R(.13*w+(u-.5)*.16)*p.xy;
  if(k<.045)p+=vec3(sin(b),cos(14.*b),sin(a))*q*.7;
 }
 float z=3.1+p.z;float blur=abs(p.z+.21*sin(f));
 vec2 ndc=p.xy*vec2(.45,1.)*4.18*zoom/z;
 float sz=clamp(1.32+pow(blur,3.)*3.8+pow(q,24.)*1.6,1.15,8.);
 gl_Position=vec4(ndc,0,1);gl_PointSize=sz*scale;
 tint=col*br*(.57+1.3*q)*3.3/(sz*sz)*(.89+.23*high);
}
