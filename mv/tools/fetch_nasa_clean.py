# -*- coding: utf-8 -*-
import json, urllib.request, urllib.parse, time, os, subprocess, numpy as np, cv2, imageio_ffmpeg
from pathlib import Path
PROJ = str(Path(__file__).resolve().parents[1])
OUT=os.path.join(PROJ,'assets','motion_clips'); RAW=os.path.join(PROJ,'assets','footage_raw')
os.makedirs(OUT,exist_ok=True); os.makedirs(RAW,exist_ok=True)
FF=imageio_ffmpeg.get_ffmpeg_exe()
UA={'User-Agent':'AngelEchoReliquary/1.0 (local film study)'}
def safe_url(u):
    p=urllib.parse.urlsplit(u.replace('http://','https://'))
    path=urllib.parse.quote(urllib.parse.unquote(p.path),safe='/%')
    q=p.query # already urlencoded, preserve + and %
    return urllib.parse.urlunsplit(('https',p.netloc,path,q,''))
def getj(u):
    su=safe_url(u)
    for k in range(3):
        try: return json.loads(urllib.request.urlopen(urllib.request.Request(su,headers=UA),timeout=40).read().decode())
        except Exception as e:
            print('NASA getj err',str(e)[:120],su[:110],flush=True); time.sleep(2)
    return None
qs=[('nasa_sun','V','solar',['solar','corona','sun','flare']),('nasa_aurora','V','aurora',['aurora']),('nasa_eclipse','V','eclipse',['eclipse']),('nasa_nebula','IX','nebula',['nebula']),('nasa_moon','V','moon',['moon']),('nasa_water','IV','water sphere',['water']),('nasa_lightning','IX','lightning',['lightning'])]
recs=[]; n=0
for tag,ch,q,kws in qs:
    d=getj('https://images-api.nasa.gov/search?'+urllib.parse.urlencode({'q':q,'media_type':'video','page_size':40}))
    if not d: continue
    cnt=0
    for it in d.get('collection',{}).get('items',[]):
        if cnt>=2: break
        dat=(it.get('data') or [{}])[0]; title=str(dat.get('title',''))
        if not any(k in (title+' '+str(dat.get('description',''))[:300]).lower() for k in kws): continue
        if any(b in title.lower() for b in ['this week @nasa','press','lecture','briefing','interview','episode','documentary']): continue
        aj=getj(it.get('href',''))
        if not aj: continue
        mp4s=[x for x in aj if isinstance(x,str) and x.lower().endswith('.mp4')]
        pref=[x for x in mp4s if '~medium.mp4' in x] or [x for x in mp4s if '~small.mp4' in x] or [x for x in mp4s if '~large.mp4' in x] or mp4s
        if not pref: continue
        u=safe_url(pref[0])
        sid=f'{tag}_{n:03d}'; n+=1
        raw=os.path.join(RAW,sid+'.mp4')
        if not (os.path.exists(raw) and os.path.getsize(raw)>50000):
            try:
                with urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=90) as resp, open(raw,'wb') as f:
                    nb=0
                    while True:
                        b=resp.read(1024*512)
                        if not b: break
                        nb+=len(b)
                        if nb>90_000_000: raise RuntimeError('over 90MB')
                        f.write(b)
            except Exception as e: print('dl err',sid,e); continue
        cap=cv2.VideoCapture(raw); fps=cap.get(cv2.CAP_PROP_FPS) or 25; nf=int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 240); cap.release()
        dur=min(25.0,max(3.0,nf/fps if fps>0 and nf>0 else 8.0))
        sl=min(8.0,max(2.5,dur-0.4)); st0=max(0.0,dur*0.2) if dur>10 else 0.0
        npy=os.path.join(OUT,sid+'a.npy')
        of=int(round(sl*24)); bsz=768*432*3
        cmd=[FF,'-hide_banner','-loglevel','error','-ss',f'{st0:.2f}','-i',raw,'-t',f'{sl:.3f}','-an','-vf','fps=24,scale=768:432:force_original_aspect_ratio=increase,crop=768:432','-f','rawvideo','-pix_fmt','rgb24','-']
        pr=subprocess.Popen(cmd,stdout=subprocess.PIPE)
        buf=bytearray()
        while len(buf)<of*bsz:
            b=pr.stdout.read(4*1024*1024)
            if not b: break
            buf.extend(b)
        pr.stdout.close(); pr.wait()
        gn=len(buf)//bsz
        if gn>=36:
            arr=np.frombuffer(buf[:gn*bsz],np.uint8).reshape(gn,432,768,3).copy()
            mm=np.lib.format.open_memmap(npy,mode='w+',dtype=np.uint8,shape=arr.shape); mm[:]=arr; mm.flush(); del mm,arr
            recs.append({'id':sid+'a','tag':tag,'chapter':ch,'title':title,'nasa_id':dat.get('nasa_id',''),'url':u,'page':u,'artist':str(dat.get('secondary_creator','NASA')),'license':'Public Domain (NASA)','license_url':'https://www.nasa.gov/nasa-brand-center/images-and-media/','source':'NASA Image and Video Library','npy_path':npy,'local_frames':gn,'w':768,'h':432,'duration':round(sl,3)})
            cnt+=1; print('NASA OK',recs[-1]['id'],title[:55],gn,flush=True)
mp=os.path.join(OUT,'nasa_manifest.json')
json.dump(recs,open(mp,'w',encoding='utf-8'),indent=2,ensure_ascii=False)
print('NASA total',len(recs),flush=True)
