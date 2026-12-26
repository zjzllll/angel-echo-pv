import os, sys, json, numpy as np, av
from PIL import Image, ImageDraw
from pathlib import Path
PROJ = str(Path(__file__).resolve().parents[1])
mp4 = os.path.join(PROJ, 'out', 'Silentroom_Angel_Echo_MV_ReliquaryOfResidualLight_1920x816.mp4')
out_dir = os.path.join(PROJ, 'out', 'qc_dense')
os.makedirs(out_dir, exist_ok=True)

# Compute worker seam frames
shots = json.load(open(os.path.join(PROJ, 'storyboard', 'shots_full.json'), encoding='utf-8'))
sys.path.insert(0, os.path.join(PROJ, 'tools'))
from render_full_mv import compute_boundaries
bounds = compute_boundaries(shots, 3)
print('worker boundaries (frames):', bounds, 'times:', [round(b/24, 3) for b in bounds])

windows = [
    ('A_sigil_drop_20.58s', int(20.583*24), 24),
    ('B_ch2card_39.5s', int(39.5*24), 24),
    ('C_drop40.875s', 981, 24),
    ('D_crypt_121s', 2904, 24),
    ('E_dark_136.7s', int(136.7*24), 24),
    ('F_chalk_240.29s', int(240.29*24), 24),
    ('G_storm_243.25s', int(243.25*24), 24),
    ('H_coda_292.8s', int(292.8*24), 24),
]
# Add seam windows (12 frames before seam + 12 after)
for si, b in enumerate(bounds[1:-1]):
    windows.append((f'SEAM{si+1}_f{b}', b - 12, 24))

want = {}
for name, start_f, n in windows:
    for f in range(start_f, min(7180, start_f + n)):
        want[f] = (name, f - start_f)

c = av.open(mp4)
frames = {}
fi = 0
for frame in c.decode(video=0):
    if fi in want:
        frames[fi] = frame.to_ndarray(format='rgb24')
    fi += 1
    if fi > max(want) and len(frames) == len(want):
        # decode slightly past to be safe then break
        pass
    if len(frames) == len(want):
        break
c.close()

for name, start_f, n in windows:
    cols = 6
    rows = (n + cols - 1) // cols
    sh = Image.new('RGB', (cols*322, rows*152), (10, 10, 12))
    d = ImageDraw.Draw(sh)
    for k in range(n):
        f = start_f + k
        arr = frames.get(f)
        if arr is None: continue
        im = Image.fromarray(arr).resize((316, 134), Image.Resampling.LANCZOS)
        x = (k % cols)*322 + 3; y = (k // cols)*152 + 3
        sh.paste(im, (x, y))
        m = arr.mean()/255
        d.text((x+2, y+136), f"f{f} {f/24:.3f}s l={m:.2f}", fill=(230, 230, 230))
    p = os.path.join(out_dir, f'{name}.jpg')
    sh.save(p, quality=91)
print('saved', len(windows), 'dense sheets to', out_dir)
