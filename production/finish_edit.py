import csv
from pathlib import Path
r=list(csv.reader(open('shots.csv',encoding='utf-8-sig')))
header=r.pop(0)
def shot(i,k,desc,gate=0,tr=0,rep=0):
 row=r[i];row[6:8]=k,desc;row[9:11]=gate,tr;row[15]=rep
 if row[12]!='note':row[12:14]='',''
def words(i,style='',msg=''):r[i][12:14]=style,msg
shot(15,'XF4','灯丝显影',0,1)
shot(68,'X6','铜盔负片',1,4)
shot(93,'C4','冰盖下的呼吸',4,1,1)
shot(105,'J3','倾倒的海螺')
shot(122,'X5','贝壳扫描',1,3)
shot(128,'J0','金缮耳廓')
shot(138,'X1','听骨扫描',0,3);words(138,'huge','bone')
shot(142,'J1','缝合的鱼骨')
shot(150,'P15','体扫描 · 孢子雨',2,0)
shot(161,'J2','昆虫光环')
shot(169,'B3','盐虾负片',1,8,1);words(169,'instrument','Artemia')
shot(180,'J4','石指与白蛾')
shot(195,'G3','雨中的指挥')
shot(200,'X17','空椅扫描',0,5)
shot(203,'G2','扇形穹顶')
shot(205,'G0','白袍合唱队')
shot(211,'G1','水下的圣衣')
shot(222,'G4','盐蚀的留声机')
shot(227,'G5','击钹')
shot(235,'F3','显影室',3,6,1)
shot(245,'H0','坝体开裂')
shot(264,'H1','悬空听筒')
shot(276,'H3','盐粒离开振膜')
shot(299,'H4','电弧')
shot(303,'H5','防护面罩')
shot(306,'X30','悬线',0,5)
shot(307,'H2','喷发')
shot(315,'J5','胸腔内的音叉')
shot(344,'XJ5','音叉扫描',4,2)
shot(349,'XG0','歌者扫描')
shot(357,'XH0','断裂扫描',0,6)
shot(366,'XJ0','金缮扫描',0,2)
shot(374,'XG3','雨的负片',2,4)
shot(382,'XH2','蒸汽云',0,6)
shot(402,'P14','螺旋藻',0,5)
shot(405,'P13','光管',0,1)
shot(409,'XE0','极光扫描',4,5)
for i in [5,6,45,81,104,174,228,232,253,279,301,330,342,352,371,387,407]:words(i)
for i,style,msg in [(5,'edge','HYDROPHONE'),(6,'label','Spool No. 1'),(45,'flash','fathoms'),(81,'flash','submerged'),(104,'edge','pressure'),(174,'label','Balaena'),(232,'edge','oscillator'),(279,'flash','overload'),(342,'flash','unbound'),(371,'huge','ash'),(407,'label','Radix')]: words(i,style,msg)
for i in [76,112,146,207,225,229,257,320,341,373,380]:
 r[i][11]=1
for i in [57,98,121,146,250,268,298,335,350,353]:
 r[i][9]=[0,4,1,5,1,2,5,3,0,4][[57,98,121,146,250,268,298,335,350,353].index(i)]
for i in [201,239,310,325,336,375]:
 r[i][9]={201:4,239:0,310:2,325:0,336:3,375:5}[i]
for i in [12,33,98,123,160,168,210,246,268,296,298,330,343,352,365,378,391]:
 if r[i][12] not in ['chapter','note','title']:r[i][11]=1
with open('shots.csv','w',encoding='utf-8-sig',newline='') as f:
 w=csv.writer(f);w.writerow(header);w.writerows(r)

