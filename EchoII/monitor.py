from pathlib import Path
import av,sys,mmap,struct,cv2,numpy as np
src=sys.argv[1] if len(sys.argv)>1 else 'Composite.mov'
with open(src,'rb') as f:
 m=mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ)
 codec=av.CodecContext.create('prores','r')
 i=0;pos=0;z=[]
 keys=[39,117,197,601,624,792,1219,1672,2434,2682,3237,3655,3845,3989,4211,4856,5671,6142,6404,6844,7137,7287,7570,7801,8356,8502,8651,8804]
 while pos<len(m):
  k=m.find(b'icpf',pos)
  if k<4:break
  size=int.from_bytes(m[k-4:k],'big')
  if size<400 or size>7000000:pos=k+4;continue
  if k+size-4>len(m):break
  if i in keys:
   frame=codec.decode(av.Packet(m[k-4:k+size-4]))[0]
   pic=cv2.resize(frame.to_ndarray(format='bgr24'),(448,202),interpolation=3)
   z.append(pic)
  i+=1;pos=k+size-4
 print('ProRes',i,'/ 8976')
 if z:
  while len(z)%3:z.append(z[-1]*0)
  cv2.imwrite('review/composite.jpg',np.vstack([np.hstack(z[i:i+3]) for i in range(0,len(z),3)]))

