import csv,sys,cv2,numpy as np,av,os
from pathlib import Path
from scipy.spatial.distance import cdist
cards=list(csv.reader(open('shots.csv',encoding='utf-8-sig')))[1:]
def audit(f,first=0,last=479):
 movie=av.open(f)
 print(movie.duration,[(s.type,s.frames,float(s.time_base*s.duration),s.start_time) for s in movie.streams])
 stream=movie.streams.video[0];stream.thread_type='AUTO'
 offset=int(cards[first][0])
 key={(int(r[0])+int(r[1]))//2-offset:i for i,r in enumerate(cards) if first<=i<last}
 sm=[];ts=[];frames=[];diff=[]
 for i,v in enumerate(movie.decode(video=0)):
  ts.append(v.time)
  if i in key:
   a=cv2.resize(v.to_ndarray(format='bgr24'),(180,81),interpolation=cv2.INTER_AREA)
   sm.append(a)
  y=v.to_ndarray(format='yuv420p')[:864:24,::24]
  if i>0:diff.append(cv2.absdiff(y,prev).mean())
  prev=y.copy()
 print('frames',i+1,'expected',int(cards[last-1][1])-offset,'max clock error',max(abs(np.array(ts)-np.arange(i+1)/30)))
 print('cuts',len(sm),'still pairs',sum(d<.4 for d in diff))
 print('dark shots',[(i+first,int(a.mean())) for i,a in enumerate(sm) if a.mean()<8])
 def board(f,x):
  while len(x)%8:x.append(x[-1]*0)
  cv2.imwrite(f,np.vstack([np.hstack(x[i:i+8]) for i in range(0,len(x),8)]))
 x=np.stack([cv2.resize(a,(32,15),interpolation=3).flatten() for a in sm])
 d=cdist(x,x,'correlation');d[np.tril_indices_from(d)]=10
 print('similarity:',[(i+first,j+first,round(1-d[i,j],3)) for i,j in zip(*np.where(d<.07))][:25])
 for i,a in enumerate(sm):cv2.putText(a,str(i+first),(4,13),0,.37,(60,130,240),1,cv2.LINE_AA)
 for k in range(0,len(sm),80):board('review/cut%03d.jpg'%(k+first),sm[k:k+80])
if __name__=='__main__':audit(sys.argv[1] if len(sys.argv)>1 else '../Angel Echo II.mp4',*map(int,sys.argv[2:]))
