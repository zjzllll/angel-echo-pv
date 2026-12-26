import bpy as b,math,os,sys,time,random
from pathlib import Path
from mathutils import Vector,Quaternion
from math import pi,cos,sin,tau,sqrt
import numpy as np
root=Path(__file__).resolve().parent
os.chdir(root)
env=np.load('../production/env.npy')
args=sys.argv[sys.argv.index('--')+1:]
b.ops.wm.read_factory_settings(use_empty=True)
sc=b.context.scene
sc.render.engine='CYCLES'
cp=b.context.preferences.addons['cycles'].preferences
cp.compute_device_type='OPTIX'
for x in cp.get_devices_for_type('OPTIX'):x.use=x.type=='OPTIX'
sc.cycles.device='GPU';sc.cycles.samples=6;sc.cycles.max_bounces=3
sc.cycles.use_denoising=True;sc.cycles.denoiser='OPTIX';sc.cycles.use_adaptive_sampling=False
sc.render.resolution_x=1440;sc.render.resolution_y=648;sc.render.resolution_percentage=100
sc.render.fps=30;sc.render.use_persistent_data=True;sc.render.image_settings.file_format='JPEG';sc.render.image_settings.quality=97
sc.view_settings.view_transform='AgX'
sc.view_settings.look='AgX - Medium High Contrast'
sc.world=b.data.worlds.new('Absence');sc.world.color=(.016,.022,.023)
random.seed(325)
def mat(name,c,met,rough,texture=0,light=0):
 m=b.data.materials.new(name);m.diffuse_color=(*c,1);m.use_nodes=True
 nodes=m.node_tree.nodes;link=m.node_tree.links.new;bs=nodes.get('Principled BSDF')
 bs.inputs['Base Color'].default_value=(*c,1);bs.inputs['Metallic'].default_value=met;bs.inputs['Roughness'].default_value=rough
 if texture:
  co=nodes.new('ShaderNodeTexCoord');no=nodes.new('ShaderNodeTexNoise');no.inputs['Scale'].default_value=texture;no.inputs['Detail'].default_value=5.
  link(co.outputs['Object'],no.inputs['Vector'])
  bp=nodes.new('ShaderNodeBump');bp.inputs['Strength'].default_value=.48;bp.inputs['Distance'].default_value=.024 if texture<18 else .0028
  link(no.outputs['Fac'],bp.inputs['Height']);link(bp.outputs[0],bs.inputs['Normal'])
  ramp=nodes.new('ShaderNodeValToRGB');a,z=ramp.color_ramp.elements;a.position=.29;z.position=.71
  a.color=(*(v*.14 for v in c),1);z.color=(*c,1)
  link(no.outputs['Fac'],ramp.inputs[0]);link(ramp.outputs[0],bs.inputs['Base Color'])
 if light:bs.inputs['Emission Color'].default_value=(*c,1);bs.inputs['Emission Strength'].default_value=light
 return m
gold=mat('Burnished brass',(.66,.34,.11),.91,.31,52)
al=mat('Pewter',(.54,.57,.58),.86,.28,75)
black=mat('Blued steel',(.063,.086,.095),.77,.38,32)
wire=mat('Woven sheath',(.014,.018,.021),.15,.58,96)
lit=mat('Filament',(1,.44,.105),0,.28,0,6)
white=mat('Opal',(.84,.94,1.),0,.3,0,4)
stone=mat('Weathered travertine',(.56,.5,.39),.13,.65,6)
bone=mat('Bone china',(.81,.74,.59),.18,.34,37)
onyx=mat('Basalt',(.081,.088,.094),.18,.46,7)
water=mat('Flood',(.09,.16,.19),.68,.19,3.5)
def link(o):
 sc.collection.objects.link(o);return o
def obj(n,data,loc=(0,0,0),m=None,parent=None):
 o=link(b.data.objects.new(n,data));o.parent=parent;o.location=loc
 if m and not data.materials:data.materials.append(m)
 return o
def group(n,p=(0,0,0),parent=None):return obj(n,None,p,None,parent)
def light(p,target,power,size,col=(1,.8,.61),height=None):
 l=b.data.lights.new('Softbox','AREA');l.energy=power;l.color=col;l.shape='RECTANGLE';l.size=size;l.size_y=height or size
 o=obj('Bank',l,p);o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler();return o
def mesh(n,v,faces,m,p=(0,0,0),parent=None,smooth=False):
 data=b.data.meshes.new(n);data.from_pydata(v,[],faces);data.update()
 if smooth:data.polygons.foreach_set('use_smooth',[True]*len(data.polygons))
 return obj(n,data,p,m,parent)
cache={}
def lathe(profile,m,p=(0,0,0),parent=None,N=96,name='Casting'):
 key=tuple(profile),m,N
 if key in cache:return obj(name,cache[key],p,m,parent)
 v=[(r*cos(tau*i/N),r*sin(tau*i/N),z) for r,z in profile for i in range(N)]
 f=[(j*N+i,j*N+(i+1)%N,(j+1)*N+(i+1)%N,(j+1)*N+i) for j in range(len(profile)-1) for i in range(N)]
 o=mesh(name,v,f,m,p,parent,True);cache[key]=o.data;return o
def cyl(p,r,h,m,parent=None,N=48):
 d=min(.008,r*.09,h*.15);return lathe([(0,-h/2),(r-d,-h/2),(r,-h/2+d),(r,h/2-d),(r-d,h/2),(0,h/2)],m,p,parent,N,'Pin')
def ring(p,r,w,m,parent=None,N=96):
 return lathe([(r+w*cos(tau*i/10),w*sin(i*tau/10)) for i in range(11)],m,p,parent,N,'Beading')
def ball(p,r,m,parent=None):return lathe([(r*sin(i*pi/20),-r*cos(i*pi/20)) for i in range(21)],m,p,parent,40,'Pearl')
def box(p,d,m,parent=None,bevel=0):
 v=[(x*d[0]/2,y*d[1]/2,z*d[2]/2) for x in (-1,1) for y in (-1,1) for z in (-1,1)]
 o=mesh('Block',v,[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)],m,p,parent)
 if bevel:
  md=o.modifiers.new('Chamfer','BEVEL');md.width=bevel;md.segments=2
 return o
def line(points,w,m,parent=None):
 d=b.data.curves.new('Cable','CURVE');d.dimensions='3D';d.bevel_depth=w;d.bevel_resolution=2;sp=d.splines.new('POLY');sp.points.add(len(points)-1);sp.points.foreach_set('co',[c for p in points for c in (*p,1.)]);return obj('Cable',d,(0,0,0),m,parent)
def rod(a,z,r,m,parent=None,N=16):
 v=Vector(z)-Vector(a);o=cyl((Vector(a)+Vector(z))/2,r,v.length,m,parent,N);o.rotation_euler=v.to_track_quat('Z','Y').to_euler();return o
def dial(root,r,z,num=72):
 for j in range(num):
  t=tau*j/num;l=.049 if j%6 else .14
  rod(((r-l)*cos(t),(r-l)*sin(t),z),(r*cos(t),r*sin(t),z),.006 if j%6 else .012,gold,root,6)
def rig():
 light((-3,-2,3.5),(0,0,0),460,2.8,(.71,.85,1.),1.)
 light((2.3,1.7,-.2),(0,0,0),640,1.2,(1.,.67,.37),4.)
 light((.9,-3.,.4),(0,0,0),76,.3,(1.,.88,.7),3.)
 light((-1,2.,.2),(0,0,0),380,1,(.64,.84,1.))
def receiver():
 rig();g=group('Suspension')
 cyl((0,0,3),.059,4.6,wire,g)
 for k in range(6):
  line([(.051*cos(k*tau/6+z*.24),.051*sin(k*tau/6+z*.24),.92+z*.012) for z in range(240)],.014,black,g)
 lathe([(0,-.75),(.165,-.7),(.3,-.57),(.5,-.23),(.56,.04),(.54,.32),(.4,.46),(.17,.86),(.13,1.05),(0,1.05)],black,parent=g)
 for z,r,m in [(-.61,.29,gold),(-.29,.51,al),(-.21,.56,gold),(-.16,.53,black),(.1,.61,gold),(.255,.58,black),(.31,.56,gold),(.41,.48,al),(.78,.257,gold),(.86,.2,al),(.96,.17,gold),(1.05,.14,black)]:
  cyl((0,0,z),r,.064,m,g);ring((0,0,z-.03),r,.009,al,g)
 for i in range(28):
  a=tau*i/28;c,s=cos(a),sin(a)
  rod((.544*c,.544*s,.33),(.221*c,.221*s,.806),.019,gold,g)
  rod((.532*c,.532*s,-.23),(.245*c,.245*s,-.68),.025,al,g)
  if not i%2:cyl((.583*c,.583*s,.146),.022,.039,black,g,6)
 for i in range(17):ring((0,0,.342+i*.025),.515-.016*i,.009,al,g)
 for i in range(9):ring((0,0,-.12+i*.021),.561,.006,gold,g)
 for i in range(3):
  h=group('Gimbal',parent=g);ring((0,0,0),.95+i*.133,.013 if i else .026,gold if i!=1 else al,h);ring((0,0,.02),.92+i*.133,.003,al,h)
  for j in range(8):
   t=tau*j/8;ball(((.95+i*.133)*cos(t),(.95+i*.133)*sin(t),0),.031,al,h)
  spin(h,(1.32+i*.2,.12,i*.94),(.37*i,.76-i*.18,1.7-i*.52))
 ball((0,0,-.77),.093,lit,g);spin(g,(0,-.06,0),(.14,.12,1.93))
def spin(o,at,change):
 for i in (0,1):
  o.rotation_euler=[v+i*d for v,d in zip(at,change)];o.keyframe_insert('rotation_euler',frame=1+i*(duration-1))
def camera(start,end,aim,lens,stop=3.6,roll=0):
 cd=b.data.cameras.new('Scope');o=obj('Camera',cd);sc.camera=o;cd.lens=lens;cd.dof.use_dof=True;cd.dof.aperture_fstop=stop;cd.dof.aperture_blades=8
 for i in range(duration):
  t=i/(duration-1);o.location=Vector(start).lerp(Vector(end),t)
  v=Vector(aim)-o.location;q=v.to_track_quat('-Z','Y')@Quaternion((0,0,1),roll*(t-.5));o.rotation_mode='QUATERNION';o.rotation_quaternion=q
  cd.dof.focus_distance=v.length;cd.dof.keyframe_insert('focus_distance',frame=i+1)
  for a in ('location','rotation_quaternion'):o.keyframe_insert(a,frame=i+1)
def shoot(name,limit=None):
 folder=root/'cycles'/name;folder.mkdir(parents=True,exist_ok=True)
 sc.render.filepath='//cycles/'+name+'/';sc.frame_start=1;sc.frame_end=duration;sc.frame_set(1)
 b.ops.wm.save_as_mainfile(filepath=str(root/(name+'.blend')))
 for j in (limit or range(1,duration+1)):
  sc.frame_set(j);p=folder/('%04d.jpg'%j)
  if p.exists():continue
  t=time.time();sc.render.filepath=str(p);b.ops.render.render(write_still=True)
  print('SHOT',name,j,round(time.time()-t,3),flush=True)
if __name__=='__main__':
 duration=60
 receiver();camera((2.2,-5.4,.83),(-.68,-3.36,-.76),(0,0,.04),48,2.4,.41)
 shoot('Receiver',[1,20,40,60] if 'demo' in args else None)

