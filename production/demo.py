import sys,time
sys.path.insert(0,'deps')
import moderngl as gl, numpy as np,cv2
from PIL import Image
ctx=gl.create_standalone_context(require=430)
vert="""#version 430
void main(){gl_Position=vec4((gl_VertexID==1?3.:-1.),(gl_VertexID==2?3.:-1.),0.,1.);}"""
def shader(name):
 p=ctx.program(vertex_shader=vert,fragment_shader=open(name,encoding='utf-8-sig').read())
 return p,ctx.vertex_array(p,[])
def run(pair,dst,**kw):
 p,v=pair
 for k,x in kw.items():
  if k in p:p[k].value=x
 dst.use();v.render(vertices=3)
def get(f):return np.frombuffer(f.read(components=3),np.uint8).reshape(f.height,f.width,3)
def buf(wh):return ctx.framebuffer(ctx.texture(wh,3))
if __name__=='__main__':
 s=shader('salt.frag')
 f=buf((800,360))
 z=[]
 for k in range(5):
  for j in range(2):
   run(s,f,res=f.size,seed=4.1+j*3.8,u=.3+.2*j,t=1.,bass=.7,hit=.5,kind=k)
   z.append(get(f))
 cv2.imwrite('caves.jpg',np.vstack([np.hstack(z[i:i+2]) for i in range(0,10,2)])[:,:,::-1])
 print('done')
