from pathlib import Path
import cv2,numpy as np,sys,csv
z=[]
for name in sys.argv[1:]:
 for i,sc,f,n in csv.reader(open(name+'.csv')):
  folder=Path('cycles')/sc
  p=folder/('%04d.jpg'%(int(f)+int(n)//2))
  if not p.exists():p=folder/('%04d.jpg'%int(f))
  if p.exists():
   im=cv2.resize(cv2.imread(str(p)),(388,175),interpolation=3)
   cv2.putText(im,str(i),(6,22),0,.6,(50,140,230),1,cv2.LINE_AA);z.append(im)
while len(z)%3:z.append(z[-1]*0)
cv2.imwrite('screen.jpg',np.vstack([np.hstack(z[i:i+3]) for i in range(0,len(z),3)]))
