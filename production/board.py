from typeset import chapter
import numpy as np,csv,math,random
from pathlib import Path
from collections import Counter
rng=random.Random(517)
env=np.load('env.npy');fps=30
bars=[l.split() for l in Path('edit.txt').read_text('utf-8-sig').splitlines() if l.strip() and not l.startswith('#')]
print(len(bars),sum(map(len,bars)))
def snap(x):
 i=int(x*300)
 if i<=0:return 0
 z=env[-1,i-7:i+8]
 return (i+np.argmax(z)-8)/300 if z.max()>.35 else x
def grid(i):return i*60/95/4-.028
def offsets(b,num):
 if b==0:return [0,3]
 if num==1:return [0]
 if num==2 and (b<4 or 48<=b<56 or b>=96):return [0,8]
 if b==7:return [0,3,6,13]
 if b==15:return [0,3,6,11]
 if b==95:return [0,3,6,8,10,12,14]
 best=-100
 for _ in range(36):
  seq=[0]+sorted(rng.sample(range(2,16),num-1))
  if np.diff(seq+[16]).min()<2:continue
  w=0
  for pos in seq[1:]:
   i=round(grid(16*b+pos)*300)
   w+=env[-1,i-7:i+8].max()+.23*(pos%4==0)+.12*(pos in (3,6,11,14))+rng.random()*.39
  w-=np.std(np.diff(seq+[16]))*.3
  if w>best:best=w;sel=seq
 return sel if best>-100 else list(np.arange(num)*16//num)
cards={0:'A LAKE WITHOUT WATER',16:'THE LOWERING OF THE BELL',32:'ANATOMY OF A VOICE',48:'THE SALT REMEMBERS',64:'A RUPTURE IN THE VAULT',96:'THE RETURN OF LIGHT'}
notes={2:'The lake had been dry for sixty years.',11:'At thirty fathoms we heard rain.',26:'It was breathing through the stone.',40:'Each chamber held a smaller sea.',52:'No one in the boat was singing.',61:'The tape ran backwards.',74:'The needle left the paper.',89:'All the mouths opened at once.',103:'We brought back no specimens.',111:'I took off the headphones.',112:'The mountains kept singing.'}
words=['plumb|wire|depth|negative|dry lake|bore|contact|receiver|a trace|drift|field recording|halite|return',
'brine|descent|the bell|hollow|depth|suspended|pressure|below|cold light|silt|air pocket|absence|blind',
'cochlea|spiral|hatch|lumen|gill|a valve|chamber|one cell|artery|ear|bone|membrane|larva',
'choir|vessel|the knot|unison|resonance|hymn|witness|relic|breath|reply|throat|psalm',
'overflow|rupture|release|crust|vibration|open|breach|tremor|fault|exhale|veil|chorus|lift|the flood|collapse|dust|ash|mercy|ascending|a voice|remnant',
'drifting|a seed|daylight|wind|pollen|sediment|dawn|husk|wings|root|air|silence']
seqs=['匀速','缓入','缓出','双缓']
def name(k):
 if k=='Z':return '暗场'
 if k[0]=='S':return ['棱柱井','盐峡','孢状岩','回廊','晶核'][int(k[1:])]
 if k[0]=='P':return '体扫描 · '+'线缆 钟罩 放射虫 旋壳 扇鳃 骨翼 丝束 潮汐 孔雀羽 胚珠 神经丛 脊椎 圣环 管风琴 螺旋藻 孢子雨'.split()[int(k[1:])]
 if k[0]=='V':return '光学 · '+'地层 极光 声纹 涟漪 峰线 烟迹 细胞 波节点'.split()[int(k[1:])]
 if k[0]=='X':return '激光切层 '+name(scan[int(k[1:])-1])
 if k.isnumeric():return Path('archive.txt').read_text('utf-8-sig').splitlines()[int(k)].split(',')[0][:58]
 return {'A':'勘测员 水听器 井架 探孔 耳机 录音机','B':'螺壳 卵 鳃 盐虾 盐晶 硅藻','C':'洞口 深井 缆线 盐宫 潜水员 铜钟','D':'无首天使 双手 礼拜堂 绳结 螺旋队列 壁画','E':'极光 喇叭 云翼 耳机遗物 麦芒 余晖','F':'记录笔 磁流体 录音带 显影 灯丝 研究员'}[k[0]].split()[int(k[1])]
scan='F4 A2 A1 4 A0 C5 6 9 C1 C2 12 10 1 B2 B4 5 B1 3 B3 B5 8 B0 17 D2 D4 C3 13 F5 19 D0 25 27 16 F1 F0 A5 C0 30 28 31 33 23 26 35 36 37 38 40 41 39 D1 46 48 E0'.split()
rows=[];count=Counter();used=set()
for b,keys in enumerate(bars):
 ch=int(np.searchsorted([16,32,48,64,96],b,side='right'))
 for j,(k,x) in enumerate(zip(keys,offsets(b,len(keys)))):
  n=len(rows);sec=snap(grid(b*16+x));frame=round(sec*fps)
  if b>115:continue
  typ=k[0];rep=count[k];count[k]+=1
  style='';msg=''
  if (b in cards and j==(1 if b==0 else 0)):style='chapter';msg=cards[b]
  elif (b==8 and j<3):style='title'
  elif b in notes and j==0:style='note';msg=notes[b]
  elif b==115:style='end'
  elif k!='Z' and rng.random()<.4:
   style=rng.choice(['instrument','edge','flash','label','edge','huge'])
   msg=rng.choice(words[ch].split('|'))
  g=rng.choice([0,0,0,0,1,2,3,4,5,6] if b<96 else [0,0,0,1,4])
  tr=rng.choice([[0,0,0,5,8],[1,0,1,0,8,6,7],[0,1,3,4,6,7,8,9],[0,0,5,1,6],[0,2,3,5,6,7,8,9],[0,0,0,5]][ch])
  if typ in 'PSVX':tr=rng.choice([[0,1,5],[0,1,3],[0,1,3,5,6],[0,5,1],[0,2,3,5,6],[0,1,5]][ch])
  if typ not in 'PSVX' and not rep:g=0 if rng.random()<.8 else g;tr=0 if rng.random()<.7 else tr
  if b>=108 or style in ('chapter','note','title','end') or k=='Z':g=tr=0
  elif rep and typ not in 'PSVX':g=rng.choice([1,2,3,5,6]);tr=rng.choice([1,3,4,6,7,8])
  if typ in 'PSV' and b<108:
   while (k,g,tr) in used:g=rng.choice([0,0,1,2,3,4,5]);tr=rng.choice([0,1,2,3,5,6])
  used.add((k,g,tr))
  if typ=='X':k='X'+scan[int(k[1:])-1]
  if b>=108 and style not in ['note','end']:style=msg=''
  if style in ['edge','label','instrument','flash','huge']:
   if any(v[11]==msg for v in rows[-9:]):style=msg=''
   if len(rows)>1 and rows[-1][10] and rows[-2][10]:style=msg=''
  if b==8 and j<3:style='title'
  if b==114:tr=5
  curve=0 if typ in 'S' or b>=108 else rng.choice([0,1,2,3])
  mos=int(0<b<96 and k!='Z' and not style and rng.random()<(.26 if ch in (2,4) else .11))
  rows.append([frame,b,j,ch,k,name(keys[j]),seqs[curve],g,tr,mos,style,msg,round(rng.uniform(2,290),5),int(rep>0)])
with open('shots.csv','w',encoding='utf-8-sig',newline='') as f:
 w=csv.writer(f);w.writerow('入帧 出帧 秒 小节 镜 章 素材 内容 运镜 画幅 印相 残留 字版 字幕 seed 再摄'.split())
 for i,row in enumerate(rows):w.writerow([row[0],rows[i+1][0] if i<len(rows)-1 else 8976,round(row[0]/fps,4)]+row[1:])
print(len(rows),Counter((r[4][0] if r[4][0] in 'PSVX' else 'plate') for r in rows))


