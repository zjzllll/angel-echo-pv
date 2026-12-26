import os, sys, json, bisect, numpy as np, cv2, av

from pathlib import Path
PROJ = str(Path(__file__).resolve().parents[1])
mp4 = os.path.join(PROJ, 'out', 'Silentroom_Angel_Echo_MV_ReliquaryOfResidualLight_1920x816.mp4')
shots = json.load(open(os.path.join(PROJ, 'storyboard', 'shots_full.json'), encoding='utf-8'))
starts = [s['f0'] for s in shots]

def shot_at(f):
    i = max(0, min(len(shots)-1, bisect.bisect_right(starts, f)-1))
    return shots[i]

pink_frames = []
green_frames = []
verydark_frames = []
blue_bright_frames = []

c = av.open(mp4)
fi = 0
for frame in c.decode(video=0):
    sm = frame.reformat(width=320, height=136, format='rgb24').to_ndarray()
    f = sm.astype(np.float32) / 255.0
    lum = 0.299*f[:,:,0] + 0.587*f[:,:,1] + 0.114*f[:,:,2]
    mean_l = float(lum.mean())
    hsv = cv2.cvtColor((f*255).astype(np.uint8), cv2.COLOR_RGB2HSV)
    h = hsv[:,:,0].astype(np.float32)*2.0  # degrees 0..360
    s = hsv[:,:,1].astype(np.float32)/255.0
    v = hsv[:,:,2].astype(np.float32)/255.0
    bright_sat = (s > 0.42) & (v > 0.28)
    if bright_sat.any():
        frac_bs = float(bright_sat.mean())
        if frac_bs > 0.20:
            # pink/magenta hue 285..345
            hp = ((h >= 285) & (h <= 348) & bright_sat).mean()
            hg = ((h >= 75) & (h <= 150) & bright_sat).mean()
            hb = ((h >= 205) & (h <= 245) & bright_sat).mean()
            if hp > 0.18: pink_frames.append((fi, round(float(hp),2)))
            if hg > 0.22: green_frames.append((fi, round(float(hg),2)))
            if hb > 0.45 and mean_l > 0.22: blue_bright_frames.append((fi, round(float(hb),2), round(mean_l,2)))
    if mean_l < 0.016:
        verydark_frames.append((fi, round(mean_l,4)))
    fi += 1
c.close()

def ranges(idxs):
    if not idxs: return []
    out=[]; a=idxs[0]; p=idxs[0]
    for x in idxs[1:]:
        if x > p+1: out.append((a,p)); a=x
        p=x
    out.append((a,p))
    return out

pink_r = ranges([x[0] for x in pink_frames])
green_r = ranges([x[0] for x in green_frames])
dark_r = ranges([x[0] for x in verydark_frames])
blue_r = ranges([x[0] for x in blue_bright_frames])
print('pink ranges >=3 frames:', [(a,b,round(a/24,2),round(b/24,2)) for a,b in pink_r if b-a>=2])
print('neon green ranges >=3 frames:', [(a,b,round(a/24,2),round(b/24,2)) for a,b in green_r if b-a>=2])
print('very dark (<0.016) ranges >=12 frames:', [(a,b,round(a/24,2),round(b/24,2)) for a,b in dark_r if b-a>=11])
print('bright blue ranges >=4 frames:', [(a,b,round(a/24,2),round(b/24,2)) for a,b in blue_r if b-a>=3])

# Collect unique shot indices responsible for non-card anomalies (exclude pure_color black/chapter/text)
bad_shot_idxs = set()
def mark_ranges(rr, min_len):
    for a, b in rr:
        if b - a + 1 >= min_len:
            for fi in range(a, b+1):
                s = shot_at(fi)
                if s.get('pure_color') is not None or s.get('text_mode') in ('chapter','tiny_center','oversize_crop','cutout_patch') or s.get('black_bg'):
                    continue
                bad_shot_idxs.add(s['f0'])

mark_ranges(pink_r, 3)
mark_ranges(green_r, 4)
mark_ranges(dark_r, 12)
mark_ranges(blue_r, 4)
res = []
for s in shots:
    if s['f0'] in bad_shot_idxs:
        res.append({'f0':s['f0'],'f1':s['f1'],'kind':s['source_kind'],'sid':s['source_id'],'grade':s.get('grade'),'glitch':s.get('glitch'),'exposure':s.get('exposure'),'luma_cap':s.get('luma_cap'),'framing':s.get('framing'),'ch':s.get('chapter_label')})
print('unique flagged shots:', len(res))
for r in res[:45]: print(r)
json.dump(res, open(os.path.join(PROJ,'analysis','color_flagged_shots.json'),'w'), indent=1, ensure_ascii=False)
