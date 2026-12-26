from demo import *
from typeset import letters
from pathlib import Path
def plate(key):
 if key.isnumeric():return Image.open('plates/%03d.png'%int(key)).convert('RGB')
 f=Image.open(key[0]+'.png')
 y=[0,330,672,1024] if key[0] in 'BJ' else [0,341,682,1024]
 i=int(key[1]);x=i%2*768;j=i//2
 return f.crop((x+5,y[j]+6,x+763,y[j+1]-6)).convert('RGB')
def tex(arr):
 if isinstance(arr,Image.Image):arr=np.array(arr)
 b=ctx.texture(arr.shape[1::-1],arr.shape[2],arr.tobytes());b.build_mipmaps()
 b.repeat_x=b.repeat_y=False
 return b
if __name__=='__main__':
 f=buf((960,432));post=shader('print.frag');black=buf(f.size);black.clear()
 z=[]
 for i,(key,style,msg,gate,tr) in enumerate([('A0','chapter','A lake without water',0,0),('A4','title','',0,0),('B3','instrument','Artemia',1,1),('C2','label','The cord',2,6)]):
  a=tex(plate(key));b=tex(letters(13,0,style,msg));a.use(0);b.use(1);black.color_attachments[0].use(2)
  run(post,f,res=f.size,neg=0,letter=1,old=2,seed=7.,t=5.,u=.45,fade=1.,age=.5,gain=.5 if i<2 else 1.1,opacity=1.,plate=1,treatment=tr,gate=gate)
  z.append(get(f))
 cv2.imwrite('proof.jpg',np.vstack(z)[:,:,::-1])

