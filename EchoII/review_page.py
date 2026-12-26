from pathlib import Path
import csv,json
names='''1 听骨图
2 水母侧影
3 柳珊瑚
4 石盐
5 鹦鹉螺
6 潜水盔
8 骨翼
9 鱼群
10 封存的飞蛾
11 鲸骨
12 风琴
13 浑仪
15 湖上测站
16 接收天线
17 空椅
18 悬舟
19 坝底
20 峡谷
22 手与螺
23 监听者
24 分流
25 石廊
26 烟柱
27 浮标
28 石泪
29 搁浅
30 垂降
31 漩涡
32 风场
33 交换台
35 圣杯
37 无面者
38 圣物匣
39 白翼
40 玫瑰窗
41 裂面
42 手抄本
44 六角冰晶
45 鳐鱼
46 蕨芽
47 鱼卵
48 膜翅
49 飞絮
50 头骨
51 水母
52 百合
53 种子
54 新芽
55 针晶'''
lookup=dict(l.split() for l in names.splitlines())
rows=list(csv.reader(open('shots.csv',encoding='utf-8-sig')))
for r in rows[1:]:
 k=r[6]
 if k.startswith('X') and k[1:] in lookup:r[7]='点云 · '+lookup[k[1:]]
 if k in lookup:r[7]=lookup[k]
with open('shots.csv','w',newline='',encoding='utf-8-sig') as f:csv.writer(f).writerows(rows)
s=Path('index.py').read_text('utf8')
s=s.replace('<section><video','''<div id="tools"><button id="back">← 前一镜</button><button id="next">后一镜 →</button><button id="solo">只看 Blender 镜头</button><span id="technical"></span></div>
<section><video poster="Angel%20Echo%20II.jpg"''')
s=s.replace('</style>','''#tools{display:flex;gap:4px;flex-wrap:wrap;align-items:center;padding-bottom:12px}#tools button{border:1px solid #373b3b;padding:7px 13px;font-size:13px}#technical{margin-left:auto;color:#b2aba0;font:14px Consolas}aside button{min-height:82px}aside span{margin-bottom:17px!important}aside button[hidden]{display:none}
</style>''')
s=s.replace("let last=-1,hover=false;","let last=-1,hover=false,solo=false;")
s=s.replace("if(i!==last){", """if(i!==last){
const is3d=shots[i][6].startsWith('@');document.getElementById('technical').textContent=(is3d?'Blender Cycles  /  '+shots[i][6].slice(1)+'.blend  /  '+shots[i][17]+' f':'')+'   '+String(i).padStart(3,'0')+' · '+shots[i][6];""")
s=s.replace('if(!hover)list.scrollTop','if(!hover&&!controls[i].hidden)list.scrollTop')
s=s.replace('v.onplay=','''function step(dir){let j=last+dir;while(j>=0&&j<shots.length&&controls[j].hidden)j+=dir;if(j>=0&&j<shots.length){v.pause();v.currentTime=(Number(shots[j][0])+.1)/30;update()}}
document.getElementById('back').onclick=()=>step(-1);
document.getElementById('next').onclick=()=>step(1);
document.getElementById('solo').onclick=ev=>{
 solo=!solo;controls.forEach((b,i)=>b.hidden=solo&&!shots[i][6].startsWith('@'));ev.target.classList.toggle('on',solo);ev.target.textContent=solo?'列出全部 479 镜':'只看 Blender 镜头';
 if(solo&&!shots[last][6].startsWith('@')){let pick=shots.findIndex((r,i)=>i>last&&r[6].startsWith('@'));controls[pick<0?6:pick].click()}else list.scrollTop=controls[last].offsetTop-list.offsetTop
};
v.onplay=''')
s=s.replace('只看 Blender 镜头','筛选 62 个 Blender 镜头').replace('点击频带图、章节或分镜跳转。','点击频带图、章节或分镜跳转。筛选后可用前后镜按钮逐一定位，播放仍保持全片顺序。')
s=s.replace("+'   '+String(i)","+'   '+String(i)")
exec(compile(s,'index.py','exec'))

