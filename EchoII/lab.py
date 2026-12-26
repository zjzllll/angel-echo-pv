from pathlib import Path
s=Path('../production/print.frag').read_text('utf-8-sig')
def patch(a,b):
 global s
 assert a in s
 s=s.replace(a,b)
patch('uniform int treatment,gate,plate;', '''uniform int treatment,gate,plate,process,chapter;
uniform sampler2D ghost;
uniform float contact;''')
patch('float film=1.;','''float film=1.;
 vec2 reg=q;
 if(process==1){
  float a=sin(seed);
  vec2 ap=vec2(.61+.17*a,.395);
  float index=sign(p.x);
  float outside=step(ap.x,abs(q.x));
  q.x-=index*outside*(2.*ap.x+.035);
  vec2 box=ap-abs(q);
  float edge=min(box.x,box.y);
  film=mix(1.,.43,outside)*smoothstep(-.004,.004,edge);
  q=q*vec2(1.09/ap.x,.485/ap.y);
  q.x+=outside*index*.11*(u-.5);
  q=R(.011*a)*q;
 }
 if(process==2){
  float dist=length(p);
  float mag=fb(p*3.+seed+vec2(t*.24,-t*.11));
  float rim=abs(mag-.48);
  q*=1.+.016*mag;
  q+=.035*vec2(cos(9.*mag),sin(12.*mag))*smoothstep(.15,.008,rim)*(hit+.23);
 }
 if(process==3){q*=.66+.2*u;q=R(.31*k)*q;}
 if(process==4){q*=.61+.17*age;q+=vec2(.18*sin(seed),.073*cos(seed));}
 if(process==5){q*=.91+.09*(1.-u);}
 if(process==6){q=R(.09*(age-.5))*q*(.87+.12*age);}
''')
patch('vec3 c=texture(neg,uv).rgb;', '''vec3 c=texture(neg,uv).rgb;
 vec3 diff=textureLod(neg,uv,4.5).rgb;
 if(plate==4){
  float y=luma(c);
  c=max(vec3(0.),(c-.114)*1.21);
  c=mix(c,vec3(luma(c)),.21);
  c+=vec3(.16,.135,.077)*pow(diff,vec3(1.44));
  c+=vec3(.032,.054,.066)*(1.-y);
  float glow=pow(max(0.,luma(diff)-.33),1.3);
  c+=glow*vec3(.29,.182,.124);
 }
 if(process==1){
  float raw=luma(c);
  vec2 d=R(-.71)*gl_FragCoord.xy;
  float hatch=smoothstep(-.88,.88,sin(d.y*1.36+raw*3.14+1.93*grain));
  float pat=fb(p*5.+seed)*.72+noise(p*136.)*.23+grain*.1;
  vec3 light=vec3(.95,.876,.736)*(.72+.39*pat);
  vec3 black=vec3(.036,.045,.045);
  vec3 tone=mix(black,light,clamp(.04+raw*.93+.26*(hatch-.5),0.,1.));
  float pre=step(0.,sin(seed*3.42));
  c=mix(tone,c*.87+.09*light,pre*.76);
  if(k<-.63)c=mix(c,vec3(.17,.35,.47)*.2+vec3(.79,.89,.95)*raw,.67);
 }
 if(process==2 || process==3 || process==4){
  vec2 xuv=p*vec2(.343,.78)+.5;
  vec3 dbl=texture(ghost,xuv).rgb;
  float l=luma(c);
  if(process==2){
   float m=fb(p*2.6+vec2(-.13*t,seed));
   vec3 op=mix(c,dbl*.9+c*.35,.66*smoothstep(.48,.69,m));
   c=mix(op,max(op,dbl*.82),smoothstep(.79,.95,m+.3*hit));
   c+=vec3(.55,.26,.095)*exp(-84.*abs(m-.54-.08*sin(t)));
  }else if(process==3){
   float a=smoothstep(.17,.64,l+.22*grain);
   c=mix(vec3(.018,.023,.028)+dbl*.19,vec3(.73,.68,.61)*(1.-dbl*.76)+.56*c,a);
  }else {
   c=mix(c,dbl,step(.47,noise(floor(p*37.)*.27+seed))*snapAmount);
  }
 }'''.replace('snapAmount','(.49+.43*hit)'))
patch('c*=vign*gain*mask*film;', '''c*=vign*gain*mask*film;
 if(process==1){
  float border=abs(abs(reg.y)-.405);
  float x=abs(reg.x);
  float tick=step(.94,fract(x*61.))*step(.415,abs(reg.y))*step(abs(reg.y),.421);
  c+=vec3(.48,.4,.31)*(tick+.62*step(border,.00082));
  c+=vec3(.92,.28,.11)*step(abs(x-.02),.018)*step(abs(reg.y+.438),.0012);
  c+=vec3(.16,.107,.059)*pow(max(.0,1.-length(reg-vec2(k*.81,-.15))),5.);
 }
 if(plate==4 || process==5){
  float f=fb(vec2(p.x*2.+p.y*.53,sin(seed)*3.+p.y*.81+u*.116));
  float a=pow(max(0.,f),3.)*.46;
  c+=mask*(vec3(.30,.38,.41)*a+vec3(1.,.59,.35)*max(0.,luma(diff)-.25)*.12);
 }
 if(process==5){
  float x=p.x-.15*sin(seed)-.23*u;
  c+=vec3(.29,.147,.046)*pow(max(0.,1.-abs(x)),6.)*max(0.,.51-p.y)*(.5+hit);
 }
 if(process==6)c*=.58;
''')
patch('float strength','float strength') if 'float strength' in s else None
patch(' c=max(vec3(0),c-.019);',''' c=max(vec3(0),c-.019);
 float l=luma(c);vec3 split=vec3(.007,.018,.024)*(1.-l)+vec3(.14,.058,.012)*pow(max(0.,l),3.);
 c+=split;
 c=mix(c,vec3(luma(c)),.12);
 c*=1.-smoothstep(.93,1.23,abs(p.x))*.14;
 c+=vec3(.031,.024,.018)*pow(max(0.,.94-abs(p.x+sin(seed))),7.)*hit;
 ''')
patch('grain*(.04+.104','grain*(.035+.08')
Path('silver.frag').write_text(s,encoding='utf8')
