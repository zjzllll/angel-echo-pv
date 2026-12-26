from pathlib import Path
import csv,json,math,random,numpy as np
from collections import Counter
base=Path('../production')
src=list(csv.reader(open(base/'shots.csv',encoding='utf-8-sig')))
headers=src.pop(0)+['底稿镜号','源帧','合成']
env=np.load(base/'env.npy')
models={'Probe':'铅垂水听器','Ear':'耳蜗骨架','Nave':'盐宫与管风琴','Transport':'磁带机','Causeway':'沉没的栈道','Seraph':'六翼机械圣物'}
model={}
for k in models:
 for i,name,f,n in csv.reader(open(k+'.csv')):
  model[int(i)]=(name,int(f))
lake={19:6,28:1,39:0,55:2,69:0,74:3,77:1,82:4,94:6,106:2,112:3,118:5,129:4,132:0,139:2,151:5,159:1,170:0,185:3,196:1,209:5,221:4,230:0,242:1,250:4,257:3,270:2,274:5,286:0,304:4,310:3,320:1,331:5,341:2,369:5,380:3,389:2,393:1,412:6,418:0}
types=['湖面','振纹','浮游细胞','铁磁球','液态圣环','汞池','盐丘']
edits={1:('chapter','Sounding'),53:('chapter','Immersion'),120:('chapter','Incubation'),191:('chapter','The Choir'),239:('chapter','Rupture'),385:('chapter','Afterimage'),23:('title','ANGEL ECHO'),420:('end','Silentroom')}
notes={2:'For sixty years the lake lay dry.',32:'At thirty fathoms we heard rain.',88:'Something was breathing in the stone.',109:'We found the first pair of wings.',145:'Every chamber held a smaller sea.',195:'No one was singing.',198:'The sound came from below the salt.',226:'On the seventh day, the tape ran backwards.',264:'The line went dead.',349:'All the mouths opened at once.',399:'We brought back no specimens.',416:'I took off the headphones.',417:'The mountains kept singing.'}
for i,msg in notes.items():edits[i]=('note',msg)
lex={3:'Salina',5:'Receiver',7:'seismograph',12:'return',17:'Plate negative',30:'pressure',36:'the shaft',41:'reel B',48:'witness',56:'a bell',61:'drift',66:'fault',73:'no air',79:'umbilicus',90:'egg',96:'below',100:'vibration',105:'brine',113:'a gill',119:'incubate',125:'spiral',128:'the ear',134:'flight',140:'a spine',149:'larva',154:'relic',161:'specimen',169:'Artemia',174:'Balaena',180:'touch',186:'canal',194:'ligature',202:'unison',208:'organ',217:'procession',220:'listening',231:'orbit',237:'quarantine',245:'breach',253:'ash',258:'tension',266:'rising',276:'overload',284:'erase',293:'spool',300:'escape',307:'release',315:'fork',324:'temple',334:'iris',343:'mask',350:'herald',359:'awake',370:'flight',379:'aftershock',389:'cell',397:'pollen',404:'lily',408:'halite'}
for i,msg in lex.items():edits[i]=('stamp',msg)
# Slip the cut within each free pair onto a local positive spectral flux peak.
rng=random.Random(491)
split=[7,14,27,37,48,51,60,66,72,88,91,104,110,115,127,135,140,145,152,156,160,172,175,181,189,204,211,214,216,226,232,241,244,252,254,261,267,270,275,279,285,288,295,301,309,316,322,329,332,335,342,345,351,356,363,369,375,379,387,392,400,405]
shots=[]
for i,row in enumerate(src):
 row=row[:]+[i,0,'']
 a,b=map(int,row[:2]);ch=int(row[5]);key=row[6]
 row[12],row[13]=edits.get(i,('',''))
 row[14]=round(float(row[14])*1.533+9.8,5)
 if i in model:
  name,start=model[i];row[6]='@'+name;row[7]=models[name];row[17]=start
  row[9:12]=[0,0,0];row[15]=0
  if i in (38,97,147,184,193,231,260,298,327,348,376):row[9]=[1,2,4,3,1,3,4,2,3,2,4][(38,97,147,184,193,231,260,298,327,348,376).index(i)]
  if i in (35,62,95,137,193,215,234,260,293,302,318,330,348,364,372,376):row[10]=[1,1,8,1,5,1,2,2,8,3,2,5,6,8,6,3][(35,62,95,137,193,215,234,260,293,302,318,330,348,364,372,376).index(i)]
  if i in (38,54,125,166,193,240,298,364,414):row[11]=1
 elif i in lake:
  k=lake[i];row[6]='L'+str(k);row[7]=types[k]
  row[9:11]=[0,0] if i in (19,28,55,69,74,82,106,170,196,418) else [rng.choice([0,1,2,3,4]),rng.choice([0,5,6,1] if ch!=4 else [2,3,6,0])]
  if i==418:row[14]=12.2
 elif key=='Z':row[9:12]=[0,0,0]
 elif key[0] in 'PSVX':
  if i%3==1 or i in (11,105,206):row[18]='wet'
  if ch==4 and i%3==0:row[18]='lith'
  if i in (203,205,226):row[18]=''
 else:
  if i in [3,9,13,17,30,36,43,49,61,67,79,83,88,99,102,109,115,124,134,142,143,145,154,161,169,174,176,182,194,202,211,220,228,235,253,265,273,280,289,296,308,317,326,346,352,363,377,386,390,395,399,401,406,408]:row[18]='atlas';row[9:11]=[0,0]
  elif ch==4 and i%3:row[18]='wet'
 if i in (143,169,176,182):row[18]="lith";row[9]=[3,2,4,1][(143,169,176,182).index(i)]
 if row[12]=='chapter':row[9:12]=[0,0,0];row[18]=''
 if i in (23,24,25):row[18]='logo'
 if i in (4,13,44,56,67,109,154,191,195,205,217,245,307,355,385,413,416,417):row[11]=0
 if i in (29,55,73,83,106,119,130,157,163,196,214,248,258,265,279,288,301,310,321,334,342,357,365,373,381,394):row[11]=1
 if i in (1,2,4,8,31,32,53,93,105,120,128,160,180,191,192,195,198,201,203,205,206,222,226,239,246,264,303,307,343,352,385,413,416,417):row[15]=0
 if i in (45,76,121,137,193,229,318,376):row[18]='detail'
 if i in (21,35,54,125,166,207,240,330,355,414):row[18]='flare'
 shots.append(row)
 if i in split and i not in model and b-a>=13:
  # A three-to-six frame memory of another plate, ending at the next cut.
  candidates=np.arange(b-6,b-2)
  pos=int(max(candidates,key=lambda t:np.max(env[-1,t*10-3:t*10+5])))
  v=row[:];row[1]=pos
  ref=src[(i*13+2)%384]
  if ref[6]=='Z':ref=src[117]
  v[0:3]=[pos,b,round(pos/30,4)];v[6:8]=ref[6:8];v[9:14]=[rng.choice([0,1,2,4]),rng.choice([1,2,3,5,8]),0,'','']
  v[14]=rng.random()*123+23;v[18]='flash';shots.append(v)
for i in range(1,len(shots)):
 prev,row=shots[i-1:i+1]
 if any(k[6][0] in 'Z@' or k[12] in ('title','chapter') or k[18] in ('flash','logo') for k in (prev,row)):continue
 a=int(row[0]);m=int(prev[0]);z=int(row[1])
 if min(a-m,z-a)<12 or int(row[4])==0:continue
 cand=range(max(a-5,m+7),min(a+6,z-7))
 def likelihood(x):
  return env[-1,x*10-3:x*10+5].max()+.24*env[3,x*10]+.19*env[0,x*10]-.019*abs(x-a)
 best=max(cand,key=likelihood)
 prev[1]=row[0]=best;row[2]=round(best/30,4)
for j,k in enumerate(shots):
 k[0]=int(k[0]);k[1]=int(k[1]);k[2]=round(k[0]/30,5)
 assert k[0]<(k[1]) and (not j or k[0]==shots[j-1][1])
with open('shots.csv','w',newline='',encoding='utf-8-sig') as f:
 w=csv.writer(f);w.writerow(headers);w.writerows(shots)
print(len(shots),Counter(v[6][0] for v in shots),Counter(v[18] for v in shots))
Path('cuts.js').write_text('var shots='+json.dumps([[r[0],r[1],int(r[5]),r[6],r[12],r[13],r[16],r[18]] for r in shots])+';',encoding='utf8')


