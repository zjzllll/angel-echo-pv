# -*- coding: utf-8 -*-
"""Fetch Commons category files (no full-text search) + NASA title-filtered video clips.
Creates resumable high-res JPEG stills and 768x432 24fps .npy memmap motion sources.
"""
import os, json, re, time, math, urllib.request, urllib.parse
import numpy as np
from PIL import Image, ImageOps
import imageio_ffmpeg
import subprocess

from pathlib import Path
PROJ = str(Path(__file__).resolve().parents[1])
STILL_DIR = os.path.join(PROJ, "assets", "archive_stills")
RAW_DIR = os.path.join(PROJ, "assets", "footage_raw")
CLIP_DIR = os.path.join(PROJ, "assets", "motion_clips")
for d in (STILL_DIR, RAW_DIR, CLIP_DIR): os.makedirs(d, exist_ok=True)
FF = imageio_ffmpeg.get_ffmpeg_exe()
UA = {"User-Agent": "AngelEchoReliquaryBot/0.1 (local creative film study; contact: https://github.com/zjzllll/angel-echo-pv)"}

def api_get(params, retries=4):
    u = "https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode(params)
    for k in range(retries):
        try:
            r = urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=40)
            return json.loads(r.read().decode("utf-8"))
        except Exception as e:
            code = getattr(e, "code", 0)
            wait = (20*(k+1) if code==429 else 4*(k+1))
            print(f"api_get retry ({code}) {e} wait {wait}s", flush=True)
            time.sleep(wait)
    return {}

def api_post_titles(titles):
    data = urllib.parse.urlencode({
        "action":"query", "titles":"|".join(titles), "prop":"imageinfo",
        "iiprop":"url|size|mime|extmetadata", "iiurlwidth":1920, "format":"json"
    }).encode()
    for k in range(4):
        try:
            req = urllib.request.Request("https://commons.wikimedia.org/w/api.php", data=data, headers={**UA,"Content-Type":"application/x-www-form-urlencoded"})
            return json.loads(urllib.request.urlopen(req, timeout=60).read().decode("utf-8"))
        except Exception as e:
            code = getattr(e,"code",0)
            time.sleep(20*(k+1) if code==429 else 5*(k+1))
    return {}

def clean(s): return re.sub(r"<[^>]+>","",str(s or "")).strip()
def ok_license(lic):
    s = lic.lower()
    if "nc" in s or "nd" in s or "fair use" in s: return False
    return any(x in s for x in ("public domain","cc0","cc by","pd-","attribution","pd-old"))

# (tag, chapter, candidate categories in priority order, how many keep, kind)
STILL_CATS = [
    ("haeckel_plates", "III", ["Category:Kunstformen der Natur"], 18, "still"),
    ("radiolaria_micro", "III", ["Category:Radiolaria", "Category:Diatoms"], 5, "still"),
    ("diatoms", "III", ["Category:Diatoms"], 4, "still"),
    ("foraminifera", "III", ["Category:Foraminifera"], 3, "still"),
    ("insect_wings", "III", ["Category:Insect wings", "Category:Dragonfly wings"], 4, "still"),
    ("moth_specimens", "III", ["Category:Moth specimens", "Category:Butterfly specimens", "Category:Entomological collections"], 4, "still"),
    ("butterfly_scales", "III", ["Category:Butterfly wing scales", "Category:Microscopic images of insects"], 3, "still"),
    ("cicada_chrysalis", "VIII", ["Category:Cicada exuviae", "Category:Butterfly pupae"], 4, "still"),
    ("davinci_machines", "III", ["Category:Flying machines by Leonardo da Vinci", "Category:Drawings of machines by Leonardo da Vinci", "Category:Leonardo da Vinci drawings"], 5, "still"),
    ("davinci_anatomy", "IX", ["Category:Anatomical drawings by Leonardo da Vinci"], 3, "still"),
    ("astrolabes", "X", ["Category:Astrolabes"], 4, "still"),
    ("orreries", "X", ["Category:Orreries"], 4, "still"),
    ("celestial_maps", "V", ["Category:Celestial maps", "Category:Uranometria"], 5, "still"),
    ("alchemical_diagrams", "VII", ["Category:Alchemical illustrations", "Category:Alchemy manuscripts"], 4, "still"),
    ("manuscript_pages", "VII", ["Category:Illuminated manuscripts"], 3, "still"),
    ("rose_windows", "II", ["Category:Rose windows"], 4, "still"),
    ("gothic_vaults", "VII", ["Category:Rib vaults", "Category:Gothic vaults"], 4, "still"),
    ("solar_eclipse_corona", "V", ["Category:Solar eclipse of 1919 May 29", "Category:Solar corona", "Category:Total solar eclipses"], 5, "still"),
    ("lunar_surface", "V", ["Category:Lunar Orbiter photographs", "Category:Surface of the Moon"], 4, "still"),
    ("ferrofluids", "VI", ["Category:Ferrofluids"], 5, "still"),
    ("lichtenberg", "VI", ["Category:Lichtenberg figures"], 3, "still"),
    ("nautilus_ammonite", "IV", ["Category:Nautilus shells", "Category:Ammonoidea"], 4, "still"),
    ("coral_skeleton", "IV", ["Category:Coral skeletons", "Category:Scleractinia"], 3, "still"),
    ("spore_prints", "VIII", ["Category:Spore prints"], 3, "still"),
    ("lichens", "VIII", ["Category:Lichens"], 3, "still"),
    ("physarum", "VIII", ["Category:Physarum polycephalum", "Category:Myxomycetes"], 3, "still"),
    ("mycelium", "VIII", ["Category:Mycelium"], 3, "still"),
    ("clockwork", "X", ["Category:Clockwork", "Category:Clock mechanisms"], 4, "still"),
    ("star_trails", "IX", ["Category:Star trails"], 3, "still"),
    ("salt_flats", "XII", ["Category:Salt flats"], 3, "still"),
    ("basalt_columns", "XIII", ["Category:Basalt columns"], 3, "still"),
    ("river_deltas", "IX", ["Category:River deltas"], 3, "still"),
    ("nebulae_hubble", "IX", ["Category:Images by the Hubble Space Telescope"], 5, "still"),
    ("amber_inclusions", "III", ["Category:Amber inclusions"], 3, "still"),
    ("pendulums", "X", ["Category:Pendulums"], 3, "still"),
]

VIDEO_CATS = [
    ("jellyfish_vid", "IV", ["Category:Videos of jellyfish", "Category:Videos of jellyfish in aquariums"], 3, "video"),
    ("ink_water_vid", "IV", ["Category:Ink in water", "Category:Videos of ink"], 3, "video"),
    ("fungus_timelapse", "VIII", ["Category:Time-lapse videos of fungi", "Category:Time-lapse videos of plants"], 3, "video"),
    ("murmuration_vid", "IX", ["Category:Videos of murmuration", "Category:Videos of starlings", "Category:Videos of birds in flight"], 3, "video"),
    ("storm_clouds_vid", "V", ["Category:Time-lapse videos of clouds", "Category:Videos of thunderstorms"], 3, "video"),
    ("lightning_vid", "IX", ["Category:Videos of lightning"], 2, "video"),
    ("aurora_vid", "V", ["Category:Videos of aurora borealis"], 2, "video"),
    ("lava_vid", "XIII", ["Category:Videos of lava flows", "Category:Videos of volcanoes"], 2, "video"),
    ("ferrofluid_vid", "VI", ["Category:Videos of ferrofluids", "Category:Ferrofluids"], 2, "video"),
    ("water_drop_vid", "I", ["Category:Videos of water droplets", "Category:Videos of water ripples", "Category:Videos of water"], 3, "video"),
    ("flame_vid", "VII", ["Category:Videos of flames", "Category:Videos of candles"], 2, "video"),
    ("pendulum_vid", "X", ["Category:Videos of pendulums", "Category:Pendulums"], 2, "video"),
    ("telescope_vid", "V", ["Category:Videos of telescopes", "Category:Videos of observatories"], 2, "video"),
    ("microorganism_vid", "III", ["Category:Microscopy videos", "Category:Videos of microorganisms"], 3, "video"),
    ("coral_vid", "IV", ["Category:Videos of corals", "Category:Videos of reefs"], 2, "video"),
]

EXTRA_VIDEO_FILES = [
    ("File:Jellyfish at Monterey Bay Aquarium 5 2017-11-21.webm", "jellyfish_vid", "IV"),
]

def get_cat_files(cats, kind, pool_need):
    exts_vid = (".webm",".ogv",".mpg",".mpeg",".mp4",".avi",".mov")
    for cat in cats:
        titles=[]
        cmcontinue=None
        for page in range(2):
            p = {"action":"query","list":"categorymembers","cmtitle":cat,"cmtype":"file","cmlimit":50,"format":"json"}
            if cmcontinue: p["cmcontinue"]=cmcontinue
            d = api_get(p)
            cms = d.get("query",{}).get("categorymembers",[])
            for c in cms:
                t=c.get("title","")
                low=t.lower()
                if kind=="still" and low.endswith((".jpg",".jpeg",".png",".tif",".tiff")): titles.append(t)
                if kind=="video" and low.endswith(exts_vid): titles.append(t)
            cmcontinue = d.get("continue",{}).get("cmcontinue")
            time.sleep(1.6)
            if not cmcontinue: break
        if len(titles)>=min(8,pool_need):
            return cat, titles[:max(pool_need*4, 25)]
    return (cats[0] if cats else ""), titles if 'titles' in locals() else []

still_items=[]; video_items=[]

for tag, ch, cats, keep, kind in STILL_CATS:
    cat, ts = get_cat_files(cats, "still", keep)
    found=[]
    for k in range(0, min(len(ts),40), 20):
        batch = ts[k:k+20]
        m = api_post_titles(batch)
        time.sleep(2.0)
        pages = m.get("query",{}).get("pages",{}).values()
        # preserve original batch order
        pmap = {p.get("title"):p for p in pages}
        for t in batch:
            p = pmap.get(t)
            if not p: continue
            ii=(p.get("imageinfo") or [{}])[0]
            em=ii.get("extmetadata",{})
            lic=clean(em.get("LicenseShortName",{}).get("value",""))
            w=int(ii.get("width") or 0); h=int(ii.get("height") or 0)
            if w<1200 or h<700 or w/h < 0.5 or w/h > 4.2: continue
            if not ok_license(lic): continue
            url=ii.get("thumburl") or ii.get("url")
            found.append({"kind":"still","tag":tag,"chapter":ch,"category":cat,"title":t,
                          "url":url,"orig_url":ii.get("url"),"page":ii.get("descriptionurl",""),
                          "width":w,"height":h,"license":lic,"license_url":em.get("LicenseUrl",{}).get("value",""),
                          "artist":clean(em.get("Artist",{}).get("value",""))[:180],"source":"Wikimedia Commons"})
            if len(found)>=keep: break
        if len(found)>=keep: break
    print(f"STILL {tag}: cat={cat} found={len(found)}", flush=True)
    still_items.extend(found)

for tag, ch, cats, keep, kind in VIDEO_CATS:
    cat, ts = get_cat_files(cats, "video", keep)
    found=[]
    for k in range(0, min(len(ts),30), 20):
        batch=ts[k:k+20]
        m=api_post_titles(batch); time.sleep(2.0)
        pmap={p.get("title"):p for p in m.get("query",{}).get("pages",{}).values()}
        for t in batch:
            p=pmap.get(t)
            if not p: continue
            ii=(p.get("imageinfo") or [{}])[0]
            em=ii.get("extmetadata",{})
            lic=clean(em.get("LicenseShortName",{}).get("value",""))
            w=int(ii.get("width") or 0); h=int(ii.get("height") or 0)
            dur=float(ii.get("duration") or 0); sz=int(ii.get("size") or 0)
            if w<1280 or h<680 or dur<4.0 or dur>80 or sz>130_000_000: continue
            if not ok_license(lic): continue
            found.append({"kind":"video","tag":tag,"chapter":ch,"category":cat,"title":t,
                          "url":ii.get("url"),"orig_url":ii.get("url"),"page":ii.get("descriptionurl",""),
                          "width":w,"height":h,"duration":dur,"size":sz,"license":lic,
                          "license_url":em.get("LicenseUrl",{}).get("value",""),
                          "artist":clean(em.get("Artist",{}).get("value",""))[:180],"source":"Wikimedia Commons"})
            if len(found)>=keep: break
        if len(found)>=keep: break
    print(f"VIDEO {tag}: cat={cat} found={len(found)} {[(round(x['duration']),round(x['size']/1e6),x['width']) for x in found]}", flush=True)
    video_items.extend(found)

# Add exact extra video files and metadata
for title, tag, ch in EXTRA_VIDEO_FILES:
    m=api_post_titles([title]); time.sleep(2.0)
    for p in m.get("query",{}).get("pages",{}).values():
        ii=(p.get("imageinfo") or [{}])[0]; em=ii.get("extmetadata",{})
        if ii.get("url"):
            video_items.append({"kind":"video","tag":tag,"chapter":ch,"category":"exact","title":title,
                "url":ii.get("url"),"orig_url":ii.get("url"),"page":ii.get("descriptionurl",""),
                "width":ii.get("width"),"height":ii.get("height"),"duration":float(ii.get("duration") or 0),
                "size":int(ii.get("size") or 0),"license":clean(em.get("LicenseShortName",{}).get("value","")),
                "license_url":"","artist":clean(em.get("Artist",{}).get("value",""))[:180],"source":"Wikimedia Commons"})

# NASA videos: search broad keywords and filter title/summary words for relevance
NASA_TARGETS = [
    ("nasa_sun_corona", "V", "solar corona", ["corona","coronal","sun ","solar"]),
    ("nasa_solar_flare", "V", "solar flare", ["flare","solar"]),
    ("nasa_aurora", "V", "aurora borealis", ["aurora"]),
    ("nasa_eclipse", "V", "total solar eclipse", ["eclipse"]),
    ("nasa_nebula", "IX", "nebula hubble", ["nebula"]),
    ("nasa_lightning", "IX", "lightning from space", ["lightning"]),
    ("nasa_jellyfish", "IV", "jellyfish space", ["jellyfish","medusa"]),
    ("nasa_water", "IV", "water droplet microgravity", ["water"]),
    ("nasa_starfield", "IX", "milky way stars", ["milky way","star"]),
]
nasa_items=[]
def get_nasa_json(url, timeout=30):
    try:
        u=urllib.parse.quote(url, safe=":/")
        return json.loads(urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=timeout).read().decode())
    except Exception as e:
        print("NASA get fail",url[:80],e,flush=True); return None

for tag,ch,q,kws in NASA_TARGETS:
    d=get_nasa_json("https://images-api.nasa.gov/search?"+urllib.parse.urlencode({"q":q,"media_type":"video","page_size":40}))
    if not d: continue
    picked=0
    for it in d.get("collection",{}).get("items",[]):
        if picked>=2: break
        dat=(it.get("data") or [{}])[0]
        title=str(dat.get("title",""))
        desc=str(dat.get("description",""))[:500]
        hay=(title+" "+desc).lower()
        if not any(k in hay for k in kws): continue
        # reject long talk shows / news reels with long interview intros
        if any(b in title.lower() for b in ["this week @nasa","press conference","briefing","lecture","interview"]): continue
        aj=get_nasa_json(it.get("href",""))
        if not aj: continue
        mp4s=[x for x in aj if isinstance(x,str) and x.lower().endswith(".mp4")]
        pref=[x for x in mp4s if "~medium.mp4" in x] or [x for x in mp4s if "~small.mp4" in x] or [x for x in mp4s if "~large.mp4" in x] or mp4s
        if not pref: continue
        u=pref[0].replace("http://","https://")
        u=urllib.parse.quote(u,safe=":/%")
        nasa_items.append({"kind":"video","tag":tag,"chapter":ch,"category":"NASA","title":title,"nasa_id":dat.get("nasa_id",""),
            "url":u,"orig_url":u,"page":u,"width":0,"height":0,"duration":0,"size":0,
            "license":"Public Domain (NASA)","license_url":"https://www.nasa.gov/nasa-brand-center/images-and-media/",
            "artist":str(dat.get("secondary_creator","NASA")),"source":"NASA Image and Video Library"})
        picked+=1
    print("NASA",tag,"picked",picked,flush=True)
    time.sleep(1.0)

video_items.extend(nasa_items)

# Download helper with streaming and polite retries
def download_file(url, dest, max_mb=160):
    if os.path.exists(dest) and os.path.getsize(dest)>20000: return True
    u=url.replace("http://","https://")
    u=urllib.parse.quote(u, safe=":/?=&%#+,;~") if " " in u else u
    for att in range(3):
        try:
            req=urllib.request.Request(u,headers=UA)
            with urllib.request.urlopen(req,timeout=90) as r:
                total=0
                with open(dest+".part","wb") as f:
                    while True:
                        chunk=r.read(1024*256)
                        if not chunk: break
                        total+=len(chunk)
                        if total > max_mb*1024*1024:
                            raise RuntimeError(f"exceeds {max_mb}MB")
                        f.write(chunk)
            os.replace(dest+".part",dest)
            return os.path.getsize(dest)>10000
        except Exception as e:
            print(f"download retry {att+1} {os.path.basename(dest)}: {e}",flush=True)
            if os.path.exists(dest+".part"):
                try: os.remove(dest+".part")
                except: pass
            time.sleep(4*(att+1))
    return False

def load_rgb_small(path, max_w=1920):
    im=Image.open(path)
    im=ImageOps.exif_transpose(im).convert("RGB")
    if im.width>max_w:
        nh=int(im.height*max_w/im.width)
        im=im.resize((max_w,max(1,nh)),Image.Resampling.LANCZOS)
    return im

credits=[]
still_manifest=[]
# Download stills sequentially with mild spacing; save normalized max-1920px JPG and pre-scaled thumbnail
for i,it in enumerate(still_items):
    safe=f"{i:03d}_{it['tag']}"
    dest=os.path.join(STILL_DIR,safe+".jpg")
    if not download_file(it["url"],dest,max_mb=25):
        print("still failed",safe,flush=True); continue
    try:
        im=load_rgb_small(dest,1920)
        # keep original aspect on file; write clean RGB jpeg without weird CMYK profiles
        im.save(dest,"JPEG",quality=94)
        thumb=im.copy(); thumb.thumbnail((640,400))
        thpath=os.path.join(STILL_DIR,safe+"_thumb.jpg"); thumb.save(thpath,"JPEG",quality=85)
        rec=dict(it); rec["id"]=safe; rec["path"]=dest; rec["thumb_path"]=thpath; rec["local_w"]=im.width; rec["local_h"]=im.height
        still_manifest.append(rec)
        credits.append({k:rec.get(k) for k in ("id","title","artist","license","license_url","page","source")})
    except Exception as e:
        print("bad still image",dest,e,flush=True)
        try: os.remove(dest)
        except: pass
    time.sleep(0.25)

print(f"Downloaded valid stills: {len(still_manifest)}/{len(still_items)}",flush=True)
json.dump(still_manifest,open(os.path.join(STILL_DIR,"manifest.json"),"w",encoding="utf-8"),indent=2,ensure_ascii=False)

# Download videos and convert two 8s windows into .npy memmaps at 768x432, 24fps
motion_sources=[]; vidx=0
MAX_W, MAX_H = 768, 432
for vi,it in enumerate(video_items):
    raw_path=os.path.join(RAW_DIR,f"v{vi:03d}_"+re.sub(r"[^A-Za-z0-9_.-]","_",it["title"])[-70:])
    if not raw_path.lower().endswith((".webm",".mp4",".ogv",".mpg",".mov",".avi")): raw_path+=".mp4"
    print(f"[VIDEO {vi+1}/{len(video_items)}] {it['tag']} {it['title'][:60]} size~{it.get('size',0)//1_000_000}MB",flush=True)
    # choose transcode derivative if >55MB for Commons
    urls_to_try=[]
    orig=it["url"]
    if it["source"]=="Wikimedia Commons":
        # construct predictable 720p vp9 derivative path
        clean_u=orig.split("?")[0]
        parts=clean_u.split("/")
        try:
            idx=parts.index("commons")
            hash1,hash2=parts[idx+1],parts[idx+2]
            fname="/".join(parts[idx+3:])
            from urllib.parse import quote, unquote
            fu=unquote(fname)
            enc=quote(fu)
            base_trans="/".join(parts[:idx+1])+f"/transcoded/{hash1}/{hash2}/{enc}/{enc}"
            urls_to_try += [base_trans+".720p.vp9.webm", base_trans+".720p.webm", base_trans+".480p.vp9.webm"]
        except Exception: pass
    urls_to_try.append(orig)
    got=False
    for u in urls_to_try:
        if download_file(u,raw_path,max_mb=95):
            got=True; break
    if not got:
        print("video download failed skip",it["title"],flush=True); continue
    # probe duration with ffmpeg decode stream via stderr or OpenCV (cv2 reads webm fine)
    import cv2
    cap=cv2.VideoCapture(raw_path)
    fps=cap.get(cv2.CAP_PROP_FPS) or 25
    nfr=int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    dur=(nfr/fps) if fps>1 and nfr>0 else (float(it.get("duration") or 0) or 8)
    cap.release()
    dur=min(max(dur,4.0),80.0)
    # Choose 2 windows for videos >=16s else 1 window
    windows=[]
    seglen=min(8.0, max(3.0, dur-0.6))
    if dur >= 16.5:
        windows=[(max(0.2,dur*0.12),seglen),(max(0.4,dur*0.58),seglen)]
    else:
        windows=[(max(0.0,min(dur*0.12, max(0,dur-seglen-0.2))), seglen)]
    for wi,(st0,sl) in enumerate(windows):
        sid=f"{it['tag']}_{vi:03d}{chr(97+wi)}"
        npy_path=os.path.join(CLIP_DIR,sid+".npy")
        if not os.path.exists(npy_path):
            out_frames=int(round(sl*24))
            # decode from raw with ffmpeg input seek + exact filter fps and scale/crop cover
            cmd=[FF,"-hide_banner","-loglevel","error","-ss",f"{st0:.3f}","-i",raw_path,"-t",f"{sl:.3f}",
                 "-an","-vf",f"fps=24,scale={MAX_W}:{MAX_H}:force_original_aspect_ratio=increase,crop={MAX_W}:{MAX_H}",
                 "-f","rawvideo","-pix_fmt","rgb24","-"]
            pr=subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
            rawbytes=out_frames*MAX_W*MAX_H*3
            # Read exact bytes loop to avoid short read
            buf=bytearray()
            while len(buf)<rawbytes:
                chunk=pr.stdout.read(min(rawbytes-len(buf),4*1024*1024))
                if not chunk: break
                buf.extend(chunk)
            pr.stdout.close()
            try: pr.wait(timeout=30)
            except: pr.kill()
            got_n=len(buf)//(MAX_W*MAX_H*3)
            if got_n < 48:
                print("too few decoded frames",sid,got_n,flush=True); continue
            arr=np.frombuffer(buf[:got_n*MAX_W*MAX_H*3],dtype=np.uint8).reshape((got_n,MAX_H,MAX_W,3)).copy()
            mm=np.lib.format.open_memmap(npy_path,mode="w+",dtype=np.uint8,shape=arr.shape)
            mm[:]=arr; mm.flush(); del mm, arr
        rec=dict(it)
        rec.update({"id":sid,"npy_path":npy_path,"clip_index":wi,"source_start":round(st0,3),
                    "local_frames":len(np.load(npy_path,mmap_mode="r")),"h":MAX_H,"w":MAX_W})
        motion_sources.append(rec)
        credits.append({k:rec.get(k) for k in ("id","title","artist","license","license_url","page","source")})
    # free disk raw file? Keep raw for provenance/re-cut; disk has 130GB+
print(f"Motion clip segments created: {len(motion_sources)}",flush=True)
json.dump(motion_sources,open(os.path.join(CLIP_DIR,"motion_manifest.json"),"w",encoding="utf-8"),indent=2,ensure_ascii=False)
json.dump(credits,open(os.path.join(PROJ,"assets","ASSET_CREDITS.json"),"w",encoding="utf-8"),indent=2,ensure_ascii=False)
print("PUBLIC ASSET FETCH COMPLETE",flush=True)
