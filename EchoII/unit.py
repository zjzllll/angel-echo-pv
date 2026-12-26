import sys,os
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import studio as st
from studio import *
import csv
cards=list(csv.reader(open('../production/shots.csv',encoding='utf-8-sig')))[1:]
sc.world.color=(.0009,.0014,.002)
sc.view_settings.exposure=-.56
def particles(size=3,num=1500):
 v=[];f=[]
 for j in range(num):
  x,y,z=[random.uniform(-size,size) for _ in range(3)];s=random.random()**3*size*.0016
  n=len(v);v.extend([(x+s,y,z),(x,y+s,z),(x-s,y,z+s),(x,y-s,z-s)]);f.extend([(n,n+1,n+2),(n,n+3,n+1),(n+2,n+3,n),(n+1,n+3,n+2)])
 mesh('Salt dust',v,f,al)
def receiver_set():
 receiver();particles(3,2500)
 for i in range(65):
  x=random.uniform(-8,8);y=random.uniform(1.6,7);z=random.uniform(-4,4)
  cyl((x,y,z),random.choice([.004,.012,.048]),15,random.choice([gold,wire,black]),N=8)
  if i%4==0:cyl((x,y,z),.019,random.uniform(.15,1.6),lit,N=8)
def tape():
 rig();particles()
 box((0,.56,0),(5,.62,3),black,bevel=.09)
 for s in [-1,1]:
  g=group('Reel',(1.08*s,0,.26));g.rotation_euler.x=pi/2
  h=group('Transport',parent=g)
  spin(h,(0,0,s*.41),(0,0,-6.13))
  cyl((0,0,0),.73+.16*s,.246,wire,h,120)
  for i in range(40):ring((0,0,-.12+i*.006),.73+.16*s,.0026,black,h)
  for z in [-.14,.14]:
   ring((0,0,z),1,.026,al,h);ring((0,0,z),.96,.011,gold,h);ring((0,0,z),.9,.008,al,h)
   cyl((0,0,z),.26,.028,al,h)
   for j in range(6):
    a=tau*j/6
    o=box((.575*cos(a),.575*sin(a),z),(.79,.119,.025),al,h,.009);o.rotation_euler.z=a
    cyl((.215*cos(a),.215*sin(a),z+.015),.023,.016,black,h,6)
  cyl((0,0,.19),.12,.13,black,h);cyl((0,0,.26),.067,.038,gold,h)
  for i in range(18):ring((0,0,.19+.004*i),.12,.0017,al,h)
  line([(0,-.73-.16*s,0),(-s*.4,-1.32,0),(-s*1.08,-1.32,0)],.01,wire,g)
  for j in range(3):
   a=-s*(.45+j*.241)
   cyl((a,-1.34,0),.11,.44,al,g)
   cyl((a,-1.34,.23),.074,.026,black,g)
   cyl((a,-1.34,.25),.034,.027,gold,g)
  for j in range(28):
   box((s*(2.19+j*.008),.219,-.7+j*.051),(.2,.09,.016),wire)
 for j in range(11):box((-.46+j*.092,.19,-.78),(.047,.05,.09),lit if j<8 else black)
def cathedral():
 particles(10,2600)
 box((0,2,-.19),(76,84,.4),water)
 for s in (-1,1):
  for j in range(13):
   y=j*2.8-12.
   x=s*3.94
   g=group('Pier',(x,y,0))
   cyl((0,0,5),.51,10,onyx,g)
   for i in range(12):
    a=tau*i/12
    cyl((.51*cos(a),.51*sin(a),4),.076,8,stone,g,12)
   for z,r,d in [(.15,.91,.32),(.39,.73,.17),(.54,.62,.1),(4.7,.62,.05),(5,.7,.23),(5.21,.63,.13)]:
    cyl((0,0,z),r,d,stone,g,24)
   for k in range(4):
    arc=[(s*(3.94-k*.11)*cos(a*.5*pi),y+.06*k,5+4.2*sin(a*.5*pi)+a*1.16) for a in np.linspace(0,1,40)]
    line(arc,.083 if k in (0,3) else .05,gold if k==1 else stone)
   box((s*6,y,5),(1,2.68,11),onyx)
   box((s*5.3,y+1.35,5),(.22,.052,10),white)
  for i in range(38):
   x=.2+i*.182;z=3.4+4.8*(.5+.5*cos(x*1.66))**2+.43*(i%2)
   cyl((s*x,16.,.5+z/2),.084,z,al,N=24)
   cyl((s*x,16.,z+.54),.088,.067,gold,N=16)
   cyl((s*x,16.,.82),.09,.09,black,N=16)
 box((0,17,5),(17,.31,11),black)
 box((0,15.9,5),(.096,.11,10),white)
 for i in range(4):box((0,8,.077+.15*i),(4.2-i*.46,4.2-i*.46,.16),onyx)
 ring((0,8,3.4),1.63,.034,lit).rotation_euler.x=pi/2
 ring((0,8,3.4),1.75,.056,gold).rotation_euler.x=pi/2
 for i in range(27):
  x=(i-13)*.085;z=2.8-1.5*math.cos(x)
  cyl((x,8,6+z/2),.006,12-z,gold,N=8);cyl((x,8,z+.41),.031,.8,al,N=12)
 light((0,7,8),(0,8,1),1250,2,(1,.75,.49))
 for s in (-1,1):
  light((s*3,14,4),(0,16,4),1100,2,(.64,.8,1.),6)
  for y in [-4,2,7]:light((s*4.8,y,5),(0,y+3,1),320,1,(.53,.76,1.),4.)
 light((0,12,4),(0,5,2),900,2,(1,.69,.35),5)
def record(name,setup,views):
 total=sum(int(cards[i][1])-int(cards[i][0]) for i,*_ in views)
 st.duration=total
 setup();cd=b.data.cameras.new('Anamorphic');o=obj('Dolly',cd);sc.camera=o;cd.dof.use_dof=True;cd.dof.aperture_blades=9;o.rotation_mode='QUATERNION'
 frame=1
 for i,start,end,aim,lens,*extra in views:
  row=cards[i];n=int(row[1])-int(row[0])
  stop,roll=(extra+[0,0])[:2];cd.dof.aperture_fstop=stop or 2.4
  cd.lens=lens
  sc.timeline_markers.new('CUT %03d'%i,frame=frame)
  for j in range(n):
   t=j/(n-1);u={'匀速':t,'缓入':t*t,'缓出':1-(1-t)**3,'双缓':t*t*(3-2*t)}[row[8]]
   o.location=Vector(start).lerp(Vector(end),u);v=Vector(aim)-o.location
   o.rotation_quaternion=v.to_track_quat('-Z','Y')@Quaternion((0,0,1),roll*(u-.5))
   cd.dof.focus_distance=v.length
   for prop in ('dof.focus_distance','dof.aperture_fstop','lens'):cd.keyframe_insert(prop,frame=frame)
   for prop in ('location','rotation_quaternion'):o.keyframe_insert(prop,frame=frame)
   frame+=1
 with open(name+'.csv','w',newline='') as fd:
  w=csv.writer(fd);f=1
  for i,*_ in views:
   n=int(cards[i][1])-int(cards[i][0]);w.writerow([i,name,f,n]);f+=n
 st.shoot(name, [m.frame for m in sc.timeline_markers] if 'proof' in args else None)
if __name__=='__main__':
 if 'Probe' in args:
  record('Probe',receiver_set,[
  (10,(1.8,-8,.3),(.2,-6.6,.4),(0,0,.04),41),
  (21,(-1.4,-1.9,.7),(.42,-2.1,.12),(0,-.57,.02),69,3.8,.61),
  (25,(1.2,-4.1,.43),(-1.5,-3,.35),(0,0,.05),45,2.8,-.26),
  (35,(0,-.4,-5.),(0,-.4,-2.65),(0,0,-.7),49,2.,1.1),
  (54,(2.4,-5.,-2.1),(.7,-4.2,-.72),(0,0,-.15),40,1.8,.65),
  (80,(1,-2.6,2.7),(-1.5,-2,1.9),(0,0,.7),67,2.8),
  (95,(.1,-1.55,1.6),(.52,-1.77,1.2),(0,0,1.42),82,2.,-.34),
  (234,(1.5,-4.,0),(1.55,-2.4,-.25),(0,0,0),51,2.,1.3),
  (298,(.3,2.,-.7),(1.2,2.3,-.5),(0,0,-.3),63,3.4,.7)])
 if 'Transport' in args:
  record('Transport',tape,[
  (6,(.42,-6.6,1.86),(-.01,-5.,.48),(0,0,0),43,2.,.24),
  (12,(-2.41,-2.,.5),(-1.41,-1.72,.6),(-1.08,-.22,.26),76,2.8),
  (15,(-1.5,-1.22,-.89),(.4,-1.49,-.89),(0,-.1,-1.06),65),
  (41,(3.5,-1.,1.45),(2.3,-1.24,1.48),(1.42,0,.8),68,1.6,.5),
  (49,(1.08,-3,.26),(1.08,-1.7,.26),(1.08,0,.26),43,1.8,1.),
  (219,(.02,-2,2.14),(.02,-1,1.),(0,0,-.1),45,2.,-.13),
  (231,(-3,-2,0),(-2,-1.1,.1),(1,0,.28),42),
  (237,(-.1,-4.,-.4),(.05,-3.1,-.48),(0,0,-.15),40,2.,.23),
  (284,(-.62,-1.,-.4),(.45,-1.,-.4),(0,0,-.77),62),
  (293,(2,-4.5,-1.7),(-1.2,-3.2,-1.6),(0,0,-.52),46,1.2,-.42)])
 if 'Nave' in args:
  record('Nave',cathedral,[
  (38,(2.3,-9,.55),(1.18,-3,.65),(0,8,3.),29,2.,-.25),
  (62,(-3,6,1.1),(-1,7,1.4),(0,8,3.4),24,2.,.34),
  (86,(.1,-4,7),(.1,2,7),(0,8,4.),24,2.6,.8),
  (147,(0,0,1.7),(0,4,2.),(0,4.5,10),18,3.4,1.3),
  (191,(0,-6,1.26),(0,1.5,1.77),(0,8.,3.45),25,4.2),
  (200,(3.2,4,.4),(2.45,5.6,1.37),(0,8,2.),27),
  (207,(.3,8.4,1.),(-.27,9.6,1.45),(0,16,4.),32,4.,.23),
  (215,(.42,5.8,3.32),(-.32,6.6,3.44),(0,8,2.98),48,2.6,.25),
  (240,(-2.4,-5,3.),(-.33,5.,2.9),(0,8,3.4),29,2.5,-.13),
  (327,(2.,8.,6.),(.33,8.,5.),(0,8.,2.2),28,2.6,1.2)])

