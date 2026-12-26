# -*- coding: utf-8 -*-
"""Parallel resumable small-clip downloader (pre-checked transcode/original sizes) -> .npy memmaps."""
import os, json, re, time, urllib.request, urllib.parse
from concurrent.futures import ThreadPoolExecutor, as_completed
from urllib.parse import quote, unquote
import numpy as np, cv2, subprocess, imageio_ffmpeg

from pathlib import Path
PROJ = str(Path(__file__).resolve().parents[1])
RAW = os.path.join(PROJ,"assets","footage_raw")
OUT = os.path.join(PROJ,"assets","motion_clips")
os.makedirs(RAW,exist_ok=True); os.makedirs(OUT,exist_ok=True)
FF = imageio_ffmpeg.get_ffmpeg_exe()
UA = {"User-Agent": "AngelEchoReliquaryBot/0.1 (local creative film study; contact: https://github.com/zjzllll/angel-echo-pv)"}

def api_post_titles(titles):
    data=urllib.parse.urlencode({"action":"query","titles":"|".join(titles),"prop":"imageinfo",
                                 "iiprop":"url|size|extmetadata","format":"json"}).encode()
    for k in range(4):
        try:
            r=urllib.request.Request("https://commons.wikimedia.org/w/api.php",data=data,headers={**UA,"Content-Type":"application/x-www-form-urlencoded"})
            return json.loads(urllib.request.urlopen(r,timeout=50).read().decode())
        except Exception as e:
            time.sleep(10*(k+1))
    return {}

def clean(s): return re.sub(r"<[^>]+>","",str(s or "")).strip()

CAT_GROUPS = [
    ("jellyfish", "IV", ["Category:Videos at Monterey Bay Aquarium"], 12),
    ("ink", "IV", ["Category:Ink in water"], 2),
    ("fungus_time", "VIII", ["Category:Time-lapse videos of fungi"], 4),
    ("clouds_time", "V", ["Category:Time-lapse videos of clouds"], 3),
    ("lightning", "IX", ["Category:Videos of lightning"], 2),
    ("pendulum", "X", ["Category:Videos of pendulums"], 2),
    ("telescope", "V", ["Category:Videos of telescopes"], 2),
    ("coral", "IV", ["Category:Videos of corals"], 2),
    ("water_drop", "I", ["Category:Videos of water droplets"], 3),
    ("flame", "VII", ["Category:Videos of candles"], 2),
]

EXACT = [
    ("File:Chrysaora achlyos swimming downwards in tank.gk.webm","jellyfish","IV"),
    ("File:Brown jellyfish - Tokyosealifepark - 2019 1 8.webm","jellyfish","IV"),
    ("File:Pacific sea nettle jellyfish (Chrysaora fuscescens).webm","jellyfish","IV"),
    ("File:Flock of starlings (Sturnus vulgaris).webm","murmuration","IX"),
    ("File:Common Starlings flying away from a Marsh Harrier.webm","murmuration","IX"),
    ("File:Real swarm behaviour in PSO.ogv","murmuration","IX"),
    ("File:Time Lapse - Aurora Borealis close to Berlin on Oktober 01, 2025.webm","aurora","V"),
    ("File:Aurora borealis timelapse.webm","aurora","V"),
    ("File:Aurora borealis from Slovenia on 2024 October 6-7 - Polarni sij iz Slovenije 20241006.webm","aurora","V"),
    ("File:Ferrofluid in Simulated Microgravity.webm","ferrofluid","VI"),
]

candidates=[]; seen_titles=set()

for tag,ch,cats,lim in CAT_GROUPS:
    got=[]
    for cat in cats:
        d=None
        u="https://commons.wikimedia.org/w/api.php?"+urllib.parse.urlencode({"action":"query","list":"categorymembers","cmtitle":cat,"cmtype":"file","cmlimit":60,"format":"json"})
        try:
            d=json.loads(urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=30).read().decode())
        except Exception as e:
            print("cat fail",cat,e,flush=True); continue
        ts=[x["title"] for x in d.get("query",{}).get("categorymembers",[]) if x["title"].lower().endswith((".webm",".ogv",".mpg",".mp4"))]
        for k in range(0,len(ts),20):
            m=api_post_titles(ts[k:k+20]); time.sleep(1.5)
            pmap={p.get("title"):p for p in m.get("query",{}).get("pages",{}).values()}
            for t in ts[k:k+20]:
                if t in seen_titles: continue
                p=pmap.get(t)
                if not p: continue
                ii=(p.get("imageinfo") or [{}])[0]; em=ii.get("extmetadata",{})
                w=int(ii.get("width") or 0); h=int(ii.get("height") or 0)
                dur=float(ii.get("duration") or 0); sz=int(ii.get("size") or 0)
                if w<640 or h<360 or dur<4 or dur>160: continue
                lic=clean(em.get("LicenseShortName",{}).get("value",""))
                ll=lic.lower()
                if "nc" in ll or "nd" in ll or "fair use" in ll: continue
                rec={"kind":"video","tag":tag,"chapter":ch,"title":t,"url":ii.get("url"),"page":ii.get("descriptionurl",""),
                     "width":w,"height":h,"duration":dur,"size":sz,"license":lic,"artist":clean(em.get("Artist",{}).get("value",""))[:160],
                     "license_url":em.get("LicenseUrl",{}).get("value",""),"source":"Wikimedia Commons"}
                candidates.append(rec); seen_titles.add(t); got.append(rec)
                if len(got)>=lim: break
            if len(got)>=lim: break
        if len(got)>=lim: break
    print("cat group",tag,len(got),flush=True)
    time.sleep(1.2)

m=api_post_titles([x[0] for x in EXACT])
pmap={p.get("title"):p for p in m.get("query",{}).get("pages",{}).values()}
ex_map={x[0]:x for x in EXACT}
for t,tag,ch in EXACT:
    if t in seen_titles: continue
    p=pmap.get(t)
    if not p: continue
    ii=(p.get("imageinfo") or [{}])[0]; em=ii.get("extmetadata",{})
    candidates.append({"kind":"video","tag":tag,"chapter":ch,"title":t,"url":ii.get("url"),"page":ii.get("descriptionurl",""),
                     "width":int(ii.get("width") or 0),"height":int(ii.get("height") or 0),"duration":float(ii.get("duration") or 0),
                     "size":int(ii.get("size") or 0),"license":clean(em.get("LicenseShortName",{}).get("value","")),
                     "artist":clean(em.get("Artist",{}).get("value",""))[:160],"license_url":em.get("LicenseUrl",{}).get("value",""),"source":"Wikimedia Commons"})
    seen_titles.add(t)

json.dump(candidates,open(os.path.join(RAW,"motion_candidates_v3.json"),"w",encoding="utf-8"),indent=2,ensure_ascii=False)
print("Total candidate video files:",len(candidates),flush=True)

def head_ok(url):
    u=url.replace("http://","https://")
    if " " in u: u=urllib.parse.quote(u,safe=":/?=&%+,;~")
    try:
        r=urllib.request.urlopen(urllib.request.Request(u,headers=UA,method="HEAD"),timeout=15)
        cl=int(r.headers.get("Content-Length") or 0)
        return r.status==200 and cl>5000 and cl<=32_000_000, cl
    except Exception:
        return False, 0

def choose_url(it):
    orig=it["url"].split("?")[0]
    opts=[]
    if it["source"]=="Wikimedia Commons":
        parts=orig.split("/")
        try:
            idx=parts.index("commons")
            h1,h2=parts[idx+1],parts[idx+2]
            fu=unquote("/".join(parts[idx+3:]))
            enc=quote(fu)
            base="/".join(parts[:idx+1])+f"/transcoded/{h1}/{h2}/{enc}/{enc}"
            opts=[base+".720p.vp9.webm",base+".480p.vp9.webm",base+".360p.webm"]
        except Exception: pass
    for o in opts:
        ok,cl=head_ok(o)
        if ok: return o,cl
    sz=int(it.get("size") or 0)
    if sz>0 and sz<=24_000_000:
        ok,cl=head_ok(orig)
        if ok: return orig,cl
    return None,0

def download_stream(url,dest,max_bytes=34_000_000):
    u=url.replace("http://","https://")
    if " " in u: u=urllib.parse.quote(u,safe=":/?=&%+,;~")
    try:
        with urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=60) as r, open(dest+".part","wb") as f:
            n=0
            while True:
                b=r.read(1024*256)
                if not b: break
                n+=len(b)
                if n>max_bytes: raise RuntimeError("stream over cap")
                f.write(b)
        os.replace(dest+".part",dest)
        return True
    except Exception as e:
        print("dl err",os.path.basename(dest),str(e)[:100],flush=True)
        try: os.remove(dest+".part")
        except: pass
        return False

def convert_window(raw_path, out_npy, st0, sl):
    W,H=768,432; nb=W*H*3
    of=int(round(sl*24))
    cmd=[FF,"-hide_banner","-loglevel","error","-threads","2","-ss",f"{st0:.2f}","-i",raw_path,"-t",f"{sl:.3f}","-an",
         "-vf",f"fps=24,scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H}","-f","rawvideo","-pix_fmt","rgb24","-"]
    pr=subprocess.Popen(cmd,stdout=subprocess.PIPE)
    buf=bytearray()
    while len(buf)<of*nb:
        b=pr.stdout.read(min(4*1024*1024, of*nb-len(buf)))
        if not b: break
        buf.extend(b)
    pr.stdout.close(); pr.wait()
    gn=len(buf)//nb
    if gn<30: return 0
    arr=np.frombuffer(buf[:gn*nb],np.uint8).reshape(gn,H,W,3).copy()
    mm=np.lib.format.open_memmap(out_npy,mode="w+",dtype=np.uint8,shape=arr.shape); mm[:]=arr; mm.flush(); del mm,arr
    return gn

def process_item(idx_it):
    idx,it=idx_it
    u,cl=choose_url(it)
    if not u:
        return []
    ext=".webm" if ".webm" in u.lower() else (".ogv" if ".ogv" in u.lower() else ".mp4")
    raw=os.path.join(RAW,f"cand_{idx:03d}"+ext)
    if not (os.path.exists(raw) and os.path.getsize(raw)>30000):
        if not download_stream(u,raw): return []
    cap=cv2.VideoCapture(raw); fps=cap.get(cv2.CAP_PROP_FPS) or 25; nf=int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0); cap.release()
    dur=(nf/fps) if fps>0.5 and nf>10 else float(it.get("duration") or 6)
    dur=min(max(dur,3.0),120.0)
    sl=min(9.0,max(3.0,dur-0.5))
    wins=[(max(0.2,dur*0.10),sl)] if dur<16.5 else [(max(0.5,dur*0.12),sl),(max(1.0,dur*0.62),sl)]
    recs=[]
    for wi,(st0,ln) in enumerate(wins):
        sid=f"{it['tag']}_{idx:03d}{chr(97+wi)}"
        npy=os.path.join(OUT,sid+".npy")
        gn=0
        if not os.path.exists(npy):
            gn=convert_window(raw,npy,st0,ln)
        else:
            gn=int(np.load(npy,mmap_mode="r").shape[0])
        if gn>=30:
            r=dict(it); r.update({"id":sid,"npy_path":npy,"local_frames":gn,"w":768,"h":432,"source_start":round(st0,2)})
            recs.append(r)
    print(f"VID OK [{idx}] {it['tag']} dl={cl//1000000}MB clips={len(recs)} {it['title'][:45]}",flush=True)
    return recs

all_new=[]
with ThreadPoolExecutor(max_workers=4) as ex:
    futs=[ex.submit(process_item,(i,it)) for i,it in enumerate(candidates)]
    for f in as_completed(futs):
        try: all_new.extend(f.result())
        except Exception as e: print("worker exception",e,flush=True)

# Also salvage already-downloaded complete raw files from previous script
salvage_tags=[("ink", "IV"), ("fungus_time","VIII"), ("fungus_time","VIII"), ("fungus_time","VIII"), ("clouds_time","V"), ("clouds_time","V"), ("clouds_time","V"), ("lightning","IX"), ("lightning","IX")]
old_raw=sorted(glob for glob in __import__('glob').glob(os.path.join(RAW,"v00[0-8]_*")) if not glob.endswith(".part"))
for oi,rp in enumerate(old_raw):
    cap=cv2.VideoCapture(rp); fps=cap.get(cv2.CAP_PROP_FPS) or 25; nf=int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0); cap.release()
    if nf<48: continue
    dur=nf/fps
    sl=min(9.0,max(3.0,dur-0.5))
    tag,ch=salvage_tags[min(oi,len(salvage_tags)-1)]
    for wi,st0 in enumerate(([max(0.5,dur*0.15),max(1,dur*0.6)] if dur>=18 else [max(0.2,dur*0.1)])):
        sid=f"salv_{tag}_{oi}{chr(97+wi)}"
        npy=os.path.join(OUT,sid+".npy")
        if not os.path.exists(npy):
            gn=convert_window(rp,npy,st0,min(sl,max(2.5,dur-st0-0.2)))
        else: gn=int(np.load(npy,mmap_mode="r").shape[0])
        if gn>=30:
            all_new.append({"kind":"video","tag":tag,"chapter":ch,"title":os.path.basename(rp),"url":"https://commons.wikimedia.org/","page":"https://commons.wikimedia.org/","width":1280,"height":720,"license":"CC (Commons file)","artist":"see Commons","source":"Wikimedia Commons","id":sid,"npy_path":npy,"local_frames":gn,"w":768,"h":432,"source_start":round(st0,2)})

# Merge into unified motion_manifest.json (deduplicate by id)
mp=os.path.join(OUT,"motion_manifest.json")
prev=json.load(open(mp,encoding="utf-8")) if os.path.exists(mp) else []
merged={r["id"]:r for r in prev}
for r in all_new: merged[r["id"]]=r
json.dump(list(merged.values()),open(mp,"w",encoding="utf-8"),indent=2,ensure_ascii=False)

# Merge credits
cp=os.path.join(PROJ,"assets","ASSET_CREDITS.json")
credits=json.load(open(cp,encoding="utf-8")) if os.path.exists(cp) else []
have={(c.get("id")) for c in credits}
for r in list(merged.values()):
    if r["id"] not in have:
        credits.append({k:r.get(k) for k in ("id","title","artist","license","license_url","page","source")})
json.dump(credits,open(cp,"w",encoding="utf-8"),indent=2,ensure_ascii=False)
print("MOTION FETCH COMPLETE: total unique motion clips",len(merged),flush=True)
