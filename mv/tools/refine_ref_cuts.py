# -*- coding: utf-8 -*-
import os, json
import numpy as np, cv2
from PIL import Image, ImageDraw
from scipy.signal import find_peaks
from scipy.ndimage import median_filter, gaussian_filter1d

from pathlib import Path
PROJ = str(Path(__file__).resolve().parents[1])
REF = os.path.join(os.path.dirname(PROJ), "video_Angel Echo_0.mp4")
OUT = os.path.join(PROJ, "ref_study")
os.makedirs(OUT, exist_ok=True)

cap = cv2.VideoCapture(REF)
fps = cap.get(cv2.CAP_PROP_FPS)
n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
mads=[]; hists=[]; br=[]; sat=[]; center=[]; dark=[]; white=[]
prev_g=None; prev_h=None
thumbs=[]
fi=0
while True:
    ok, fr = cap.read()
    if not ok: break
    s = cv2.resize(fr, (192, 82), interpolation=cv2.INTER_AREA)
    g = cv2.cvtColor(s, cv2.COLOR_BGR2GRAY)
    hsv = cv2.cvtColor(s, cv2.COLOR_BGR2HSV)
    h = cv2.calcHist([hsv],[0,1],None,[18,8],[0,180,0,256]).ravel()
    h /= h.sum()+1e-9
    if prev_g is not None:
        mads.append(float(np.mean(np.abs(g.astype(np.float32)-prev_g.astype(np.float32)))))
        hists.append(float(np.sum(np.abs(h-prev_h))/2))
    else:
        mads.append(0.); hists.append(0.)
    br.append(g.mean()/255.); dark.append((g<22).mean()); white.append((g>230).mean())
    sat.append(hsv[:,:,1].mean()/255.)
    edge = cv2.Canny(g,50,120)
    cg = edge[18:64,58:134].mean()/255.
    mask = np.ones_like(edge,bool); mask[18:64,58:134]=False
    center.append(float(cg - edge[mask].mean()/255.))
    if fi % 2 == 0:
        thumbs.append((fi, cv2.resize(fr,(320,136),interpolation=cv2.INTER_AREA)[:,:,::-1]))
    prev_g=g; prev_h=h; fi+=1
cap.release()

mad=np.array(mads); hist=np.array(hists); combo = 0.65*mad + 55*hist
locmed = median_filter(combo, size=21, mode='nearest') + 4.5
# Hard cut peaks: must exceed local floor and absolute floor; allow 1-2 frame flash pair peaks
pks,_ = find_peaks(combo, height=np.maximum(locmed, 8.0), distance=1, prominence=4.0)
# eliminate double peaks within 2 frames unless truly a 2-frame insert (keep if second frame difference also strong)
cf=[0]
for p in pks:
    if p<=0 or p>=n-1: continue
    if cf and p-cf[-1] < 2:
        # replace previous if stronger, or keep as flash insert if length 2
        if combo[p] > combo[cf[-1]]*1.35:
            cf[-1]=int(p)
        continue
    cf.append(int(p))
cf.append(n)

shots=[]
for i in range(len(cf)-1):
    a,b=cf[i],cf[i+1]
    if b<=a: continue
    shots.append({"id":len(shots),"f0":a,"f1":b,"t0":a/fps,"t1":b/fps,"frames":b-a,"dur":(b-a)/fps,
                  "track_t0":a/fps+0.033333,"track_t1":b/fps+0.033333,
                  "bright":round(float(np.mean(br[a:b])),3),"sat":round(float(np.mean(sat[a:b])),3),
                  "center":round(float(np.mean(center[a:b])),4)})

# Representative mid frames and first frames separately
cap=cv2.VideoCapture(REF)
reps=[]; firsts=[]
for s in shots:
    cap.set(cv2.CAP_PROP_POS_FRAMES,(s['f0']+s['f1']-1)//2)
    ok,fr=cap.read()
    if ok: reps.append((s['id'],s['t0'],s['dur'],cv2.cvtColor(cv2.resize(fr,(360,153)),cv2.COLOR_BGR2RGB)))
    cap.set(cv2.CAP_PROP_POS_FRAMES,s['f0'])
    ok,fr=cap.read()
    if ok: firsts.append((s['id'],s['t0'],s['dur'],cv2.cvtColor(cv2.resize(fr,(360,153)),cv2.COLOR_BGR2RGB)))
cap.release()

def save_sheet(items, labeler, name, cols, rows, tw, thh):
    per=cols*rows; paths=[]
    for k in range(0,len(items),per):
        chunk=items[k:k+per]
        W=cols*(tw+12)+12; H=rows*(thh+28)+12
        canvas=Image.new('RGB',(W,H),(18,18,22)); dr=ImageDraw.Draw(canvas)
        for j,it in enumerate(chunk):
            r,c=divmod(j,cols); x=12+c*(tw+12); y=12+r*(thh+28)
            im=Image.fromarray(it[-1]).resize((tw,thh),Image.Resampling.LANCZOS)
            canvas.paste(im,(x,y))
            dr.text((x,y+thh+5),labeler(it),fill=(225,230,235))
        p=os.path.join(OUT,f"{name}_{k//per:02d}.jpg")
        canvas.save(p,quality=88)
        paths.append(p)
    return paths

p1=save_sheet(reps,lambda it:f"S{it[0]:03d} {it[1]:6.2f}s {it[2]:.2f}s",'shots_mid',4,4,360,153)
p2=save_sheet(firsts,lambda it:f"F0 S{it[0]:03d} {it[1]:6.2f}s",'shots_first',4,4,360,153)
ditems=[(f,t,img) for (f,img),t in zip(thumbs,[f/fps for f,_ in thumbs])]
# chunks of 100 contiguous dense items -> 25 sheets max; also detailed bursts
pdense=save_sheet(ditems,lambda it:f"{it[1]:6.3f}s f{it[0]}",'dense2f',5,5,300,128)

# section-specific cut statistics at 10-second bins
bins=[]
for a in range(0,140,10):
    ss=[s for s in shots[1:] if a<=s['t0']<a+10]
    bins.append({"range":f"{a}-{a+10}","cuts":len(ss),"median_frames":float(np.median([s['frames'] for s in ss])) if ss else 0,
                 "min_frames":min([s['frames'] for s in ss]) if ss else 0})

d=np.array([s['frames'] for s in shots[1:]])
# Evaluate cut phase relative to 190 BPM 16th grid (unit = 60/190/4 = 0.078947s, offset ~0.009s)
beat=60/190.0; unit=beat/4
ct=np.array([s['track_t0'] for s in shots[1:]])
off=0.010
phase_u=np.abs(((ct-off+unit/2)%unit)-unit/2)
phase_b=np.abs(((ct-off+beat/2)%beat)-beat/2)

summary={
 "offset_track_minus_ref":0.033333,"bpm_double":190,"bpm_half":95,
 "beat_sec":beat,"sixteenth_sec":unit,
 "shots":len(shots),"cuts":len(shots)-1,
 "frames_p10_p25_p50_p75_p90":[float(np.percentile(d,p)) for p in [10,25,50,75,90]],
 "share_1_to_4_frames":float(np.mean(d<=4)),"share_under_6_frames":float(np.mean(d<6)),
 "share_under_12_frames":float(np.mean(d<12)),
 "cut_to_16th_median_ms":float(np.median(phase_u)*1000),
 "cut_to_16th_within_20ms":float(np.mean(phase_u<0.020)),
 "cut_to_16th_within_30ms":float(np.mean(phase_u<0.030)),
 "cut_to_beat_within_40ms":float(np.mean(phase_b<0.040)),
 "brightness_mean":float(np.mean(br)),"dark_frame_share":float(np.mean(np.array(dark)>.55)),
 "white_flash_share":float(np.mean(np.array(white)>.45)),
 "center_edge_edgecontrast_mean":float(np.mean(center)),
 "bins_10s":bins
}
json.dump(shots,open(os.path.join(OUT,'ref_shots_refined.json'),'w',encoding='utf-8'),indent=1)
json.dump(summary,open(os.path.join(OUT,'ref_edit_grammar.json'),'w',encoding='utf-8'),indent=2,ensure_ascii=False)
print(json.dumps(summary,ensure_ascii=False,indent=2))
print('sheets',len(p1),len(p2),len(pdense))
