from pathlib import Path
import csv,json,numpy as np
rows=list(csv.reader(open('shots.csv',encoding='utf-8-sig')))[1:]
data=np.load('../production/env.npy')
levels=np.array([b.mean(1) for b in np.array_split(data[[0,2,3,-1]],1080,axis=1)])
html="""<!doctype html><html lang="zh"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Angel Echo • 场记</title>
<style>
*{box-sizing:border-box}body{background:#0a0c0d;color:#e4dfd3;margin:0;font:14px 'Microsoft YaHei',sans-serif}main{max-width:1350px;margin:auto;padding:2vw}header,nav,footer{display:flex;align-items:baseline;justify-content:space-between;flex-wrap:wrap}h1{font:italic 44px Garamond,serif;margin:0 0 18px}small,code,time{font:13px Consolas;color:#a1aba8;letter-spacing:.04em}em{color:#fb6941;font-style:normal}video{width:100%;max-height:58vh;background:black;display:block}section{display:grid;grid-template-columns:3fr 1fr;gap:18px}aside{height:min(58vh,41vw);overflow:auto;scrollbar-color:#423e3a transparent}button{cursor:pointer;color:inherit;background:transparent;border:0;text-align:left;font:inherit}aside button{width:100%;padding:12px 10px;border-bottom:1px solid #252c2e;display:block;line-height:1.6}button:hover{background:#1b2120}button.on{background:#28201c;color:#fc9a70}button.on time{color:#f66}aside code{display:block;font-size:11px}nav button{flex:1;padding:13px 8px;white-space:nowrap;border-top:1px solid #303533}nav time{display:block;margin-top:5px}canvas{width:100%;height:90px;cursor:crosshair;margin:12px 0}footer{padding:16px 0;border-top:1px solid #303533;line-height:1.9}p{color:#a1aba8;font-size:13px} @media(max-width:760px){section{display:block}aside{height:180px}nav button{flex-basis:33%}}
</style><main><header><h1>Angel Echo II</h1><small>SILENTROOM &nbsp; / &nbsp; <em>六章</em> &nbsp; · &nbsp; 479 镜 &nbsp; · &nbsp; 30 FPS</small></header>
<section><video controls preload="metadata" src="Angel%20Echo%20II.mp4"></video><aside></aside></section>
<canvas width="2160" height="180"></canvas><nav></nav><footer><div id="now"></div><code>低频 <em>■</em>　中频 <span style="color:#61a89c">■</span>　高频 ■　瞬态 |</code></footer>
<p>点击频带图、章节或分镜跳转。编号从 000 开始。片中有快速闪切和高反差画面。</p></main>
<script>
const shots=ROWS,levels=LEVELS,v=document.querySelector('video'),list=document.querySelector('aside'),cv=document.querySelector('canvas'),ctx=cv.getContext('2d'),nav=document.querySelector('nav'),controls=[],chapters=[];
let last=-1,hover=false;
const label=t=>Math.floor(t/60)+':'+(t%60).toFixed(2).padStart(5,'0');
function pick(parent,t,s){let b=document.createElement('button');b.innerHTML=s;b.onclick=()=>{v.currentTime=t;update()};parent.append(b);return b}
shots.forEach(([a,b,t,bar,j,ch,k,desc,curve,gate,print,mos,type,msg],i)=>{
controls.push(pick(list,a/30,'<span style="display:block;float:left;width:90px;height:40px;margin:2px 10px 8px 0;background:url(EchoII/review/cut'+String(80*Math.floor(i/80)).padStart(3,'0')+'.jpg) -'+(i%8*90)+'px -'+(Math.floor((i%80)/8)*40.5)+'px / 720px auto"></span><time>'+String(i).padStart(3,'0')+'　'+label(a/30)+'</time><br>'+desc+'<code>'+curve+'  /  '+(b-a)+'f'+(mos==='1'?'　残影':'')+' '+msg+'</code>'));
if(!chapters[ch])chapters[ch]=pick(nav,a/30,['Ⅰ　测深','Ⅱ　潜入','Ⅲ　孵化','Ⅳ　合唱','Ⅴ　决口','Ⅵ　余像'][ch]+'<time>'+label(a/30)+'</time>')});
list.onmouseenter=()=>hover=true;list.onmouseleave=()=>hover=false;
function update(){let t=v.currentTime,i=Math.max(0,shots.findLastIndex(r=>r[0]<=t*30+.001));
if(i!==last){if(last>=0)controls[last].className='';last=i;controls[i].className='on';if(!hover)list.scrollTop=controls[i].offsetTop-list.offsetTop-list.clientHeight*.35;
chapters.forEach((b,j)=>b.className=j==shots[i][5]?'on':'')}
document.querySelector('#now').innerText=label(t)+'　/　'+shots[i][7]+'　·　'+shots[i][8]+'　·　'+(shots[i][1]-shots[i][0])+' 帧';
ctx.clearRect(0,0,2160,180);
levels.forEach(([l,m,h,f],j)=>{let y=175;[l,m,h].forEach((z,k)=>{ctx.fillStyle=['#b74a2f','#477970','#cbc8b9'][k];y-=z*49;ctx.fillRect(j*2,y,2,z*49)});ctx.fillStyle='#e4dfd3';ctx.fillRect(j*2,48-45*f,1,3)});
ctx.fillStyle='#ff643d';ctx.fillRect(t/299.2*2160,0,4,180)}
cv.onclick=e=>{v.currentTime=e.offsetX/cv.clientWidth*299.2;update()};let anim;
function playhead(){update();if(!v.paused)anim=requestAnimationFrame(playhead)}
v.onplay=()=>{cancelAnimationFrame(anim);playhead()};v.ontimeupdate=update;v.onseeked=update;update()
</script></html>"""
Path('../场记 II.html').write_text(html.replace('ROWS',json.dumps(rows,ensure_ascii=False)).replace('LEVELS',json.dumps(levels.round(3).tolist())),encoding='utf8')

