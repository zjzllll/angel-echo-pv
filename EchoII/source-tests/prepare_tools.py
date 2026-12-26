from pathlib import Path
for name in ['audit','verify','index']:
 s=Path('../production/'+name+'.py').read_text('utf-8-sig')
 s=s.replace('../Angel Echo.mp4','../Angel Echo II.mp4').replace('last=421','last=479').replace("np.load('env.npy')","np.load('../production/env.npy')")
 s=s.replace("print('sample-identical:',","assert copy.shape[1]>=src.shape[1] and np.array_equal(src[:,:n],copy[:,:n])\nprint('sample-identical:',")
 s=s.replace('421 镜','479 镜').replace('Angel%20Echo.mp4','Angel%20Echo%20II.mp4').replace('场记.html','场记 II.html').replace('Angel Echo</h1>','Angel Echo II</h1>').replace('干洗礼','潜入').replace('活字','孵化')
 s=s.replace('v.ontimeupdate=update;',"""let anim;
function playhead(){update();if(!v.paused)anim=requestAnimationFrame(playhead)}
v.onplay=()=>{cancelAnimationFrame(anim);playhead()};v.ontimeupdate=update;""")
 s=s.replace('getContext(\'2d\')','getContext(\'2d\')')
 s=s.replace('path =', 'path =').replace("board('cut%","board('review/cut%")
 s=s.replace('document.querySelector(\'#now\').innerText','document.querySelector(\'#now\').innerText')
 s=s.replace("+' '+msg+","+' '+msg+")
 s=s.replace('controls.push(pick(list,a/30,\'<time>\'',"""controls.push(pick(list,a/30,'<span style="display:block;float:left;width:90px;height:40px;margin:2px 10px 8px 0;background:url(EchoII/review/cut'+String(80*Math.floor(i/80)).padStart(3,'0')+'.jpg) -'+(i%8*90)+'px -'+(Math.floor((i%80)/8)*40.5)+'px / 720px auto"></span><time>'""")
 Path(name+'.py').write_text(s,'utf8')
Path('review').mkdir(exist_ok=True)

