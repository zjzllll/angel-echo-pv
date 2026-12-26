import av,numpy as np, glob,cv2
from scipy.signal import find_peaks,correlate
from scipy.fft import rfft
f=glob.glob('../Silentroom*.mp3')[0]
a=np.concatenate([v.to_ndarray() for v in av.open(f).decode(audio=0)],axis=1).mean(0)
sr=44100
print(len(a)/sr)
w=2048
y=np.lib.stride_tricks.sliding_window_view(np.pad(a,w//2),w)[::147]
x=np.vstack([np.abs(rfft(b*np.hanning(w).astype('f'),axis=1,workers=4))[:,:680] for b in np.array_split(y,40)])
env=np.array([np.log(1+np.linalg.norm(x[:,l:h],axis=1)) for l,h in [(1,5),(5,14),(14,95),(95,680)]])
def norm(m):return (m/np.percentile(m,99,axis=-1,keepdims=True)).clip(0,1.2)
e=norm(env**2)
l=np.log1p(x*2)
s=norm(np.maximum(0,l[3:]-l[:-3]).mean(1))
s=np.pad(s,(3,0))
np.save('env',np.vstack((e,s)))
for st in range(0,299,20):
 z=s[st*300:(st+20)*300]
 r=correlate(z-z.mean(),z-z.mean())[len(z)-1:][:800]
 p=find_peaks(r,distance=10)[0];p=p[p>40];p=p[np.argsort(-r[p])[:5]]
 print(st,p, np.round(18000/p,1), np.round(r[p]/r[0],2))
for st in range(0,298,5):
 sl=slice(st*300,(st+5)*300)
 z=s[sl]
 p=find_peaks(z,distance=30,prominence=.16)[0];p=sorted(p[np.argsort(-z[p])[:6]])
 print('%03d'%st,*['|'+'#'*int(v*18)+'.'*(18-int(v*18)) for v in np.vstack((e,s))[:,sl].mean(1)],' '.join('%.3f'%(st+i/300) for i in p))
if not glob.glob('ref.npz'):raise SystemExit(0)
r=np.load('ref.npz');m=r['im'];t=r['t']
d=np.mean(cv2.absdiff(m[1:].reshape(-1,160,3),m[:-1].reshape(-1,160,3)).reshape(-1,68,160,3),axis=(1,2,3))
p=find_peaks(d,prominence=10,distance=2)[0]+1
for i in range(0,120,10):
 ts=t[p[(t[p]>=i)&(t[p]<i+10)]]
 print(i,len(ts),np.round(ts[:10],2))
