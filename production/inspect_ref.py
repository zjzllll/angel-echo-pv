import av,glob,numpy as np,cv2,sys
sys.path.insert(0,'deps')
import moderngl
print(moderngl.create_standalone_context().info['GL_RENDERER'])
f=glob.glob('../video*mp4')[0]
c=av.open(f)
print([(s.duration*float(s.time_base),s.frames) for s in c.streams])
a=np.concatenate([v.to_ndarray() for v in c.decode(audio=0)],axis=1)
np.save('audio',a)
print(np.round(10*np.log10(np.mean(a[:,:139*48000].reshape(2,139,-1)**2,axis=(0,2))+1e-10)))
c=av.open(f)
im=[]; times=[]
for v in c.decode(video=0):
 im.append(cv2.resize(v.to_ndarray(format='bgr24'),(160,68),interpolation=3))
 times.append(v.time)
im=np.array(im)
np.savez('ref',im=im,t=times)
print(len(im),times[-1])
def grid(inds,n,path):
 cv2.imwrite(path,np.vstack([np.hstack(im[ix]) for ix in np.array(inds).reshape(-1,n)]))
grid(np.searchsorted(times,np.arange(140)),10,'ref.jpg')
