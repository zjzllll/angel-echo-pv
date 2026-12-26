from PIL import Image,ImageFont,ImageDraw
import numpy as np, math,random
from functools import lru_cache
W,H=1920,864
chapter=['The Sounding','Dry Baptism','A Living Alphabet','The Choir','The Breach','Afterimage']
roman='I II III IV V VI'.split()
@lru_cache(None)
def font(f,s):return ImageFont.truetype('C:/Windows/Fonts/'+f+'.ttf',s)
def letters(idx,ch,style,msg):
 m=Image.new('RGB',(W,H));d=ImageDraw.Draw(m)
 def tx(x,y,text,size=18,f='consola',red=0,space=0,anchor='mm'):
  col=(0,255,0) if red else (250,0,0)
  ft=font(f,size)
  if not space:d.text((x,y),text,font=ft,anchor=anchor,fill=col);return
  w=[ft.getlength(c)+space for c in text];x-=sum(w)/2
  for c,l in zip(text,w):
   d.text((x,y),c,font=ft,anchor='lm',fill=col);x+=l
 def ln(x,y,a,b,r=0):d.line((x,y,a,b),(0,240,0) if r else (190,0,0))
 def circle(x,y,r):d.ellipse((x-r,y-r,x+r,y+r),outline=(185,0,0))
 def compass(r,n):
  circle(960,432,r)
  for i in range(n):
   a=i*math.tau/n
   co,si=math.cos(a),math.sin(a)
   l=r+(24 if i%9==0 else 9 if i%3==0 else 4)
   ln(960+co*r,432+si*r,960+l*co,432+l*si,i%9==0)
 if style=='chapter':
  tx(960,273,'C H A P T E R    '+roman[ch],21,space=4)
  tx(960,425,chapter[ch],145,'GARAIT',space=-4)
  tx(960,567,msg.upper(),17,space=5)
  ln(941,524,979,524,1);ln(960,511,960,537,1)
 elif style=='title':
  tx(960,141,'S I L E N T R O O M',23,'GOTHIC',space=6)
  tx(956,419,'ANGEL  ECHO',250,'BOD_R',space=-10)
  tx(960,725,'A  S O U N D I N G   I N   S I X   P A R T S',16,space=2)
  for i in range(3):circle(960,426,271+i*5)
  ln(1046,382,1046,469,1);ln(1037,425,1055,425,1)
 elif style=='label':
  tx(960,745,msg,32,'GARAIT')
  tx(960,793,'PL.  %03d    /    SALINA    /    '%idx+roman[ch],14,space=2)
 elif style=='flash':
  tx(960,423,msg,96,'BOD_I',0,-2)
  tx(960,525,'( %03d )'%idx,19,'consola',1)
 elif style=='huge':
  tx(960,477,msg.upper(),min(535,int(2540/len(msg))),'BOD_R',0,-12)
 elif style=='instrument':
  compass(301,180)
  tx(290,435,'FIG.   %03d'%idx,19,space=2)
  tx(1630,435,msg.upper(),16,space=1)
  tx(960,96,'N',21,'GARA',1)
  for x in (568,1352):ln(x,412,x,452);ln(x-20,432,x+20,432)
 elif style=='edge':
  for x in [112,1808]:
   for y in (89,775):ln(x-12,y,x+12,y);ln(x,y-12,x,y+12)
  tx(153,93,'SALINA    /    '+roman[ch],17,anchor='lm')
  tx(1767,93,'%03d - A'%idx,17,anchor='rm')
  tx(1767,775,msg.upper(),18,anchor='rm')
  for j in range(27):ln(152+j*9,785,152+j*9,765 if j%5==0 else 777)
 elif style=='note':
  tx(960,420,msg,42,'GARAIT')
  tx(960,508,'—   FIELD NOTES,    '+roman[ch]+'   —',14,space=3)
 elif style=='end':
  tx(960,394,'Angel Echo',82,'GARAIT')
  tx(960,493,'S I L E N T R O O M',16,space=3)
 return np.array(m)[:,:,:2].copy()

