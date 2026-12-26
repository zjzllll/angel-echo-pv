import av,numpy as np,glob,csv,json
from scipy.signal import correlate
from collections import Counter
from pathlib import Path
def signal(file):
 c=av.open(file);stream=c.streams.audio[0];print(file,stream.codec_context.name,stream.frames,stream.rate,stream.duration*float(stream.time_base),stream.start_time)
 return np.concatenate([fr.to_ndarray() for fr in c.decode(audio=0)],axis=1)
f='../Angel Echo II.mp4'
src=signal(glob.glob('../Silentroom*.mp3')[0]);copy=signal(f)
print('sample shapes:',src.shape,copy.shape)
n=min(src.shape[1],copy.shape[1])
for i in (1,60,120,180,240,280):
 a=src[0,i*44100:i*44100+44099];b=copy[0,i*44100:i*44100+44099]
 print(i,'lag samples',np.argmax(correlate(a,b))-len(a)+1,'corr.',np.corrcoef(a,b)[0,1])
assert copy.shape[1]>=src.shape[1] and np.array_equal(src[:,:n],copy[:,:n])
print('sample-identical:',np.array_equal(src[:,:n],copy[:,:n]))
v=av.open(f);s=v.streams.video[0]; print(s,s.frames,s.average_rate,v.duration,v.metadata);print(v.chapters())
r=list(csv.reader(open('shots.csv',encoding='utf-8-sig')))[1:]
assert all(a[1]==b[0] for a,b in zip(r,r[1:]))
assert int(r[-1][1])==s.frames
print('cut lengths',Counter(int(t[1])-int(t[0]) for t in r))
print('full runs',len(r),sum(int(t[1])-int(t[0]) for t in r))

