import sys,os
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from unit import *
def feather(g,p,d,width,material):
 start=Vector(p);v=Vector(d);normal=Vector((-v.z,0,v.x)).normalized()
 def center(t):return start+v*t+Vector((0,.116*sin(pi*t),-.11*t*t))
 verts=[];faces=[]
 for i in range(37):
  t=i/36;w=width*pow(sin(pi*t),.6)*(.76+.24*t)
  for j in [-1,0,1]:
   verts.append(tuple(center(t)+normal*w*j+Vector((0,.049*abs(j)*sin(t*pi),0))))
  if i:
   for k in [0,1]:
    l=i*3+k;faces.append((l-3,l-2,l+1,l))
 mesh('Vane',verts,faces,material,parent=g,smooth=False)
 line([tuple(center(t)+Vector((0,-.007,0))) for t in np.linspace(0,.93,19)],.004,gold,g)
def wings():
 rig();particles(4,2500)
 for side in [-1,1]:
  root=group('Alula');root.scale.x=side
  for j in range(9):
   root.rotation_euler=(.04,.18*cos(j*1.8),.16*sin(j*1.8))
   root.keyframe_insert('rotation_euler',frame=1+int(j*(st.duration-1)/8))
  for y in (-.08,.08):
   line([(.05+t*1.78,y,.04+1.07*sin(t*2.1)-.17*sin(6.28*t)) for t in np.linspace(0,1,48)],.027,gold,root)
  for i in range(41):
   t=i/40;x=.05+t*1.78;z=.04+1.07*sin(t*2.1)-.17*sin(6.28*t)
   ball((x,-.08,z),.038,al,root)
   feather(root,(x,.083*t,z),(.18+1.52*t**2,.12,-1.22+.71*t+.72*t**5),.1,bone if i%6 else al)
   feather(root,(x,-.13,z),(.17+1.12*t*t,.03,-.61+.48*t+.34*t**5),.078,gold if i%5==0 else bone)
   if not i%2:rod((x,-.105,z),(x+.33*t,-.141,z-.23),.011,gold,root)
  for i in range(16):
   a=i/15
   feather(root,(.07+.024*i,.1,-.03),(.13+1.67*a,.22,-1.41+.19*a),.07,black)
 g=group('Ciborium')
 for i in range(7):
  o=ring((0,0,.14),.41+.024*i,.011,gold if i%2 else lit,g)
  o.rotation_euler.x=pi/2;o.rotation_euler.z=.27*(i-3)
 ball((0,0,.14),.235,black,g);ball((0,-.101,.14),.176,gold,g);ball((0,-.219,.14),.098,lit,g)
 for i in range(17):cyl((0,0,-.16-.077*i),.105-.004*i,.058,al if i%3 else gold,g)
 for j in range(121):
  a=tau*j/121;r=random.uniform(1.5,2.43)
  rod((.91*cos(a),.61,.12+.91*sin(a)),(r*cos(a),.61,.12+r*sin(a)),.006,gold if j%6 else lit,g,6)
 for r in [.72,.76,.92,.99,1.31]:ring((0,.58,.14),r,.009,gold,g).rotation_euler.x=pi/2
 spin(g,(0,0,0),(0,tau/3,0))
def spiral():
 rig();particles()
 h=group('Labyrinth');spin(h,(.13,0,-.12),(-.23,1.17,.46))
 for j in range(210):
  a=j*.067;r=1.18*math.exp(-a*.171);x=r*cos(a);z=r*sin(a)
  g=group('Septum',(x,0,z),h);g.rotation_euler.y=-a;g.scale=(r,r,r)
  for side in [-1,1]:
   arc=[(.32*cos(t),.38*sin(t),.027*sin(t*2)) for t in np.linspace(.22,pi*1.51,22)]
   line([(a,b*side,c) for a,b,c in arc],.013 if j%8 else .021,bone if j%8 else gold,g)
  if not j%3:ball((.29,-.11,.03),.032,gold,g)
  if not j%7:
   line([(.22,-.14,0),(.52,-.12,0),(.57,-.14,.06)],.006,al,g)
   ball((.57,-.14,.06),.022,lit,g)
 for off in [-.21,0,.21]:
  line([(1.18*math.exp(-a*.171)*cos(a),off*math.exp(-a*.171),1.18*math.exp(-a*.171)*sin(a)) for a in np.linspace(0,14,290)],.014,gold,h)
 for j in range(35):
  x=(j-17)*.21;line([(x,2,z) for z in [-4.,4.]],.002,gold)
def fault():
 particles(15,1200)
 z0=0
 box((0,0,-.24),(200,200,.48),water)
 for side in [-1,1]:
  for j in range(48):
   y=-12+j*.76;x=3.4+.67*sin(y*.38)+.27*sin(y*1.35)
   for i in range(3):
    z=1.3+i*2.4+random.uniform(0,2.8)+sin(.28*y)*1.2
    block=box((side*(x+1.18*i),y,z/2-.1),(1.13,.71,z),onyx if i==0 else stone,bevel=.021)
    block.rotation_euler.y=side*.043*cos(y)
    if i==0 and not j%5:
     box((side*(x-.59),y,z*.5),(.025,.049,z-.2),lit)
  box((side*11,13,11),(8,9,22),onyx)
 for i in range(8):
  y=i*5.-12;box((0,y,8+sin(y)),(18,.22,.35),black);line([(-8,y+.3,7),(0,y+.3,6.7),(8,y+.3,7)],.012,wire)
 for r in [4,4.13]:
  ring((0,30,4),r,.043,white).rotation_euler.x=pi/2
 ball((0,31.,4.),3.92,black)
 box((0,39,12),(95,.2,48),white)
 for i in range(30):
  y=i*1.21-13; box((0,y,.029),(1.39+.21*sin(y),1.14,.1),onyx,bevel=.014)
 light((0,20,10),(0,9,1),4800,5,(1,.66,.41))
 light((0,2,12),(0,2,1),2000,8,(.6,.77,.96),20)
 light((1,-14,9),(0,-6,3),980,3,(.48,.74,.88))
if 'Seraph' in args:
 record('Seraph',wings,[
 (45,(1.2,-3.3,.2),(1.4,-1.8,.2),(1.35,0,.42),78,2.6,-.34),
 (121,(-1.8,-3.1,.81),(-.66,-2.4,.64),(-.63,0,.22),61,2.3,.12),
 (166,(1,-3.6,1.1),(.04,-2.13,.19),(0,0,.14),72,3.4,.74),
 (193,(2.9,4.2,1.),(.2,3.7,.29),(0,.6,.14),47,3.2,-.5),
 (229,(-1.5,-5.2,1.),(-1.7,-4.1,1.6),(-1.72,0,.29),53),
 (287,(2.6,-3.4,.1),(.4,-2.75,.1),(1.8,0,.3),42),
 (318,(.5,-3,-.4),(.1,-3,0),(0,0,-.51),65,2.1,1.3),
 (330,(1.1,-5.3,1.3),(-.3,-3.7,.4),(0,0,.14),56),
 (355,(0,-9.45,.68),(0,-7.83,.52),(0,0,0),43,4.2),
 (364,(2.9,-7.1,-1.46),(-.4,-5.1,-.3),(0,0,.12),34,3.8,.35),
 (376,(-2.1,2.9,-.5),(-.6,2.2,-.5),(0,.6,.2),46),
 (414,(.24,-5.3,.4),(0,-11,0),(0,0,0),39,3.2)])
if 'Ear' in args:
 record('Ear',spiral,[
 (27,(.22,-6,1.),(.13,-4.36,.1),(.36,0,.27),37),
 (76,(-.9,-3,.5),(-.2,-1.4,.32),(-.53,0,0),72,3.4),
 (97,(.43,-3,1.6),(.9,-1.,1.1),(.7,0,.6),50,1.4),
 (125,(1.73,-3.9,1.84),(.2,-3.3,.24),(.15,0,.33),43,2.7,-.71),
 (137,(-.4,-2.,1.64),(.1,-1.3,1.),(0,0,.62),78),
 (141,(0,-2.3,0),(0,-1.1,0),(0,0,0),52,2.8,.88),
 (158,(1.35,-.7,-.9),(1.25,-1.,-.72),(.47,0,-.13),54),
 (184,(.5,-2,.61),(.9,-2.4,0),(0,0,0),46),
 (218,(.52,3.,.26),(-.73,2.76,1.),(0,0,.2),51),
 (348,(-.83,-2.,.4),(-1.5,-1.,.13),(-.32,0,0),47),
 (396,(-1.1,-4.2,-.6),(.12,-5.64,-.41),(0,0,0),44)])
if 'Causeway' in args:
 record('Causeway',fault,[
 (34,(0,-8,.71),(0,1.,.67),(0,29,4.),28),
 (65,(-1.6,-2.,1.),(-.4,5.43,.53),(0,29,3.),25,3.8,.66),
 (98,(1,-3.,2.),(1,4.,3.3),(4,13,4.),37),
 (136,(0,3.,1.46),(0,11.,1.9),(0,30,4.),31,3.4,.05),
 (178,(0,4.,10.),(0,11.,9.),(0,9,.1),20,4.2,1.),
 (260,(-1.,5.,4.),(.5,12.,2.),(0,30,4.),32,2.,-.4),
 (281,(1.,14.,2.4),(1.,19.,2.),(0,30,4.),42),
 (302,(-1.,10.,.68),(.31,16.,1.5),(0,30,4.),26,2.3,.42),
 (333,(0,13.,4.),(0,22.,4.),(0,30,4.),33,2.5,-.65),
 (372,(0,19.3,3.),(0,23.2,4.),(0,30,4.),28)])

