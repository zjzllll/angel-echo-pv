import os, sys, json, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from render_engine import Engine, PROJ

# Blacklist neon-green background water_drop_029 clips permanently for future runs too
bl_p = os.path.join(PROJ, 'assets', 'motion_blacklist.json')
bl = set(json.load(open(bl_p)))
bl.update(['water_drop_029a', 'water_drop_029b'])
json.dump(sorted(bl), open(bl_p, 'w'), indent=1)

sb_p = os.path.join(PROJ, 'storyboard', 'shots_full.json')
shots = json.load(open(sb_p, encoding='utf-8'))
eng = Engine(1280, 544)
rng = random.Random(777)

# Fresh unused MOSS ids (not used as main source anywhere in shots)
def moss_main_uses():
    u = {}
    for s in shots:
        if s['source_kind'] == 'moss' and s.get('text_mode') not in ('tiny_center','oversize_crop','cutout_patch','chapter') and not s.get('black_bg') and s.get('pure_color') is None:
            u.setdefault(s['source_id'], []).append(s['f0'])
    return u

def fresh_moss(prefer_prefix=None, at_f=None):
    if at_f is None: at_f = 3000
    u = moss_main_uses()
    cand = []
    for m in eng.moss:
        fs = u.get(m['id'], [])
        if len(fs) >= 2: continue
        if any(abs(at_f - ff) / 24.0 < 45.0 for ff in fs): continue
        cand.append(m)
    if not cand:
        cand = [m for m in eng.moss if len(u.get(m['id'], [])) < 2] or eng.moss
    if prefer_prefix:
        p = [m for m in cand if m['id'].startswith(prefer_prefix)]
        if p: cand = p
    return rng.choice(cand)

def shot_containing(f):
    for i, s in enumerate(shots):
        if s['f0'] <= f < s['f1']:
            return i
    raise KeyError(f)

changes = []

# 1. Replace all water_drop_029 sources with fresh unused MOSS (silver/verdigris/natural matching dark aesthetic)
for i, s in enumerate(shots):
    if s['source_kind'] == 'footage' and s['source_id'].startswith('water_drop_029'):
        m = fresh_moss(at_f=s['f0'])
        old = (s['source_id'], s.get('grade'))
        s['source_kind'] = 'moss'; s['source_id'] = m['id']; s['family'] = f"moss:{m['id']}"
        s['grade'] = 'silver' if s.get('grade') in ('verdigris', 'natural') else 'verdigris'
        s['src_start'] = 0; s['src_speed'] = 1.0
        changes.append(('swap water_drop_029', s['f0'], old, (s['source_id'], s['grade'])))

# 2. Ch XII aurora negative pink -> silver; davinci negative blue -> engrave; intro blue jellyfish -> fresh dark MOSS
for s in shots:
    if s['source_id'] == 'aurora_038b' and s.get('grade') == 'negative':
        s['grade'] = 'silver'
        changes.append(('aurora negative->silver', s['f0']))
    if s['source_id'] == '042_davinci_machines' and s.get('grade') == 'negative':
        s['grade'] = 'engrave'
        changes.append(('davinci negative->engrave', s['f0']))
    if s['f0'] == 355 and s['source_id'].startswith('jellyfish_007'):
        m = fresh_moss('01_I', at_f=355)
        s['source_kind'] = 'moss'; s['source_id'] = m['id']; s['family'] = f"moss:{m['id']}"
        s['grade'] = 'silver'; s['framing'] = 'inner_window'; s['glitch'] = 'none'; s['exposure'] = 0.85
        changes.append(('intro blue jelly -> moss', s['f0'], m['id']))

# 3. Crypt dark long holds: lift exposure so textures & halos read clearly (luma ~0.05-0.08 rather than 0.01)
for s in shots:
    if s['f0'] == 3084:
        s['exposure'] = 0.95; s['exposure_end'] = 1.05; s['luma_cap'] = 0.17
        changes.append(('crypt 3084 exposure lift', s['f0']))
    if s['f0'] == 3240:
        s['exposure'] = 1.28; s['exposure_end'] = 1.45; s['luma_cap'] = 0.16
        s['grade'] = 'silver'
        changes.append(('crypt 3240 obsidian lift', s['f0']))
    if s['f0'] == 6834:
        s['exposure'] = 1.05; s['exposure_end'] = 0.85; s['luma_cap'] = 0.15
        changes.append(('coda bridge exposure lift', s['f0']))
    if s['f0'] == 7044:
        s['exposure'] = 0.38; s['exposure_end'] = 0.05
        changes.append(('coda final aperture lift', s['f0']))

# 4. Bespoke drop impact at frame 981 (40.875s): split [981, 992) into 8f amber impact + 3f evidence flash
i981 = shot_containing(981)
orig = dict(shots[i981])
orig_f1 = orig['f1']
print('orig shot at 981:', orig['f0'], orig['f1'], orig['source_id'], orig['framing'])
assert orig['f0'] == 981
mA = fresh_moss('02_I', at_f=981)
mB = fresh_moss(at_f=990)
sA = dict(orig)
sA.update({'f0': 981, 'f1': 989, 'source_kind': 'moss', 'source_id': mA['id'], 'family': f"moss:{mA['id']}",
           'framing': 'full_bleed_center', 'grade': 'amber_oxide', 'accent': 'amber_ember',
           'curve': 'ease_out', 'curve_mode': 'push_in', 'glitch': 'pframe_mosh', 'glitch_amt': 0.68,
           'mosh_reset': True, 'mosh_mode': 0, 'luma_cap': 0.32, 'exposure': 1.08, 'src_start': 0, 'src_speed': 1.0})
sA.pop('text_mode', None)
sA.pop('extra_sources', None)
sA.pop('paper', None); sA.pop('grid', None); sA.pop('tri_weights', None)
sB = dict(orig)
sB.update({'f0': 989, 'f1': min(orig_f1, 994), 'source_kind': 'moss', 'source_id': mB['id'], 'family': f"moss:{mB['id']}",
           'framing': 'full_bleed_center', 'grade': 'verdigris', 'accent': 'verdigris',
           'curve': 'ease_out', 'curve_mode': 'push_in', 'glitch': 'none',
           'luma_cap': 0.30, 'exposure': 1.0, 'src_start': 0, 'src_speed': 1.0})
sB.pop('text_mode', None)
sB.pop('extra_sources', None)
sB.pop('paper', None); sB.pop('grid', None); sB.pop('tri_weights', None)
# Only keep sB if >0 duration; adjust next shot start not needed since sB f1 <= orig_f1 and sA/sB contiguous from 981 to orig_f1
if sB['f1'] > sB['f0']:
    shots[i981:i981+1] = [sA, sB]
else:
    sA['f1'] = orig_f1
    shots[i981:i981+1] = [sA]
changes.append(('40.875s drop impact split', sA['f1'], sA['source_id']))

# 5. Electric cobalt-blue filaments at frames 996-998 -> silver so they read as bone-white arcs
for f in (997, 998):
    i = shot_containing(f)
    s = shots[i]
    if s.get('grade') != 'silver':
        s['grade'] = 'silver'
        s['luma_cap'] = min(s.get('luma_cap', 0.32), 0.28)
        changes.append(('electric blue -> silver', s['f0'], s['source_id']))

# Verify contiguity and bounds
for k in range(1, len(shots)):
    assert shots[k]['f0'] == shots[k-1]['f1'], f"discontinuity at {k}: {shots[k]['f0']} vs {shots[k-1]['f1']}"
assert shots[0]['f0'] == 0 and shots[-1]['f1'] == 7180

json.dump(shots, open(sb_p, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
print('Applied changes:', len(changes))
for c in changes: print(' ', c)
