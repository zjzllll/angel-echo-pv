import os,sys
sys.path.insert(0,str(__import__('pathlib').Path('../production').resolve()))
os.chdir('../production')
from demo import *
s=shader('../EchoII/lake.frag')
f=buf((500,225))
z=[]
for k in range(7):
 for seed in (12.2,15.8):
  run(s,f,res=f.size,seed=seed,t=19.29,bass=.74,high=.56,hit=.6,u=.37,kind=k)
  z.append(get(f))
cv2.imwrite('../EchoII/lake.jpg',np.vstack([np.hstack(z[i:i+2]) for i in range(0,len(z),2)])[:,:,::-1])
