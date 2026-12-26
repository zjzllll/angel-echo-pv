import bpy as b,os,sys,time
from pathlib import Path
from collections import defaultdict
root=Path(__file__).resolve().parent
name=Path(b.data.filepath).stem
sc=b.context.scene
cp=b.context.preferences.addons['cycles'].preferences
cp.compute_device_type='OPTIX'
for x in cp.get_devices_for_type('OPTIX'):x.use=x.type=='OPTIX'
b.context.view_layer.update()
dg=b.context.evaluated_depsgraph_get()
parts=defaultdict(list)
for o in list(sc.objects):
 if o.type not in ('MESH','CURVE'):continue
 p=o.parent
 while p and not p.animation_data:p=p.parent
 if p:parts[p].append(o)
for parent,obs in parts.items():
 iv=parent.matrix_world.inverted()
 new=[]
 for child in obs:
  mat=iv@child.matrix_world
  m=b.data.meshes.new_from_object(child.evaluated_get(dg),depsgraph=dg)
  m.transform(mat)
  ob=b.data.objects.new('Cast',m);sc.collection.objects.link(ob);new.append(ob)
 for child in obs:b.data.objects.remove(child,do_unlink=True)
 b.ops.object.select_all(action='DESELECT')
 for ob in new:ob.select_set(True)
 b.context.view_layer.objects.active=new[0]
 b.ops.object.join()
 new[0].parent=parent
b.context.view_layer.update()
for j in range(1,sc.frame_end+1):
 p=root/'cycles'/name/('%04d.jpg'%j)
 if p.exists():continue
 t=time.time();sc.frame_set(j);sc.render.filepath=str(p)
 b.ops.render.render(write_still=True)
 print('SHOT',name,j,round(time.time()-t,3),flush=True)

