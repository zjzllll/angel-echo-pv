from pathlib import Path
import sys,os,csv,time,subprocess
project=Path(__file__).resolve().parent
source=project.parent/'production'
sys.path.insert(0,str(source))
os.chdir(source)
from render import gl,ctx,shader,run,buf,get,uniform,dust,vao,tex,plate,env,ff,cv2,np
ff=str(Path(ff).resolve())
salt,brine=shader('salt.frag'),shader('brine.frag')
os.chdir(project)
lake=shader('lake.frag')
post=shader('silver.frag')
rows=list(csv.reader(open('shots.csv',encoding='utf-8-sig')))[1:]
preview='test' in sys.argv
res=(960,432) if preview else (1920,864)
scene=buf(res);out=buf(res);prev=buf(res);prev.clear()
def get_tex(key):
 os.chdir(source)
 try:return tex(plate(key))
 finally:os.chdir(project)
collection='A0 A1 A2 A3 A4 A5 B0 B1 B2 B3 B4 B5 C0 C1 C2 C3 C4 C5 D0 D1 D2 D3 D4 D5 E0 E1 E2 E3 E4 E5 F0 F1 F2 F3 F4 F5 G0 G1 G2 G3 G4 G5 J0 J1 J2 J3 J4 J5 H0 H1 H2 H3 H4 H5'.split()
def make(i):
 r=rows[i];lo,hi=map(int,r[:2]);key=r[6];m=key[0];frame=int(r[17]);gate,tr,mos=map(int,r[9:12]);ch=int(r[5]);style=r[12];seed=float(r[14]);repeat=int(r[15]);mode=['','atlas','wet','lith','flash','flare','logo','detail'].index(r[18]);base=int(r[16])
 curve='匀速 缓入 缓出 双缓'.split().index(r[8])
 pl=m not in 'SVLPXZ@';img=get_tex(key) if pl else get_tex(key[1:]) if m=='X' else None
 mix=get_tex(collection[(base*7+i*3)%len(collection)]) if mode in (2,3,4) else None
 amp=1.08
 if m in 'PX':amp=1.48
 if key in ['S1','S4']:amp=1.34
 if m=='@':amp={'Probe':1.03,'Nave':.96,'Seraph':.95,'Ear':.94,'Transport':1.15,'Causeway':.91}[key[1:]]
 if m=='L':amp=1.26
 if mode==7:amp*=.88
 if style=='chapter':amp*=.44
 if style=='note':amp*=.82
 if mode==6:amp*=.7
 if style=='stamp' and tr==4:amp*=.76
 if m=='Z':amp=0
 def render(fr):
  global out,prev
  t=fr/30;v=(fr-lo)/max(hi-lo-1,1)
  u=[v,v*v,1-(1-v)**3,v*v*(3.-2.*v)][curve]
  bass,_,_,high,hit=map(float,env[:,min(fr*10,env.shape[1]-1)])
  kw=dict(res=res,t=t,u=u,seed=seed,bass=bass,hit=hit,high=high)
  source=None
  if m in 'SVL':run(dict(S=salt,V=brine,L=lake)[m],scene,kind=int(key[1:]),**kw)
  elif m=='@':
   source=tex(cv2.cvtColor(cv2.imread(str(Path('cycles')/key[1:]/('%04d.jpg'%(frame+fr-lo)))),cv2.COLOR_BGR2RGB))
  elif m in 'XP':
   scene.use();scene.clear();ctx.enable(gl.BLEND)
   if img:img.use(0)
   else:prev.color_attachments[0].use(0)
   uniform(dust,kind=16 if m=='X' else int(key[1:]),specimen=0,scale=res[0]/1920,**kw)
   vao.render(mode=gl.POINTS,vertices=740000 if m=='X' else 410000)
   ctx.disable(gl.BLEND)
  elif m=='Z':scene.clear()
  if pl:img.use(0)
  elif source:source.use(0)
  else:
   a=scene.color_attachments[0];a.build_mipmaps();a.repeat_x=a.repeat_y=False;a.use(0)
  prev.color_attachments[0].use(1);prev.color_attachments[0].use(2)
  if mix:mix.use(3)
  else:prev.color_attachments[0].use(3)
  fade=1 if base<419 else max(0.,1-v*v) if base==419 else 0.
  strength=mos*min(1.,max(0.,1.38-(fr-lo)*.163))
  run(post,out,neg=0,old=2,letter=1,ghost=3,process=mode,chapter=ch,gate=gate,treatment=tr,plate=1+repeat if pl else 4 if source else 3 if m=='X' else 0,fade=fade,gain=amp,age=v,strength=strength,opacity=0.,**kw)
  out,prev=prev,out
  if source:source.release()
  return prev
 def done():
  if img:img.release()
  if mix:mix.release()
 return range(lo,hi),render,done
def sheet(indices,path,n=6,width=260):
 z=[]
 for i in indices:
  rg,fn,free=make(i)
  im=cv2.resize(get(fn(rg[len(rg)//2])),(width,int(width*.45)),interpolation=cv2.INTER_AREA)
  cv2.putText(im,str(i),(4,14),0,.39,(238,135,82),1,cv2.LINE_AA)
  z.append(im);free()
 while len(z)%n:z.append(z[-1]*0)
 cv2.imwrite(path,np.vstack([np.hstack(z[i:i+n]) for i in range(0,len(z),n)])[:,:,::-1])
def render():
 t0=time.time()
 cmd=[ff,'-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s','1920x864','-r','30','-i','pipe:','-an','-vf','scale=out_color_matrix=bt709,format=yuv422p10le','-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709','-c:v','prores','-profile:v','2','-threads','10','Clean.mov']
 p=subprocess.Popen(cmd,stdin=subprocess.PIPE)
 try:
  for i,r in enumerate(rows):
   rg,fn,free=make(i)
   for fr in rg:p.stdin.write(fn(fr).read(components=3,alignment=1))
   free()
   if i%10==0:print(i,fr,round((fr+1)/(time.time()-t0),1),flush=True)
 finally:p.stdin.close();status=p.wait()
 assert status==0
 print('Finished',time.time()-t0)
if __name__=='__main__':
 if preview:
  sheet(range(60),'proof1.jpg',6,232);sheet(range(63,len(rows),6),'proof2.jpg',7,216)
 else:render()

