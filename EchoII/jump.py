import av,cv2,numpy as np
v=av.open('../Angel Echo II.mp4');stream=v.streams.video[0]
z=[]
for ix,ch in enumerate(v.chapters()):
 t0=float(ch['start']*ch['time_base'])
 assert round(30*t0)==[0,1212,2424,3637,4849,7275][ix]
 v.seek(int(t0/stream.time_base),stream=stream)
 t1=t0+(.94 if ix==0 else .27)
 frame=next(f for f in v.decode(video=0) if f.time>=t1)
 print(ix,ch['metadata']['title'],t0,frame.time);assert abs(frame.time-t1)<.04
 z.append(cv2.resize(frame.to_ndarray(format='bgr24'),(600,270),interpolation=cv2.INTER_AREA))
cv2.imwrite('review/chapters.jpg',np.vstack([np.hstack(z[i:i+2]) for i in range(0,6,2)]))
