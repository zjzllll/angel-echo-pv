from plates_io import *
import csv,subprocess,glob,os,random,math
from scipy.ndimage import gaussian_filter1d,maximum_filter1d
ff=glob.glob('deps/imageio_ffmpeg/binaries/*.exe')[0]
rows=list(csv.reader(open('shots.csv',encoding='utf-8-sig')))[1:]
env=np.load('env.npy')
env[0]=gaussian_filter1d(env[0],9)
env[-1]=gaussian_filter1d(maximum_filter1d(env[-1],11),4)
env[3]=gaussian_filter1d(env[3],4)
W,H=1920,864
preview='proof' in sys.argv
if preview:W,H=960,432
res=W,H
post=shader('print.frag')
salt=shader('salt.frag')
brine=shader('brine.frag')
dust=ctx.program(vertex_shader=open('dust.vert',encoding='utf-8-sig').read(),fragment_shader="""#version 430
in vec3 tint;out vec4 c;
void main(){vec2 q=gl_PointCoord-.5;c=vec4(tint*max(0.,1.-3.4*dot(q,q)),1.);}""")
vao=ctx.vertex_array(dust,[])
ctx.enable(gl.PROGRAM_POINT_SIZE)
ctx.blend_func=gl.ONE,gl.ONE
scene=buf(res)
out,prev=buf(res),buf(res);prev.clear()
def uniform(p,**kw):
 for k,v in kw.items():
  if k in p:p[k].value=v
def prepare(i):
 row=rows[i];lo,hi=map(int,row[:2]);b,j,ch=map(int,row[3:6]);key=row[6];curve='匀速 缓入 缓出 双缓'.split().index(row[8])
 gate,tr,mos=map(int,row[9:12]);style,msg=row[12:14];seed=float(row[14]);repeat=int(row[15])
 mode=key[0];pl=mode not in 'SVXPZ';src=key if pl else key[1:] if mode=='X' else None
 sheet=tex(plate(src)) if src else None
 typ=tex(letters(i,ch,style,msg)) if style else None
 amp=.46 if style in ['chapter','title'] else .68 if style=='note' else 1.04
 if mode in 'XP':amp*=1.46
 if mode=='S' and key in ['S1','S4']:amp*=1.32
 def render(fr):
  global out,prev
  tm=fr/30;age=(fr-lo)/max(hi-lo-1,1)
  v=[age,age**2,1-(1-age)**3,age*age*(3.-2.*age)][curve]
  bass,_,_,high,hit=map(float,env[:,min(fr*10,env.shape[1]-1)])
  common=dict(res=res,seed=seed,t=tm,bass=bass,hit=hit,high=high,u=v)
  if mode in 'SV':
   run(salt if mode=='S' else brine,scene,kind=int(key[1:]),**common)
  elif mode in 'XP':
   scene.use();scene.clear();ctx.enable(gl.BLEND)
   if sheet:sheet.use(0)
   else:prev.color_attachments[0].use(0)
   uniform(dust,kind=16 if mode=='X' else int(key[1:]),specimen=0,scale=W/1920,**common)
   vao.render(mode=gl.POINTS,vertices=740000 if mode=='X' else 410000)
   ctx.disable(gl.BLEND)
  elif mode=='Z':scene.clear()
  if pl:sheet.use(0)
  else:
   img=scene.color_attachments[0];img.build_mipmaps();img.repeat_x=img.repeat_y=False;img.use(0)
  if typ:typ.use(1)
  else:prev.color_attachments[0].use(1)
  prev.color_attachments[0].use(2)
  opacity=1 if style else 0
  if style=='end':opacity=max(0,min(1,(tm-290.5)*1.9,(296.75-tm)*.63))
  if style=='chapter':opacity=min(1.,(hi-fr)*.25)
  if style in ['huge','flash','edge','label','instrument']:opacity*=min(1.,max(0.,(lo+13-fr)*.46))
  if style=='note':opacity*=min(1.,.24*(hi-fr))
  if style=='title':opacity=1.
  fade=min(1.,max(0.,(298.6-tm)*.65))
  if b==114:fade=max(.03,1.-age**2)
  if b==115:fade*=min(1.,age*14.)
  strength=mos*min(1.,max(0.,1.4-(fr-lo)/6.))
  run(post,out,neg=0,letter=1,old=2,gate=gate,treatment=tr,plate=1+repeat if pl else (3 if mode=="X" else 0),fade=fade,gain=amp if mode!='Z' else 0.,age=age,strength=strength,opacity=opacity,**common)
  out,prev=prev,out
  return prev
 def release():
  if sheet:sheet.release()
  if typ:typ.release()
 return range(lo,hi),render,release
def proof(indices,path,n=5,width=320):
 z=[]
 for i in indices:
  try:frames,draw,done=prepare(i)
  except FileNotFoundError:continue
  data=get(draw(frames[len(frames)//3]))
  im=cv2.resize(data,(width,round(width*.45)),interpolation=3)
  cv2.putText(im,str(i),(6,16),0,.4,(200,105,63),1,cv2.LINE_AA)
  z.append(im);done()
 if not z:return
 while len(z)%n:z.append(z[-1]*0)
 cv2.imwrite(path,np.vstack([np.hstack(z[i:i+n]) for i in range(0,len(z),n)])[:,:,::-1])
def encode(first,last,name):
 start=time.time();Path('reels').mkdir(exist_ok=True)
 cmd=[ff,'-loglevel','error','-y','-f','rawvideo','-s',f'{W}x{H}','-pix_fmt','rgb24','-r','30','-i','pipe:','-an','-vf','scale=out_color_matrix=bt709,format=yuv420p','-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709','-c:v','h264_nvenc','-preset','p5','-rc','vbr','-cq','16','-b:v','0','-g','120','-movflags','+faststart',f'reels/{name}.mp4']
 p=subprocess.Popen(cmd,stdin=subprocess.PIPE)
 cnt=0
 try:
  for i in range(first,last):
   if i==385 and not Path('plates/055.png').exists():
    for attempt in range(90):
     if Path('plates/055.png').exists():break
     time.sleep(2)
   frames,draw,done=prepare(i)
   for fr in frames:
    f=draw(fr)
    p.stdin.write(f.read(components=3,alignment=1));cnt+=1
   done()
   if i%6==0:print(name,i,fr,round(cnt/(time.time()-start),2),'fps',flush=True)
 finally:p.stdin.close();status=p.wait()
 assert status==0
 print('complete',name,cnt,time.time()-start,flush=True)
if __name__=='__main__':
 if preview:
  keys=['P'+str(i) for i in range(16)]+['V'+str(i) for i in range(8)]+['S'+str(i) for i in range(5)]
  proof([next(i for i,r in enumerate(rows) if r[6]==k) for k in keys]+[i for i,r in enumerate(rows) if r[6][0]=='X'][:6],'worlds.jpg',5,284)
  proof(range(35),'open.jpg',5,284)
 else:encode(int(sys.argv[1]),int(sys.argv[2]),sys.argv[3])

