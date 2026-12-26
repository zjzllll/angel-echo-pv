# -*- coding: utf-8 -*-
"""
Full-track storyboard planner for Silentroom - Angel Echo.
All cut points derive from the 95/190 BPM sixteenth grid, measured percussive onsets and true PCM dynamics.
Implements family-level cooldown ledgers (including specimen-sheet sub-cells), motif cooldowns,
curve/framing/glitch diversity rules, strict text uniqueness ledger and bespoke macro-arcs.
"""
import os, sys, json, math, random, re, collections
import numpy as np

TOOLS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)
from render_engine import Engine, PROJ

FPS = 24
N_FRAMES = 7180  # 299.1667 s
OUT_DIR = os.path.join(PROJ, "storyboard")
os.makedirs(OUT_DIR, exist_ok=True)

SEED = 19095
rng = random.Random(SEED)
np_rng = np.random.default_rng(SEED)

ms = json.load(open(os.path.join(PROJ, "analysis", "music_structure.json"), encoding="utf-8"))
TOKENS_DOC = json.load(open(os.path.join(PROJ, "design", "design_tokens.json"), encoding="utf-8"))
CH_COLOR = {c["chapter"]: c for c in TOKENS_DOC["chapter_color_story"]}
LEX = TOKENS_DOC["lexicon"]

T_GRID0 = float(ms["sixteenth_grid_t0"])     # 0.0085 s
U16 = float(ms["sixteenth_grid_u"])          # 0.078947 s (16th note at 190 BPM double-time)
ONS_PERC = np.array(ms["onsets_perc"], dtype=np.float64)
ONS_HARM = np.array(ms["onsets_harm"], dtype=np.float64)

z_cur = np.load(os.path.join(PROJ, "analysis", "curves_24fps.npz"))
pcm_db = np.load(os.path.join(PROJ, "analysis", "pcm_rms_24fps.npz"))["db"]

def f_of_t(t):
    return int(round(t * FPS))

def t_of_f(f):
    return f / FPS

# Normalized curves for modulation
def norm01(arr):
    a = np.asarray(arr, dtype=np.float32)
    p10, p95 = np.percentile(a, 10), np.percentile(a, 95)
    return np.clip((a - p10) / (p95 - p10 + 1e-9), 0.0, 1.0)

N_HI = norm01(z_cur["hi"] + z_cur["air"] * 0.5)
N_FLAT = norm01(z_cur["flatness"])
N_ONS = norm01(z_cur["onset_perc"] + 0.5 * z_cur["onset_all"])
N_KICK = norm01(z_cur["kick"] + z_cur["sub"] * 0.4)

# Grid candidate cut frames: 16th notes, eighths/quarters bonus, bar bonus, percussive onsets
grid_weight = collections.defaultdict(float)
for k in range(-8, int(300 / U16) + 8):
    t = T_GRID0 + k * U16
    if t < 0.4 or t > 299.1:
        continue
    f = f_of_t(t)
    w = 1.0
    if k % 2 == 0: w = 1.45   # 8th note
    if k % 4 == 0: w = 1.95   # quarter note (95 BPM beat)
    if k % 32 == 0: w = 2.5   # 4/4 bar of 95 BPM (=2 bars of 190 double-time)
    grid_weight[f] = max(grid_weight.get(f, 0.0), w)
    grid_weight[f - 1] = max(grid_weight.get(f - 1, 0.0), w * 0.82)
    grid_weight[f + 1] = max(grid_weight.get(f + 1, 0.0), w * 0.82)

for t in ONS_PERC:
    f = f_of_t(t)
    # percussive onset snaps hard if close to grid, still valid if syncopated
    grid_weight[f] = max(grid_weight.get(f, 0.0), 1.85)
    grid_weight[f - 1] = max(grid_weight.get(f - 1, 0.0), 1.15)
    grid_weight[f + 1] = max(grid_weight.get(f + 1, 0.0), 1.15)

SORTED_CANDS = sorted(grid_weight.keys())
import bisect

def snap_cut(frame_target, lo, hi, min_d=2):
    """Snap a desired cut frame to nearest strong musical candidate within tolerance."""
    tol = max(1, min(4, int((frame_target - lo) * 0.28)))
    lo_c = max(lo + min_d, frame_target - tol)
    hi_c = min(hi - min_d, frame_target + tol)
    if lo_c > hi_c:
        return max(lo + min_d, min(hi, frame_target))
    best = None
    for f in range(lo_c, hi_c + 1):
        w = grid_weight.get(f, 0.15)
        dist = abs(f - frame_target)
        score = w - 0.22 * dist
        if best is None or score > best[0]:
            best = (score, f)
    return best[1]

# ---------------------------------------------------------------------------
# Motif tagging for perceptual variety
# ---------------------------------------------------------------------------
MOTIF_RULES = [
    ("eclipse", r"eclipse|corona|occultation|sun |solar|heliometer|limb of the moon|star behind"),
    ("jellyfish", r"jellyfish|medusa|ctenophor|comb jelly|marine snow|ampoule|pelagic"),
    ("wing", r"wing|venation|chitin|dragonfly|locust|cicada|butterfly|moth"),
    ("crystal", r"crystal|geode|calcite|quartz|prism|prismatic|dendrit|salt|mineral"),
    ("mycelium", r"mycel|fung|spore|mushroom|lichen|hypha|moss"),
    ("neuron", r"neuron|synaps|dendrit|lichtenberg|neural|axon|nerv"),
    ("orrery", r"orrery|astrolabe|heliometer|clockwork|gear|planetar|brass ring|telescope|armillary"),
    ("chalk", r"chalk|limestone|porcelain|sarcophagus|ivory slab|white monolith"),
    ("ash", r"ash|ember|smoke|charred|soot|burnt|combust|dissolving"),
    ("obsidian", r"obsidian|mercury|monolith|basalt|black mirror|slate"),
    ("ferro", r"ferrofluid|magnetic|iron filings"),
    ("bell", r"bell|pendulum|chime|resonat"),
    ("fossil", r"ammonite|fossil|shell|spiral|petrified|nautilus|clay"),
    ("flora", r"coral|anemone|algae|fern|botanic|plant|flower|petal|blossom|thistle|moss"),
    ("specimen_box", r"drawer|cabinet|drawers|specimen box|pinned|archive box|card catalog"),
    ("architecture", r"gothic|cathedral|rib|crypt|arch|vault|niche|organ|column"),
    ("light_optics", r"caustic|interference|schlieren|birefring|fringe|diffraction|thin.film|marangoni"),
]

def tag_motif(text):
    s = (text or "").lower()
    hits = []
    for name, pat in MOTIF_RULES:
        if re.search(pat, s):
            hits.append(name)
    return hits[0] if hits else "abstract"

# ---------------------------------------------------------------------------
# Source catalog wrapper (uniform family, motif, chapter affinity)
# ---------------------------------------------------------------------------
class Cand:
    __slots__ = ("kind", "sid", "family", "motif", "chap", "obj", "prompt", "is_still")
    def __init__(self, kind, sid, family, motif, chap, obj, prompt="", is_still=True):
        self.kind = kind; self.sid = sid; self.family = family
        self.motif = motif; self.chap = chap; self.obj = obj
        self.prompt = prompt; self.is_still = is_still

eng_tmp = Engine(1280, 544)
ENG_BY_ID = eng_tmp.motion_by_id
BG_BRIGHT = json.load(open(os.path.join(PROJ, "analysis", "archive_bg_bright.json"), encoding="utf-8")) if os.path.exists(os.path.join(PROJ, "analysis", "archive_bg_bright.json")) else {}
BLUE_FOOTAGE_IDS = set()
for mi in eng_tmp.motion_lists["footage"]:
    if mi.kind == "footage":
        fr = mi.get(min(mi.frames - 1, 25)).mean(axis=(0, 1))
        if fr[2] > fr[0] * 1.8 and fr[2] > 38:
            BLUE_FOOTAGE_IDS.add(mi.id)

CATALOG = {"moss": [], "archive": [], "footage": [], "three": [], "glsl": [], "blender": [], "carcass": []}
ALL_CANDS = []
BY_KEY = {}

def register(c):
    CATALOG[c.kind].append(c)
    ALL_CANDS.append(c)
    BY_KEY[(c.kind, c.sid)] = c

for m in eng_tmp.moss:
    ctag = m["meta"].get("chapter_tag", "01_I")
    parts = ctag.split("_")
    ch = parts[1] if len(parts) > 1 else "I"
    is_coda = ctag.endswith("CODA")
    prompt = m["meta"].get("prompt", "")
    motif = tag_motif(prompt)
    chap_pref = ch if not is_coda else "XIII"
    register(Cand("moss", m["id"], f"moss:{m['id']}", motif, chap_pref, m, prompt, True))

for a in eng_tmp.archive:
    tag = a.get("tag", a["id"])
    title = a.get("title", "")
    motif = tag_motif(title) if not tag.startswith("haeckel") else "flora"
    if tag.startswith("radiolaria") or tag.startswith("diatom"):
        motif = "crystal"
    register(Cand("archive", a["id"], f"arch:{a['id']}", motif, "ALL", a, title, True))

for mi in eng_tmp.motion_lists["footage"]:
    stem = re.sub(r"[ab]$", "", mi.id)
    tag = mi.meta.get("tag", mi.id.split("_")[0])
    motif = tag_motif(tag + " " + mi.id)
    if tag.startswith("jellyfish"): motif = "jellyfish"
    elif tag.startswith("fungus"): motif = "mycelium"
    elif tag.startswith("pendulum"): motif = "bell"
    elif tag.startswith("telescope"): motif = "orrery"
    elif tag.startswith("aurora"): motif = "light_optics"
    elif tag.startswith("murmuration"): motif = "neuron"
    elif tag.startswith("water"): motif = "light_optics"
    ch = mi.chapter if mi.chapter != "ALL" else "ALL"
    register(Cand("footage", mi.id, f"movfam:{stem}", motif, ch, mi, mi.meta.get("title", mi.id), False))

for mi in eng_tmp.motion_lists["three"]:
    nm = mi.name or mi.id
    motif = tag_motif(nm)
    ch_map = {
        "astrolabe_orrery": "X", "gothic_bone_tunnel": "VII", "murmuration_needles": "IX",
        "prism_fibonacci_helix": "III", "wing_venation_lattice": "III", "harmonic_chrysalis": "II",
        "basalt_monolith_beam": "VII", "droste_portal_suction": "XI", "pendulum_wave_array": "I",
        "specimen_cards_flight": "VI", "mycelium_tunnel": "VIII", "orbiting_relic_ring": "V",
        "smoky_quartz_cavern": "XI", "clockwork_gear_tower": "X", "chladni_sand_3d": "X",
        "mobius_link_chain": "XI", "inverted_organ_mandala": "X", "wireframe_bloom": "IX",
        "obsidian_liquid_waves": "IV", "specimen_drawer_wall": "III", "meteor_relic_shower": "XIII",
        "menger_ruins": "XI", "corona_magnetic_halo": "V", "fractured_mirror_wings": "VI",
    }
    register(Cand("three", mi.id, f"three:{nm}", motif, ch_map.get(nm, "ALL"), mi, nm, False))

for mi in eng_tmp.motion_lists["glsl"]:
    nm = mi.name
    motif = "light_optics"
    ch_map = {
        "thin_film": "VI", "schlieren": "I", "ferrofluid": "II", "caustic_pool": "IV",
        "crystal_birefringence": "III", "chladni_sand": "X", "coherent_fringes": "V",
        "lensed_starfield": "V", "reaction_diffusion": "VIII", "contour_glass": "XI",
        "marangoni_cells": "IV", "airy_diffraction": "XII",
    }
    register(Cand("glsl", mi.id, f"glsl:{nm}", motif, ch_map.get(nm, "ALL"), mi, nm, False))

for mi in eng_tmp.motion_lists["blender"]:
    nm = mi.name
    ch_map = {
        "hero00_belljar_wing": "III", "hero01_obsidian_halo_water": "VII", "hero02_slide_curtain": "XI",
        "hero03_porcelain_aperture": "XII", "hero04_pendulum_sanctuary": "I", "hero05_meteorite_orrery": "X",
        "hero06_ferro_spire": "VII", "hero07_chambered_spiral": "IV",
    }
    register(Cand("blender", mi.id, f"blend:{mi.id}", tag_motif(nm), ch_map.get(nm, "ALL"), mi, nm, False))

for mi in eng_tmp.motion_lists["carcass"]:
    register(Cand("carcass", mi.id, f"carc:{mi.id}", "ash", "VI", mi, mi.id, False))

# Limits & cooldowns (seconds and shots)
FAM_RULES = {
    "moss":    {"max": 2, "sec": 75.0, "shot_cd": 14},
    "archive": {"max": 2, "sec": 45.0, "shot_cd": 10},
    "footage": {"max": 12, "sec": 20.0, "shot_cd": 8},
    "three":   {"max": 8, "sec": 25.0, "shot_cd": 10},
    "glsl":    {"max": 18, "sec": 22.0, "shot_cd": 8},
    "blender": {"max": 7, "sec": 28.0, "shot_cd": 9},
    "carcass": {"max": 22, "sec": 14.0, "shot_cd": 5},
}
# Off-grid percussive onsets (real syncopated slice accents not on 16th grid) for Complextro organic push-pull
OFFGRID_ONSETS = []
for t in ONS_PERC:
    k = round((t - T_GRID0) / U16)
    dg = abs(t - (T_GRID0 + k * U16))
    kh = round((t - T_GRID0) / (U16 * 0.5))
    dgh = abs(t - (T_GRID0 + kh * (U16 * 0.5)))
    dg16 = abs(t - (T_GRID0 + k * U16))
    if dg16 > 0.032 and t > 0.5 and t < 299.0:
        f = f_of_t(t)
        OFFGRID_ONSETS.append(f)
OFFGRID_ONSETS = sorted(set(OFFGRID_ONSETS))
MOTIF_SEC_CD = 9.0
MOTIF_SHOT_CD = 8

# Rebuild clean simple Ledger without the scratch logic above
class Ledger2:
    def __init__(self):
        self.uses = collections.defaultdict(list)       # family -> list of (f0, f1, t_sec)
        self.motif_hist = []                            # list of (f0, t_sec, motif)
        self.recent_fams = collections.deque(maxlen=14)
        self.shot_idx = 0
        self.cell_fam = collections.defaultdict(list)
        self.cell_item = collections.defaultdict(list)

    def can_use_cell(self, c, f0, f1):
        if c.kind not in ("moss", "archive", "footage", "three", "glsl"):
            return False
        t = t_of_f(f0)
        for (a, b) in self.cell_fam[c.family]:
            if min(abs(a - f1), abs(f0 - b)) / FPS < 55.0 and not (b + 24 < f0 or f1 + 24 < a):
                return False
            if (f0 - b) / FPS < 50.0 and f0 >= b:
                return False
        for (a, b) in self.cell_item[(c.kind, c.sid)]:
            if abs(a - f0) / FPS < 80.0:
                return False
        if len(self.cell_fam[c.family]) >= 7:
            return False
        if c.family in self.recent_fams:
            return False
        return True

    def note_cell_use(self, c, f0, f1):
        self.cell_fam[c.family].append((f0, f1))
        self.cell_item[(c.kind, c.sid)].append((f0, f1))

    def can_use(self, c, f0, f1, relax_level=0):
        rule = FAM_RULES[c.kind]
        t = t_of_f(f0)
        lst = self.uses[c.family]
        if len(lst) >= rule["max"]:
            return False
        for (a, b, tt) in lst:
            gap_sec = (f0 - b) / FPS if f0 >= b else (a - f1) / FPS if a >= f1 else 0.0
            if gap_sec < rule["sec"]:
                return False
        if c.family in self.recent_fams and relax_level < 2:
            return False
        if relax_level < 1 and c.motif not in ("abstract", "light_optics"):
            for (mf, mt, mm) in reversed(self.motif_hist[-40:]):
                if mm == c.motif:
                    if (t - mt) < MOTIF_SEC_CD and (self.shot_idx - mf) < MOTIF_SHOT_CD * 3:
                        # require EITHER 9s elapsed OR 24 recent non-motif shots? Use AND of both cooldowns:
                        pass
                    if (t - mt) < MOTIF_SEC_CD:
                        return False
                    break
        return True

    def note_use(self, c, f0, f1):
        t = t_of_f(f0)
        self.uses[c.family].append((f0, f1, t))
        self.motif_hist.append((self.shot_idx, t, c.motif))
        self.recent_fams.append(c.family)
        self.shot_idx += 1

LED = Ledger2()

# Source frame start allocator avoiding re-showing identical sub-window of footage
SRC_RANGES = collections.defaultdict(list)  # family -> list of (s0, s1)

def alloc_src_range(c, dur_frames, speed=1.0):
    if c.is_still:
        return 0
    n = int(getattr(c.obj, "frames", 0) or 144)
    span = max(8, int(dur_frames * max(0.25, abs(speed))) + 6)
    if n <= span + 4:
        s0 = 0
        SRC_RANGES[c.family].append((s0, min(n - 1, span)))
        return s0
    max_s = max(0, n - span - 1)
    ranges = SRC_RANGES[c.family]
    best_s, best_score = 0, -1e9
    for k in range(24):
        cand_s = int(rng.random() * (max_s + 1))
        # min distance to existing intervals (0 overlap ideal, else maximize gap)
        min_d = 1e9
        for (a, b) in ranges:
            if cand_s + span <= a:
                d = a - (cand_s + span)
            elif cand_s >= b:
                d = cand_s - b
            else:
                d = -min(b, cand_s + span) + max(a, cand_s)
            min_d = min(min_d, d)
        score = min_d + rng.uniform(0, 6)
        if score > best_score:
            best_score = score; best_s = cand_s
    SRC_RANGES[c.family].append((best_s, best_s + span))
    return best_s

# Chapter color lookup (use nearest token chapter by time, mapping custom phase boundaries onto token palettes)
def palette_for_time(t, default_ch=None):
    if default_ch and default_ch in CH_COLOR:
        return CH_COLOR[default_ch]
    best = CH_COLOR["I"]
    for k, c in CH_COLOR.items():
        if c["range"][0] <= t < c["range"][1]:
            return c
    return CH_COLOR["Coda"]

GRADES_BY_CH = {
    "I":   ["silver", "natural", "verdigris"],
    "II":  ["natural", "amber_oxide", "verdigris"],
    "III": ["engrave", "verdigris", "natural"],
    "IV":  ["verdigris", "natural", "silver"],
    "V":   ["silver", "natural", "amber_oxide", "blueprint"],
    "VI":  ["negative", "blueprint", "silver", "solarize", "natural"],
    "VII": ["amber_oxide", "natural", "silver"],
    "VIII":["verdigris", "natural", "silver"],
    "IX":  ["verdigris", "blueprint", "natural", "engrave"],
    "X":   ["natural", "amber_oxide", "silver"],
    "XI":  ["engrave", "negative", "amber_oxide", "solarize"],
    "XII": ["silver", "natural", "negative"],
    "XIII":["natural", "amber_oxide", "solarize", "silver", "negative"],
    "Coda":["silver", "natural", "verdigris"],
}
ACCENTS_BY_CH = {
    "I": ["ash_silver"], "II": ["amber_ember", "verdigris"], "III": ["verdigris", "ochre_rust"],
    "IV": ["verdigris", "ash_silver"], "V": ["amber_ember", "cobalt_oxide"], "VI": ["cobalt_oxide", "amber_ember", "verdigris"],
    "VII": ["ochre_rust", "amber_ember"], "VIII": ["verdigris", "amber_ember"], "IX": ["spore_sage", "verdigris"],
    "X": ["amber_ember", "verdigris"], "XI": ["bruise_violet", "ochre_rust", "verdigris"],
    "XII": ["cobalt_oxide", "amber_ember"], "XIII": ["ochre_rust", "amber_ember"], "Coda": ["ash_silver", "bone"],
}

# Text pool
EXTRA_WORDS = [
    "TREMOR", "SONUS", "FRACTUS", "CORPUS", "SPIRA", "ORDO", "NEXUS", "FIBRA", "LAPIS", "VENA",
    "HALO", "AXIS", "ALVEUS", "VITREA", "RESONA", "LATENS", "SUBLIMIS", "INANIS", "OBTUSUS", "CLARUS",
    "MARGINI", "PATINA", "STRATUM", "FOLLIS", "RADIX", "NODUS",
]
ALL_WORDS = list(dict.fromkeys(LEX["words"] + EXTRA_WORDS))  # ~55 unique words
PHRASES_EN = list(LEX["phrases"]) + [
    "every frequency leaves a thin bone behind",
    "the aperture remembers being an eye",
    "what breaks in sixteenths still keeps its pitch",
    "no specimen survives its own reflection intact",
    "the dark is not empty; it is undeveloped",
    "resonance is a wound that learned to vibrate",
    "nothing repeats; the room merely leans closer",
    "light spilled through the split in the archive",
    "after the cut, the echo moves its furniture",
    "a body of copper dreaming it is water",
    "the halo outlives the head by four seconds",
    "listen for the note between two cuts",
    "sub-bass settles in the marrow like weather",
    "all halos are measurements of an absence",
    "the last bell rang inside the glass",
    "an insect wing folded over a cathedral",
    "we catalogued the tremor, not its cause",
    "salt, silver and voltage in equal darkness",
]
PHRASES_CJK = list([p for p in LEX["phrases"] if any(ord(ch) > 0x2E7F for ch in p)]) + [
    "回声在暗房里继续生长", "每一次切割都留下一根骨刺", "光穿过翅脉时已经迟到", "请记录尚未发声的振动",
    "标本没有名字，只有编号", "在低音里，金属也会做梦", "余温是另一种显影", "黑暗不是空，是尚未显影",
    "第七次切开后，里面仍是光",
]
BINOMIALS = list(LEX["pseudo_binomials"]) + [
    "Pulvis resonans", "Vena noctis", "Speculum fractum", "Chorda subterranea",
    "Fractura lucis", "Corona minima",
]
PHRASE_POOL = PHRASES_EN + PHRASES_CJK + BINOMIALS
rng.shuffle(PHRASE_POOL)
# Remove CJK already included in PHRASES_EN overlap check
seen_p = set(); PHRASE_CLEAN = []
for p in PHRASE_POOL:
    if p not in seen_p:
        seen_p.add(p); PHRASE_CLEAN.append(p)
PHRASE_POOL = PHRASE_CLEAN

class TextLedger:
    def __init__(self):
        self.used_phrases = set()
        self.word_uses = collections.defaultdict(list)  # word -> list of (t_sec, mode)
        self.pair_used = set()

    def take_word(self, f0, mode):
        t = t_of_f(f0)
        cands = []
        for w in ALL_WORDS:
            u = self.word_uses[w]
            if len(u) >= 3: continue
            if any(m == mode for (_, m) in u): continue
            if any(abs(t - tt) < 45.0 for (tt, _) in u): continue
            # prefer least used words
            cands.append((len(u), rng.random(), w))
        if not cands:
            return None
        cands.sort()
        w = cands[0][2]
        self.word_uses[w].append((t, mode))
        self.pair_used.add((w, mode))
        return w

    def take_phrase(self):
        while PHRASE_POOL:
            p = PHRASE_POOL.pop()
            if p not in self.used_phrases:
                self.used_phrases.add(p)
                return p
        return None

TL = TextLedger()

# Source picker with chapter affinity + duration + framing suitability + strict cooldowns
def source_kind_weights(phase, dur):
    # returns dict of kind weights
    ch = phase.get("ch", "III")
    base = {"moss": 0.38, "archive": 0.14, "footage": 0.17, "three": 0.14, "glsl": 0.10, "blender": 0.06, "carcass": 0.01}
    if ch == "I":
        base = {"moss": 0.36, "archive": 0.22, "footage": 0.12, "three": 0.10, "glsl": 0.16, "blender": 0.04, "carcass": 0.0}
    elif ch == "III":
        base["archive"] = 0.17; base["moss"] = 0.36; base["footage"] = 0.12
    elif ch == "IV":
        base["footage"] = 0.28; base["moss"] = 0.26; base["archive"] = 0.10
    elif ch == "V":
        base["glsl"] = 0.18; base["three"] = 0.18; base["moss"] = 0.30
    elif ch == "VI":
        base = {"moss": 0.30, "archive": 0.16, "footage": 0.10, "three": 0.16, "glsl": 0.14, "blender": 0.04, "carcass": 0.10}
    elif ch == "VII":
        base = {"moss": 0.44, "archive": 0.14, "footage": 0.12, "three": 0.12, "glsl": 0.08, "blender": 0.10, "carcass": 0.0}
    elif ch == "X":
        base = {"moss": 0.28, "archive": 0.12, "footage": 0.08, "three": 0.28, "glsl": 0.12, "blender": 0.12, "carcass": 0.0}
    elif ch == "XI":
        base = {"moss": 0.32, "archive": 0.18, "footage": 0.14, "three": 0.14, "glsl": 0.12, "blender": 0.08, "carcass": 0.02}
    elif ch == "XII":
        base = {"moss": 0.42, "archive": 0.18, "footage": 0.04, "three": 0.14, "glsl": 0.16, "blender": 0.06, "carcass": 0.0}
    elif ch == "XIII":
        base = {"moss": 0.34, "archive": 0.12, "footage": 0.14, "three": 0.14, "glsl": 0.12, "blender": 0.05, "carcass": 0.09}

    # Length adjustments
    if dur <= 4:
        base["archive"] *= 0.65; base["specimen_sheet"] = 0
        base["blender"] *= 0.7; base["three"] *= 1.15; base["glsl"] *= 1.2
    elif dur >= 18:
        base["blender"] *= 2.2; base["three"] *= 1.5; base["footage"] *= 1.4; base["moss"] *= 1.15
    if not CATALOG["blender"]:
        base["blender"] = 0.0
    if not CATALOG["three"]:
        base["three"] = 0.0
    # redistribute
    tot = sum(v for v in base.values() if isinstance(v, (int, float)))
    return {k: v / tot for k, v in base.items() if isinstance(v, (int, float)) and v > 0}

def pick_source(phase, f0, f1, exclude_fams=None, relax_level=0, prefer_kind=None):
    dur = f1 - f0
    ch = phase.get("ch", "III")
    if prefer_kind:
        wmap = {prefer_kind: 1.0}
    else:
        wmap = source_kind_weights(phase, dur)
    exclude_fams = exclude_fams or set()

    # Candidate filter scoring
    def build_pool(wkind):
        pool = []
        for c in CATALOG[wkind]:
            if c.family in exclude_fams: continue
            if not LED.can_use(c, f0, f1, relax_level): continue
            # Chapter affinity weight
            aff = 1.0
            if c.kind in ("moss", "three", "glsl", "blender"):
                if c.chap == ch:
                    aff = 4.2
                elif c.chap == "ALL" or ch == "XIII":
                    aff = 1.5 if ch == "XIII" else 1.8
                else:
                    # adjacent chapters get slight affinity
                    order = ["I","II","III","IV","V","VI","VII","VIII","IX","X","XI","XII","XIII"]
                    try:
                        dch = abs(order.index(c.chap) - order.index(ch))
                        aff = 0.55 if dch == 1 else 0.18
                    except ValueError:
                        aff = 0.3
            elif c.kind == "archive":
                aff = 1.4
            elif c.kind == "footage":
                if c.chap == ch: aff = 3.5
                elif c.chap in ("ALL",): aff = 1.4
                else: aff = 0.35
            # Momentum motion sources don't like ultra-slow tiny spans when 2 frames:
            # prefer low-motion variety anyway fine.
            # Penalize sources used recently on same framing (handled outside)
            pool.append((aff, c))
        return pool

    kinds = list(wmap.keys())
    # Weighted shuffle of kinds by weight so top pick falls back gracefully
    for attempt in range(8):
        rl = min(2, relax_level + (attempt // 3))
        order = []
        remaining = dict(wmap)
        while remaining:
            ks = list(remaining.keys())
            ws = [remaining[k] for k in ks]
            s = sum(ws)
            r = rng.random() * s
            acc = 0
            chosen = ks[-1]
            for k, w in zip(ks, ws):
                acc += w
                if r <= acc:
                    chosen = k; break
            order.append(chosen)
            del remaining[chosen]

        candidates = []
        for idx_k, wk in enumerate(order):
            pool = build_pool(wk)
            if not pool: continue
            # Pacing-adjusted weights: penalize families whose lifetime budget is mostly spent so later chapters stay rich
            adj_pool = []
            for a, c in pool:
                frac_used = len(LED.uses[c.family]) / max(1, FAM_RULES[c.kind]["max"])
                a_adj = a * (1.0 - 0.65 * frac_used)
                adj_pool.append((a_adj, c))
            tot = sum(a for a, _ in adj_pool)
            for _ in range(min(4, len(adj_pool))):
                r = rng.random() * tot; acc = 0
                for a, c in adj_pool:
                    acc += a
                    if r <= acc:
                        candidates.append((a / (idx_k + 1.0), c))
                        break
        if candidates:
            candidates.sort(key=lambda x: x[0] + rng.uniform(0, 1.4), reverse=True)
            # Ensure strict family non-repeat vs immediately previous via exclude_fams (caller passes)
            return candidates[0][1]
        relax_level += 1
    # Last-resort: still enforce hard cooldowns (relax_level 2 only relaxes motif & recent-window, never time gap)
    pool = [c for c in CATALOG["glsl"] + CATALOG["carcass"] + CATALOG["footage"] + CATALOG["moss"]
            if c.family not in exclude_fams and LED.can_use(c, f0, f1, relax_level=2)]
    if not pool:
        pool = [c for c in CATALOG["carcass"] + CATALOG["glsl"] if c.family not in exclude_fams
                and all((f0 - b)/FPS >= 12.0 for (a, b, tt) in LED.uses[c.family])]
    if not pool:
        pool = [c for c in CATALOG["three"] + CATALOG["footage"] + CATALOG["glsl"] + CATALOG["carcass"] + CATALOG["moss"]
                if c.family not in exclude_fams and all(max((f0-b)/FPS if f0>=b else (a-f1)/FPS, 0) >= 0.8*FAM_RULES[c.kind]["sec"] for (a,b,tt) in LED.uses[c.family])]
    if not pool:
        pool = [c for c in ALL_CANDS if c.family not in exclude_fams and c.kind != "carcass"
                and all(max((f0-b)/FPS if f0>=b else (a-f1)/FPS, 0) >= 0.8*FAM_RULES[c.kind]["sec"] for (a,b,tt) in LED.uses[c.family])]
    if not pool:
        # Never-used family first, else family with oldest last use (guaranteed far in the past)
        unused = [c for c in ALL_CANDS if c.family not in exclude_fams and not LED.uses[c.family]]
        if unused:
            pool = unused
        else:
            by_last = {}
            for c in ALL_CANDS:
                if c.family in exclude_fams: continue
                last_b = max(b for (a,b,tt) in LED.uses[c.family])
                if c.family not in by_last or last_b < by_last[c.family][1]:
                    by_last[c.family] = (c, last_b)
            ordered = sorted(by_last.values(), key=lambda x: x[1])
            pool = [ordered[0][0]]
    c = rng.choice(pool)
    return c

# Framing selection
FRAMINGS = ["full_bleed_center", "inner_window", "triptych", "specimen_sheet", "circular_optic", "negative_strip", "deep_field_trace"]
def pick_framing(phase, dur, c, recent_framings):
    ch = phase.get("ch", "III")
    if dur <= 3:
        w = [0.72, 0.20, 0.0, 0.0, 0.0, 0.0, 0.08]
    elif dur <= 7:
        w = [0.42, 0.20, 0.10, 0.0, 0.14, 0.04, 0.10]
    elif dur <= 17:
        w = [0.26, 0.20, 0.13, 0.12, 0.13, 0.07, 0.09]
    else:
        w = [0.20, 0.24, 0.07, 0.20, 0.14, 0.05, 0.10]

    # Chapter flavor biases
    def bias(fr_name, mult):
        idx = FRAMINGS.index(fr_name)
        w[idx] *= mult
    if ch == "III":
        bias("specimen_sheet", 1.7); bias("inner_window", 1.3)
    if ch == "IV":
        bias("full_bleed_center", 1.5); bias("circular_optic", 1.3)
    if ch == "V":
        bias("circular_optic", 2.0); bias("deep_field_trace", 1.5)
    if ch == "VI":
        bias("full_bleed_center", 1.5); bias("inner_window", 0.7)
    if ch == "VII":
        bias("full_bleed_center", 1.5); bias("specimen_sheet", 0.4); bias("negative_strip", 0.3)
    if ch == "X":
        bias("circular_optic", 1.5); bias("deep_field_trace", 1.4)
    if ch == "XII":
        bias("inner_window", 1.4); bias("full_bleed_center", 1.3)
    if c.kind == "archive":
        bias("specimen_sheet", 1.5); bias("inner_window", 1.3)

    # penalize repeating last framing or 3 in last 3
    for i, frn in enumerate(FRAMINGS):
        if recent_framings and recent_framings[-1] == frn:
            w[i] *= 0.35
        if len(recent_framings) >= 2 and recent_framings[-2] == frn and recent_framings[-1] == frn:
            w[i] = 0.0

    tot = sum(w)
    if tot <= 0:
        return "full_bleed_center"
    r = rng.random() * tot; acc = 0
    for frn, ww in zip(FRAMINGS, w):
        acc += ww
        if r <= acc:
            return frn
    return "full_bleed_center"

def pick_curve_and_mode(phase, dur, f0, prev_pair):
    hi = N_HI[f0] if f0 < len(N_HI) else 0.3
    ons = N_ONS[f0] if f0 < len(N_ONS) else 0.3
    kick = N_KICK[f0] if f0 < len(N_KICK) else 0.2
    ch = phase.get("ch", "III")

    # Candidates (curve, curve_mode, weight)
    opts = [
        ("ease_out", "push_in", 1.1 + 2.2 * kick),
        ("ease_in", "push_in", 0.7 + 1.4 * ons),
        ("linear", "truck_right", 0.8 + 0.8 * hi),
        ("linear", "truck_left", 0.8 + 0.8 * hi),
        ("linear", "crane_up", 0.6),
        ("ease_in_out", "orbit", 1.0),
        ("ease_in_out", "pull_out", 1.0),
        ("exp", "pull_out", 0.7),
        ("stepped", "detent", 0.35 + 0.8 * hi if dur >= 5 else 0.0),
        ("ease_out", "pull_out", 0.7),
    ]
    if ch in ("VII", "Coda"):
        opts = [o for o in opts if o[0] in ("ease_in_out", "linear", "exp")]
    if dur <= 4:
        opts = [o for o in opts if o[0] in ("ease_out", "linear", "stepped") or o[1] == "pull_out"]
        opts = [(a, b, w * (2.5 if b in ("push_in", "pull_out", "detent") else 0.7)) for a, b, w in opts]

    filtered = []
    for a, b, w in opts:
        ww = w
        if prev_pair and (a, b) == prev_pair:
            ww *= 0.2
        filtered.append((a, b, max(0.001, ww)))
    tot = sum(x[2] for x in filtered)
    r = rng.random() * tot; acc = 0
    for a, b, w in filtered:
        acc += w
        if r <= acc:
            return a, b
    return filtered[0][0], filtered[0][1]

def build_extra_sources(phase, main_c, count, f0, f1):
    """Pick distinct-family, distinct-motif sources for specimen_sheet cells using a separate cell cooldown ledger."""
    out = []
    used_fams = {main_c.family}
    used_motifs = {main_c.motif}
    cand_pool = [c for c in ALL_CANDS if c.kind in ("moss", "archive", "footage", "three", "glsl")]
    # Prioritize chapter-appropriate and varied families
    rng.shuffle(cand_pool)
    cand_pool.sort(key=lambda c: (0 if c.chap == phase.get("ch") else 1, rng.random()))
    for c in cand_pool:
        if len(out) >= count: break
        if c.family in used_fams: continue
        if c.motif in used_motifs and c.motif not in ("abstract",): continue
        if not LED.can_use_cell(c, f0, f1): continue
        out.append((c.kind, c.sid))
        used_fams.add(c.family)
        used_motifs.add(c.motif)
        LED.note_cell_use(c, f0, f1)
    # If strict motif variety left fewer cells, fill remaining with remaining unused-family candidates
    if len(out) < count:
        for c in cand_pool:
            if len(out) >= count: break
            if c.family in used_fams or not LED.can_use_cell(c, f0, f1): continue
            out.append((c.kind, c.sid))
            used_fams.add(c.family)
            LED.note_cell_use(c, f0, f1)
    return out, []

def make_normal_shot(phase, f0, f1, ctx, force_glitch=None, force_text=None, force_framing=None, mosh_chain=None):
    """Create a regular (non-pure-color) shot dict and update ledgers."""
    dur = f1 - f0
    ch = phase.get("ch", "III")
    recent_fams = ctx["last_fams"]

    exclude = set(recent_fams[-3:])
    c = pick_source(phase, f0, f1, exclude_fams=exclude, relax_level=0)
    # Guarantee not equal to immediately previous family
    tries = 0
    while ctx.get("prev_fam") == c.family and tries < 6:
        c = pick_source(phase, f0, f1, exclude_fams=exclude | {ctx.get("prev_fam")}, relax_level=tries % 3)
        tries += 1
    fam = c.family

    framing = force_framing or pick_framing(phase, dur, c, ctx["recent_framings"])
    curve, cmode = pick_curve_and_mode(phase, dur, f0, ctx.get("prev_pair"))

    # Speed: motion sources usually 1.0, occasionally slow-mo (0.5) on long holds or reverse on Ch XI
    src_speed = 1.0
    src_start = 0
    if not c.is_still:
        if dur >= 26 and rng.random() < 0.45:
            src_speed = 0.55
        elif ch == "XI" and c.kind == "footage" and dur >= 8 and rng.random() < 0.35:
            src_speed = -1.0
        else:
            src_speed = rng.choice([0.85, 1.0, 1.0, 1.0, 1.25])
        n_avail = int(getattr(c.obj, "frames", 0) or 0)
        if n_avail > 0:
            max_sp = max(0.2, (n_avail - 6) / float(max(1, dur)))
            if abs(src_speed) > max_sp:
                src_speed = math.copysign(max_sp, src_speed)
        src_start = alloc_src_range(c, dur, src_speed)

    # Grading: paper-bright archive can invert to dark intaglio; dark sources never invert to white fields
    is_paper_archive = (c.kind == "archive" and BG_BRIGHT.get(c.sid, False))
    if c.kind == "archive":
        if is_paper_archive:
            opts_g = ["engrave", "silver", "negative", "verdigris", "amber_oxide"]
            w_g = [3.0, 2.2, 2.8, 1.6, 0.5]
            if framing == "inner_window":
                opts_g.append("natural"); w_g.append(0.5)
        else:
            opts_g = ["natural", "silver", "verdigris"]
            w_g = [2.0, 2.0, 1.6]
        grade = rng.choices(opts_g, weights=w_g)[0]
    elif c.kind == "footage" and c.sid in BLUE_FOOTAGE_IDS:
        grade = rng.choice(["verdigris", "silver"])
    elif c.kind == "footage" and "lava" in c.sid:
        grade = rng.choice(["amber_oxide", "natural"])
    elif c.kind == "footage" and "aurora" in c.sid:
        grade = rng.choice(["verdigris", "silver"])
    else:
        gpool = [g for g in GRADES_BY_CH.get(ch, ["natural"]) if g not in ("negative", "solarize")]
        weights = [1.8 if g == "natural" else (1.4 if g == "verdigris" else 1.0) for g in gpool]
        grade = rng.choices(gpool, weights=weights)[0]
    if c.kind == "archive" and c.sid.endswith("_physarum"):
        grade = rng.choice(["amber_oxide", "silver", "engrave"])

    accent = rng.choice(ACCENTS_BY_CH.get(ch, ["verdigris"]))

    shot = {
        "f0": int(f0), "f1": int(f1),
        "source_kind": c.kind, "source_id": c.sid,
        "family": fam,
        "framing": framing, "curve": curve, "curve_mode": cmode,
        "grade": grade, "accent": accent,
        "src_start": int(src_start), "src_speed": float(src_speed),
        "seed": rng.randint(1, 99999),
        "chapter_label": phase.get("label", ch),
        "glitch": "none",
    }

    # Framing-specific parameters
    if framing == "inner_window":
        shot["inner_ratio"] = round(rng.uniform(0.56, 0.80), 3)
        shot["inner_ar"] = rng.choice([1.6, 1.85, 2.1, 1.33])
        shot["label"] = rng.choice(LEX["codes"])
    elif framing == "triptych":
        ws = sorted([rng.uniform(0.20, 0.42), rng.uniform(0.26, 0.48), rng.uniform(0.18, 0.34)])
        shot["tri_weights"] = [round(w, 3) for w in ws]
        shot["panel_offsets"] = [rng.randint(-18, 18) for _ in range(3)]
        shot["tri_erosion"] = (dur >= 6 and rng.random() < 0.35)
        shot["panel_mode"] = rng.choice(["mixed", "pan_across"])
    elif framing == "specimen_sheet":
        grid = rng.choice([(2, 2), (3, 2), (3, 1), (2, 1)]) if dur >= 8 else (2, 2)
        if dur < 7: grid = (2, 1)
        shot["grid"] = list(grid)
        shot["paper"] = (grade not in ("negative",) and rng.random() < 0.35)
        shot["cell_grade"] = "natural" if shot["paper"] else grade
        shot["label"] = f"FIG.{rng.randint(3, 28)}"
        shot["code"] = rng.choice(LEX["codes"])
        # extra sources for cells (unique families!)
        ncells = grid[0] * grid[1]
        ex_list, ex_meta = build_extra_sources(phase, c, ncells, f0, f1)
        shot["extra_sources"] = ex_list
        # Note: src_start for extra cells handled via sample_frame with shot's src_start + offsets in engine;
        # to make cell families respect non-overlap, we already noted their use in ledger.
    elif framing == "circular_optic":
        shot["optic_r"] = int(rng.uniform(0.32, 0.42) * 544)
        shot["code"] = rng.choice(LEX["codes"])
        if rng.random() < 0.4:
            shot["optic_dx"] = rng.choice([-38, -22, 22, 38])
    elif framing == "negative_strip":
        shot["strip_h"] = rng.randint(320, 380)
    elif framing == "deep_field_trace":
        shot["seed"] = rng.randint(1, 500)

    # Lissajous on melodic harmonic passages (low flatness, moderate harmonic content)
    if shot["framing"] in ("full_bleed_center", "deep_field_trace", "inner_window") and dur >= 10:
        fl = N_FLAT[f0] if f0 < len(N_FLAT) else 0.3
        if fl < 0.45 and rng.random() < 0.22:
            shot["lissajous"] = True
            shot["liss_color"] = rng.choice(["bone", "verdigris", "amber_ember"])
            shot["liss_alpha"] = 0.55

    # Glitch placement driven by spectral flatness (glitch texture) & high band & phase
    hi = N_HI[f0] if f0 < len(N_HI) else 0.3
    flat = N_FLAT[f0] if f0 < len(N_FLAT) else 0.3
    glitch_prob = 0.16 + 0.38 * flat
    if ch in ("VI", "XIII"): glitch_prob += 0.22
    if ch in ("VII", "Coda", "I"): glitch_prob *= 0.35
    if force_glitch is not None:
        shot["glitch"] = force_glitch
        g = force_glitch
    elif rng.random() < glitch_prob and dur >= 3:
        gpool = ["pframe_mosh", "ifdrop_layer", "bayer_lattice", "spot_screen", "field_parity", "droste", "solarize_bleach"]
        gw = [2.0 if ch in ("VI", "XIII") else 0.8,
              1.4 if ch in ("VI", "XIII") else 0.8,
              1.6 if hi > 0.5 else 0.6,
              1.2 if framing in ("circular_optic", "inner_window", "full_bleed_center") else 0.3,
              1.1 if dur >= 8 else 0.0,
              1.5 if ch in ("XI", "VII") else 0.25,
              0.9 if ch in ("XII", "V", "II") else 0.25]
        g = rng.choices(gpool, weights=gw)[0]
        shot["glitch"] = g

    g = shot["glitch"]
    if g == "pframe_mosh":
        # mosh needs a few frames to develop; boost strength with length
        shot["glitch_amt"] = round(rng.uniform(0.86, 0.94) if dur >= 6 else rng.uniform(0.72, 0.86), 3)
        shot["mosh_mode"] = rng.randint(0, 2)
        shot["mosh_reset"] = True if mosh_chain is None else bool(mosh_chain.get("reset", False))
        shot["capture_residual"] = True
    elif g == "ifdrop_layer":
        shot["glitch_amt"] = round(rng.uniform(0.32, 0.62), 3)
        shot["carcass_idx"] = rng.randint(0, 9)
        shot["carcass_start"] = rng.randint(0, 70)
        shot["carcass_blend"] = rng.choice(["screen", "normal"])
    elif g == "bayer_lattice":
        shot["glitch_amt"] = round(rng.uniform(0.45, 0.85), 3)
    elif g == "spot_screen":
        shot["accent"] = rng.choice(["cobalt_oxide", "ochre_rust", "verdigris"])
        shot["mask_shape"] = rng.choice(["circle", "band"])
        shot["screen_ang1"] = rng.choice([15, 30, 45, 75])
    elif g == "field_parity":
        shot["glitch_amt"] = round(rng.uniform(0.55, 0.85), 3)
    elif g == "droste":
        shot["glitch_amt"] = round(rng.uniform(0.55, 0.85), 3)
        shot["mosh_reset"] = False
    elif g == "solarize_bleach":
        shot["glitch_amt"] = round(rng.uniform(0.45, 0.8), 3)

    # Subtle exposure & luma caps
    shot["luma_cap"] = round(rng.uniform(0.27, 0.34), 3)
    if grade == "negative":
        shot["luma_cap"] = 0.25
    if c.kind == "footage" and c.sid in BLUE_FOOTAGE_IDS:
        shot["exposure"] = round(rng.uniform(0.78, 0.94), 3)
    if ch == "Coda":
        shot["luma_cap"] = 0.24

    # Text overlays on image shots: margin_note occasionally on medium/long holds
    if force_text:
        for k, v in force_text.items():
            shot[k] = v
    elif dur >= 18 and rng.random() < 0.22 and not (shot["glitch"] in ("pframe_mosh",)):
        ph = TL.take_phrase()
        if ph:
            shot["text_mode"] = "margin_note"
            shot["text"] = ph
            shot["note_x"] = rng.choice([32, 36, 48])
            shot["note_y"] = rng.choice([26, 544 - 48])

    # Update bookkeeping
    LED.note_use(c, f0, f1)
    ctx["prev_fam"] = fam
    ctx["last_fams"].append(fam)
    ctx["recent_framings"].append(framing)
    ctx["prev_pair"] = (curve, cmode)
    return shot

def make_black_text_shot(f0, f1, text=None, tmode="tiny_center", pure_black=False, phase_label="text"):
    """Pure black / void shot with optional word flash, or 1-4 frame pure black breath."""
    shot = {
        "f0": int(f0), "f1": int(f1),
        "source_kind": "glsl", "source_id": CATALOG["glsl"][0].sid if CATALOG["glsl"] else "glsl_00_0_thin_film",
        "framing": "full_bleed_center", "grade": "natural", "curve": "linear", "curve_mode": "push_in",
        "chapter_label": phase_label, "glitch": "none",
    }
    if pure_black or text is None:
        shot["pure_color"] = [5, 6, 7]
    else:
        shot["black_bg"] = True
        shot["text_mode"] = tmode
        shot["text"] = text
        shot["text_color"] = "bone"
        shot["luma_cap"] = 0.5
    return shot

# ---------------------------------------------------------------------------
# Master timeline assembly
# ---------------------------------------------------------------------------
def build_timeline():
    timeline = []
    ctx = {"last_fams": [], "recent_framings": [], "prev_fam": None, "prev_pair": None}

    def add_shot(s):
        # Ensure contiguous non-overlap
        if timeline:
            prev = timeline[-1]
            assert s["f0"] == prev["f1"], f"Gap/overlap at frame {s['f0']} vs prev end {prev['f1']}"
        assert s["f1"] > s["f0"], f"Non-positive shot {s}"
        timeline.append(s)

    def fill_interval(f_start, f_end, phase, allow_text=True, mosh_bursts=True):
        """Fill [f_start, f_end) with music-aligned shots per phase grammar."""
        cur = f_start
        # phase timing parameters: (p_micro2_4, p_short5_8, p_med9_15, p_long16_28)
        probs = phase.get("dur_probs", [0.30, 0.34, 0.26, 0.10])
        # detect pre-burst run spacing
        next_burst = cur + rng.randint(int(5.0 * FPS), int(8.5 * FPS))

        while cur < f_end - 1:
            rem = f_end - cur
            t_cur = t_of_f(cur)
            hi = N_HI[cur] if cur < len(N_HI) else 0.3
            flat = N_FLAT[cur] if cur < len(N_FLAT) else 0.3

            # Micro-burst cluster: 4-7 tiny shots on 16th/8th grid
            if mosh_bursts and phase.get("bursts", True) and cur >= next_burst and rem >= 30:
                clen_n = rng.randint(4, 7)
                # micro-cluster duration in 16ths: 1 or 2 sixteenths each
                burst_shots = []
                cpos = cur
                chain_active = (rng.random() < 0.6)
                first_in_chain = True
                for bi in range(clen_n):
                    # step size 1 sixteenth (1.89f -> 2f) or 2 sixteenths (4f)
                    step16 = rng.choice([1, 1, 2])
                    # target grid time = next sixteenth after current time
                    k_next = math.ceil((t_of_f(cpos) - T_GRID0) / U16 - 1e-6) + (step16 - 1)
                    t_next = T_GRID0 + k_next * U16
                    nf = f_of_t(t_next)
                    nf = max(cpos + 2, min(cpos + 5, nf))
                    nf = snap_cut(nf, cpos, f_end, min_d=2)
                    if nf <= cpos or nf > f_end - 8:
                        nf = min(f_end, cpos + rng.choice([2, 3, 4]))
                    if nf <= cpos:
                        break
                    # Decide role inside burst
                    r = rng.random()
                    if r < 0.16:
                        # 2-3f pure void breath
                        add_shot(make_black_text_shot(cpos, nf, pure_black=True, phase_label=phase.get("label", "")))
                        ctx["prev_fam"] = "pure_void"
                    elif r < 0.40 and allow_text:
                        mode = rng.choice(["tiny_center", "oversize_crop", "cutout_patch"])
                        if rng.random() < 0.30:
                            txt = TL.take_phrase()
                            tm = "tiny_center"
                        else:
                            txt = TL.take_word(cpos, mode)
                            tm = mode
                        if txt:
                            add_shot(make_black_text_shot(cpos, nf, text=txt, tmode=tm, phase_label=phase.get("label", "")))
                            ctx["prev_fam"] = f"text:{txt}"
                        else:
                            s = make_normal_shot(phase, cpos, nf, ctx,
                                                 force_glitch=("pframe_mosh" if chain_active and bi > 0 else None),
                                                 mosh_chain={"reset": first_in_chain} if chain_active else None)
                            add_shot(s)
                    else:
                        g = "pframe_mosh" if (chain_active and (bi >= clen_n - 3 or rng.random() < 0.55)) else rng.choice(["none", "ifdrop_layer", "bayer_lattice", "none"])
                        mc = None
                        if g == "pframe_mosh" and chain_active:
                            mc = {"reset": first_in_chain}
                            first_in_chain = False
                        s = make_normal_shot(phase, cpos, nf, ctx, force_glitch=g, mosh_chain=mc)
                        add_shot(s)
                    cpos = nf
                    if cpos >= f_end - 6:
                        break
                cur = cpos
                if cur < f_end - 1 and cur >= next_burst:
                    next_burst = cur + rng.randint(int(5.5 * FPS), int(9.5 * FPS))
                continue

            # Regular duration sampling
            pm, ps, pmed, pl = probs
            # Modulate micro prob by onset/flatness energy
            scale_micro = 0.75 + 0.55 * (hi + flat) * 0.5
            probs_local = [pm * scale_micro, ps, pmed, pl]
            cat = rng.choices(["micro", "short", "med", "long"], weights=probs_local)[0]
            if cat == "micro":
                d = rng.choice([2, 3, 3, 4, 4])
            elif cat == "short":
                d = rng.randint(5, 8)
            elif cat == "med":
                d = rng.randint(9, 15)
            else:
                d = rng.randint(16, 28) if phase.get("allow_xl", True) else rng.randint(15, 20)

            # Boundary sync to 16th/8th grid & strong onsets
            target = cur + d
            min_d = 2
            if rng.random() < phase.get("syncopate_prob", 0.16):
                # choose nearby off-grid percussive onset within +-0.35s of target
                near = [f for f in OFFGRID_ONSETS if abs(f - target) <= 9 and cur + 2 <= f <= f_end - 3]
                nf = rng.choice(near) if near else snap_cut(target, cur, f_end, min_d=min_d)
            else:
                nf = snap_cut(target, cur, f_end, min_d=min_d)
            # Avoid non-grid-weak tiny d unless near strong onset
            if nf - cur < 3 and grid_weight.get(nf, 0) < 0.8:
                nf = min(f_end, cur + rng.choice([4, 5, 6]))
            if nf <= cur:
                nf = min(f_end, cur + 2)
            if f_end - nf < 3:
                nf = f_end

            # Occasional 2-4f pure black text flash inserted standalone on a strong grid accent inside long intervals
            # Decide text-flash card BEFORE creating image shot so ledger never records phantom uses
            s = None
            if allow_text and (nf - cur) <= 5 and rng.random() < phase.get("flash_text_prob", 0.14):
                mode = rng.choice(["tiny_center", "oversize_crop", "cutout_patch", "tiny_center"])
                if mode == "tiny_center" and rng.random() < 0.28:
                    txt = TL.take_phrase()
                    tm = "tiny_center"
                else:
                    txt = TL.take_word(cur, mode)
                    tm = mode
                if txt:
                    s = make_black_text_shot(cur, nf, text=txt, tmode=tm, phase_label=phase.get("label", ""))
                    ctx["prev_fam"] = f"text:{txt}"
            if s is None:
                s = make_normal_shot(phase, cur, nf, ctx)
            add_shot(s)
            cur = nf
            if cur < f_end - 1 and cur == f_end - 1:
                timeline[-1]["f1"] = f_end
                cur = f_end
        if cur < f_end:
            # fill tiny leftover by extending previous
            timeline[-1]["f1"] = f_end

    # --- Build structured segments with exact measured musical anchors ---
    # Helper to add full chapter card block
    def add_chapter_card(f0, roman, hold_frames=28):
        add_shot({"f0": int(f0), "f1": int(f0 + hold_frames), "source_kind": "glsl",
                  "source_id": CATALOG["glsl"][0].sid if CATALOG["glsl"] else "x",
                  "text_mode": "chapter", "roman": roman, "framing": "full_bleed_center",
                  "curve": "linear", "grade": "natural", "glitch": "none",
                  "chapter_label": f"CHAPTER {roman}", "luma_cap": 0.5, "grain": 2.5})

    # 1. Intro: 0 -> 456 (19.000s)  [frames 0..11 pure dark opening into first note at 0.46s]
    add_shot(make_black_text_shot(0, 11, pure_black=True, phase_label="INTRO"))
    fill_interval(11, 456, {
        "ch": "I", "label": "Ch I Before the Specimen",
        "dur_probs": [0.14, 0.30, 0.34, 0.22], "bursts": False, "flash_text_prob": 0.06,
    })

    # 2. CHAPTER I card: frames 456-484 (19.000-20.167s, 28f) -> 4f dark breath 484-488 -> 4f anticipation 488-492? Land on 496 (20.667s)
    add_chapter_card(456, "I", 28)
    # 12 frames 484..496 dark pre-impact with 2 micro evidence teases on low exposure then drop at 496
    add_shot(make_normal_shot({"ch": "I", "label": "Pre-impact breath"}, 484, 490, ctx))
    timeline[-1]["exposure"] = 0.28; timeline[-1]["luma_cap"] = 0.09; timeline[-1]["text_mode"] = None
    add_shot(make_black_text_shot(490, 496, pure_black=True, phase_label="Pre-impact breath"))

    # 3. Drop + Sigil landing at frame 496 (20.6667s, PCM -18->-9->-4 dBFS)
    # Phase II until CHAPTER II card at frame 944 (39.333s)
    # Sigil recession arc from 496 to ~720 (30.0s): big sigil 880 shrinking over changing evidence backgrounds
    sigil_widths = [880, 810, 740, 670, 605, 545, 490, 440, 395, 355, 318]
    sigil_frame = 496
    si = 0
    # first impact shot: 7 frames (496-503)
    c = pick_source({"ch": "II"}, 496, 503, exclude_fams=set(), prefer_kind="moss")
    s_first = make_normal_shot({"ch": "II", "label": "Ch II First Resonance"}, 496, 503, ctx,
                               force_text={"text_mode": "sigil", "sigil_w": 900, "sigil_alpha": 0.98},
                               force_framing="full_bleed_center")
    s_first["grade"] = "amber_oxide"; s_first["accent"] = "amber_ember"; s_first["curve"] = "ease_out"
    s_first["bloom"] = 0.26; s_first["luma_cap"] = 0.34
    add_shot(s_first)
    sigil_frame = 503
    sig_idx = 0
    while sigil_frame < 716:
        d = rng.choice([6, 7, 8, 9, 11])
        nf = min(716, snap_cut(sigil_frame + d, sigil_frame, 716, min_d=4))
        if nf <= sigil_frame + 1:
            break
        w = sigil_widths[min(len(sigil_widths)-1, sig_idx)]
        # vary framing of background behind sigil so emblem persists while world changes
        bg_framing = ["inner_window", "circular_optic", "full_bleed_center", "triptych", "deep_field_trace"][sig_idx % 5]
        s = make_normal_shot({"ch": "II", "label": "Ch II First Resonance"}, sigil_frame, nf, ctx,
                             force_text={"text_mode": "sigil", "sigil_w": w, "sigil_alpha": round(0.96 - 0.02*sig_idx, 3)},
                             force_framing=bg_framing)
        # Sigil shots stay clean of heavy glitches so the geometry reads clearly
        if s["glitch"] in ("bayer_lattice", "spot_screen"):
            s["glitch"] = "none"
        s["luma_cap"] = 0.28
        add_shot(s)
        sigil_frame = nf
        sig_idx += 1
    # Clean 8f black breath after sigil vanishes
    add_shot(make_black_text_shot(sigil_frame, sigil_frame + 8, pure_black=True, phase_label="Ch II breath"))
    ctx["prev_fam"] = "pure_void"
    fill_interval(sigil_frame + 8, 944, {
        "ch": "II", "label": "Ch II First Resonance",
        "dur_probs": [0.30, 0.36, 0.25, 0.09], "bursts": True, "flash_text_prob": 0.18,
    })

    # 4. CHAPTER II card at frames 944-972 (39.333-40.500s) matching reference card position + dark bridge 972-981, impact 981 (40.875s)
    add_chapter_card(944, "II", 28)
    # Dark bridge: 2f dim negative glint + 7f near-black interior (972-974, 974-981)
    c = pick_source({"ch": "III"}, 972, 974, exclude_fams=set(), prefer_kind="glsl")
    s_b1 = make_normal_shot({"ch": "III"}, 972, 974, ctx, force_glitch="none", force_framing="circular_optic")
    s_b1["exposure"] = 0.35; s_b1["luma_cap"] = 0.10
    add_shot(s_b1)
    c = pick_source({"ch": "III"}, 974, 981, exclude_fams={ctx["prev_fam"]}, prefer_kind="moss")
    s_b2 = make_normal_shot({"ch": "III"}, 974, 981, ctx, force_glitch="none", force_framing="inner_window")
    s_b2["exposure"] = 0.32; s_b2["luma_cap"] = 0.10
    add_shot(s_b2)

    # 5. Main run Ch III -> Ch VI: impact at 981 (40.875s) to CHAPTER III card at 2876 (119.833s)
    # Boundaries: III 40.875 (981), IV 58.07 (1394), V 78.28 (1879), VI 103.54 (2485)
    # Sub-phases use 3-5f micro black breaths or tiny roman numerals at internal boundaries
    def roman_boundary(f_frame, roman):
        # 4f pure black breath + 3f tiny roman? Total 6 frames centered on boundary
        a = f_frame - 3
        if timeline and timeline[-1]["f1"] == a:
            add_shot(make_black_text_shot(a, a + 3, pure_black=True, phase_label=f"Ch {roman} cut"))
            add_shot(make_black_text_shot(a + 3, f_frame + 2, text=roman, tmode="tiny_center", phase_label=f"Ch {roman} marker"))
            return f_frame + 2
        return f_frame

    # Ch III: 981 -> 1391 (58.07s)
    fill_interval(981, 1391, {
        "ch": "III", "label": "Ch III Venation", "dur_probs": [0.33, 0.36, 0.24, 0.07],
        "bursts": True, "flash_text_prob": 0.18,
    })
    b_next = roman_boundary(1394, "IV")
    fill_interval(b_next, 1876, {
        "ch": "IV", "label": "Ch IV Pelagic Apparition", "dur_probs": [0.26, 0.34, 0.29, 0.11],
        "bursts": True, "flash_text_prob": 0.13,
    })
    b_next = roman_boundary(1879, "V")
    fill_interval(b_next, 2482, {
        "ch": "V", "label": "Ch V Eclipse Survey", "dur_probs": [0.31, 0.35, 0.25, 0.09],
        "bursts": True, "flash_text_prob": 0.16,
    })
    b_next = roman_boundary(2485, "VI")
    fill_interval(b_next, 2876, {
        "ch": "VI", "label": "Ch VI Signal Schism", "dur_probs": [0.39, 0.35, 0.20, 0.06],
        "bursts": True, "flash_text_prob": 0.21, "syncopate_prob": 0.26,
    })

    # 6. CHAPTER III card: frames 2876-2904 (119.833-121.000s, 28f) before Sub-bass Crypt drop
    add_chapter_card(2876, "III", 28)

    # 7. Ch VII Sub-bass Crypt (121.0s -> 141.43s = frames 2904 -> 3394)
    # Reference long dark holds: 108f (4.5s) dark hold right on the drop-off!
    crypt_holds = [
        (2904, 3012, "pull_out", "ease_in_out", 0.44, "obsidian"),  # 4.5s long dark hold (mirrors ref 121f hold)
        (3012, 3084, "push_in", "ease_out", 0.58, "bell"),          # 72f sub-bass pulse
        (3084, 3192, "pull_out", "ease_in_out", 0.40, "ferro"),     # 108f second long hold
        (3192, 3240, "push_in", "ease_out", 0.62, "obsidian"),
        (3240, 3336, "orbit", "ease_in_out", 0.46, "bell"),         # 96f third dark hold
        (3336, 3394, "push_in", "ease_in", 0.65, "fossil"),         # pre-return rise
    ]
    crypt_ph = {"ch": "VII", "label": "Ch VII Sub-bass Crypt", "dur_probs": [0.0, 0.1, 0.3, 0.6], "bursts": False}
    for (a, b, cm, cv, expv, mot) in crypt_holds:
        # align to nearest percussive onset within +-3 frames for first frame
        add_c = 0
        s = make_normal_shot(crypt_ph, a, b, ctx, force_framing=("inner_window" if (b-a) < 80 else "full_bleed_center"))
        s["curve"] = cv; s["curve_mode"] = cm; s["exposure"] = expv; s["exposure_end"] = min(1.0, expv + 0.10)
        s["luma_cap"] = 0.13
        # Long phrase margin note on 3 of these holds (readable if you lean in)
        if (b - a) >= 56 and rng.random() < 0.85:
            ph = TL.take_phrase()
            if ph:
                s["text_mode"] = "margin_note"; s["text"] = ph
                s["note_x"] = 38; s["note_y"] = 26
        if (a - 3012) in (0,) or a == 3084:
            s["glitch"] = "droste"; s["glitch_amt"] = 0.5
        add_shot(s)

    # 8. Ch VIII -> Ch XI: 3394 (141.43s) to CHAPTER IV card at frame 4697 (195.708s)
    # VIII 141.43 (3394), IX 156.59 (3758), X 176.80 (4243), XI starts 197.01 (4728, after card IV at 195.708-196.875)
    b_next = roman_boundary(3394, "VIII")
    fill_interval(b_next, 3755, {
        "ch": "VIII", "label": "Ch VIII Mycelial Corridor", "dur_probs": [0.25, 0.37, 0.28, 0.10],
        "bursts": True, "flash_text_prob": 0.13,
    })
    b_next = roman_boundary(3758, "IX")
    fill_interval(b_next, 4240, {
        "ch": "IX", "label": "Ch IX Neural Archipelago", "dur_probs": [0.32, 0.36, 0.24, 0.08],
        "bursts": True, "flash_text_prob": 0.17,
    })
    b_next = roman_boundary(4243, "X")
    fill_interval(b_next, 4697, {
        "ch": "X", "label": "Ch X Orrery Theatre", "dur_probs": [0.24, 0.36, 0.29, 0.11],
        "bursts": True, "flash_text_prob": 0.12,
    })

    # 9. CHAPTER IV card: frames 4697-4725 (195.708-196.875s, 28f), 3f dark breath to 4728 (197.00s Ch XI start)
    add_chapter_card(4697, "IV", 28)
    add_shot(make_black_text_shot(4725, 4728, pure_black=True, phase_label="Ch XI pre-breath"))

    # Ch XI Reverse Palimpsest: 4728 -> 5516 (229.833s)
    fill_interval(4728, 5516, {
        "ch": "XI", "label": "Ch XI Reverse Palimpsest", "dur_probs": [0.27, 0.34, 0.28, 0.11],
        "bursts": True, "flash_text_prob": 0.15,
    })

    # 10. Ch XII Chalk Meridian: 5516 (229.833s) -> 5771 (240.458s collapse), progressive brightening then 3f chalk flash
    cur = 5516
    while cur < 5768:
        # shorten durations as we approach collapse
        prog = (cur - 5516) / (5768 - 5516)
        d_lo = int(14 - 8 * prog); d_hi = int(24 - 14 * prog)
        d = rng.randint(max(3, d_lo), max(5, d_hi))
        nf = snap_cut(cur + d, cur, 5768, min_d=3)
        if 5768 - nf < 4: nf = 5768
        if nf <= cur: nf = min(5768, cur + 4)
        s = make_normal_shot({"ch": "XII", "label": "Ch XII Chalk Meridian"}, cur, nf, ctx)
        exp0 = 0.78 + 0.55 * prog
        exp1 = exp0 + 0.12
        s["exposure"] = round(exp0, 3); s["exposure_end"] = round(min(1.45, exp1), 3)
        s["allow_bright"] = True
        s["luma_cap"] = round(0.30 + 0.25 * prog, 3)
        s["bloom"] = round(0.18 + 0.16 * prog, 3)
        if prog > 0.55:
            s["grade"] = rng.choice(["silver", "natural", "negative"])
        add_shot(s)
        cur = nf
    # 3 frames pure chalk aperture flash right before collapse at frame 5771 (240.458s)
    add_shot({"f0": 5768, "f1": 5771, "pure_color": [241, 239, 233], "source_kind": "glsl",
              "source_id": CATALOG["glsl"][0].sid, "framing": "full_bleed_center", "curve": "linear",
              "grade": "natural", "glitch": "none", "chapter_label": "Ch XII Chalk Flash"})

    # 11. Collapse pocket (240.458s frame 5771 -> storm impact frame 5840 = 243.333s)
    # dark broken fragments with two micro-black breaths on PCM dips (frame 5802 = 241.75s, frame 5819 = 242.458s)
    collapse_cuts = [5771, 5777, 5784, 5792, 5798, 5802, 5806, 5811, 5815, 5819, 5822, 5827, 5831, 5835, 5840]
    for i in range(len(collapse_cuts) - 1):
        a, b = collapse_cuts[i], collapse_cuts[i + 1]
        if a in (5802, 5819) or a == 5835:
            add_shot(make_black_text_shot(a, b, pure_black=True, phase_label="Ch XII collapse breath"))
            ctx["prev_fam"] = "pure_void"
        else:
            s = make_normal_shot({"ch": "XIII", "label": "Ch XIII Pre-collapse shards"}, a, b, ctx)
            s["exposure"] = 0.48; s["luma_cap"] = 0.15
            add_shot(s)

    # 12. CHAPTER V card before Coda: place at end of storm (frame 6806 -> 6834 = 283.583-284.75s), Coda starts at 6847 (285.29s)
    # Storm runs 5840 (243.333s) -> 6806 (283.583s)
    fill_interval(5840, 6806, {
        "ch": "XIII", "label": "Ch XIII Entropy & Ash", "dur_probs": [0.38, 0.35, 0.20, 0.07],
        "bursts": True, "flash_text_prob": 0.19, "syncopate_prob": 0.24,
    })
    add_chapter_card(6806, "V", 28)
    # bridge 6834 -> 6847 (13f) dark decaying ember hold
    s = make_normal_shot({"ch": "Coda", "label": "Coda pre-bridge"}, 6834, 6847, ctx, force_framing="inner_window")
    s["exposure"] = 0.42; s["exposure_end"] = 0.28; s["luma_cap"] = 0.11; s["grade"] = "silver"
    add_shot(s)

    # 13. Coda Reverb Null: 6847 (285.29s) -> 7080 (295.00s exact start of digital silence) -> 7180 pure black
    coda_cuts = [6847, 6904, 6952, 6980, 7008, 7044, 7080]
    coda_specs = [
        # (exposure0, exposure1, framing, cm, cv, text_mode, text, optic_r)
        (0.72, 0.50, "full_bleed_center", "pull_out", "ease_in_out", None, None, 0),
        (0.50, 0.36, "inner_window", "pull_out", "ease_out", None, None, 0),
        (0.0, 0.0, "black", "linear", "linear", "tiny_center", "SILENTROOM — ANGEL ECHO", 0),
        (0.0, 0.0, "black", "linear", "linear", "tiny_center", "残光圣物匣 · RELIQUARY", 0),
        (0.36, 0.20, "circular_optic", "pull_out", "ease_in_out", None, None, 128),
        (0.20, 0.04, "circular_optic", "pull_out", "ease_in_out", None, None, 72),
    ]
    for i in range(len(coda_cuts) - 1):
        a, b = coda_cuts[i], coda_cuts[i + 1]
        sp = coda_specs[i]
        if sp[2] == "black":
            add_shot(make_black_text_shot(a, b, text=sp[6], tmode=sp[5], phase_label="Coda credits"))
        else:
            ph_coda = {"ch": "Coda", "label": "Coda Reverb Null"}
            s = make_normal_shot(ph_coda, a, b, ctx, force_framing=sp[2], force_glitch="none")
            s["curve"] = sp[4]; s["curve_mode"] = sp[3]
            s["exposure"] = sp[0]; s["exposure_end"] = sp[1]; s["luma_cap"] = 0.14
            s["grade"] = "silver"
            if sp[2] == "circular_optic":
                s["optic_r"] = sp[7]
            add_shot(s)
    # Pure black through digital silence to end 7180
    add_shot({"f0": 7080, "f1": N_FRAMES, "pure_color": [0, 0, 0], "source_kind": "glsl",
              "source_id": CATALOG["glsl"][0].sid, "framing": "full_bleed_center", "curve": "linear",
              "grade": "natural", "glitch": "none", "chapter_label": "Digital Silence"})

    assert timeline[0]["f0"] == 0 and timeline[-1]["f1"] == N_FRAMES
    for i in range(1, len(timeline)):
        assert timeline[i]["f0"] == timeline[i-1]["f1"], f"Non-contiguous at {i}"
    return timeline

# Post-pass: cross-shot pframe_mosh chains on consecutive normal shots in Ch VI/XI/XIII & safety cleanup
def postprocess(timeline):
    rng2 = random.Random(SEED + 77)
    # Remove stale extra_sources src_start mismatch not needed (engine handles), ensure all referenced IDs exist
    valid_motion = set(eng_tmp.motion_by_id.keys())
    valid_moss = {m["id"] for m in eng_tmp.moss}
    valid_arch = {a["id"] for a in eng_tmp.archive}

    for s in timeline:
        k, sid = s["source_kind"], s["source_id"]
        if s.get("pure_color") is not None or s.get("black_bg"):
            # still keep valid source_id for engine lookup
            if k not in ("moss", "archive") and sid not in valid_motion:
                if eng_tmp.motion_lists["glsl"]:
                    s["source_kind"] = "glsl"; s["source_id"] = eng_tmp.motion_lists["glsl"][0].id
            continue
        ok = (k == "moss" and sid in valid_moss) or (k == "archive" and sid in valid_arch) or (sid in valid_motion)
        if not ok:
            g0 = eng_tmp.motion_lists["glsl"][0]
            s["source_kind"] = "glsl"; s["source_id"] = g0.id; s["family"] = f"glsl:{g0.name}"

    # Cross-shot mosh chains: find runs of >=3 consecutive 3-7f full/window shots in VI/XIII/IX and bind 2-3 of them into one mosh smear
    i = 0
    chain_count = 0
    while i < len(timeline):
        s = timeline[i]
        chlab = s.get("chapter_label", "")
        if any(k in chlab for k in ("Signal Schism", "Entropy & Ash", "Neural Archipelago", "First Resonance")) and s.get("text_mode") is None and not s.get("black_bg") and s.get("pure_color") is None and s.get("framing") in ("full_bleed_center", "inner_window", "circular_optic", "deep_field_trace"):
            # find a run of 2-3 normal shots each 3-11 frames
            j = i
            run = []
            while j < len(timeline) and len(run) < 3:
                sj = timeline[j]
                if sj.get("text_mode") or sj.get("black_bg") or sj.get("pure_color") is not None:
                    break
                if 3 <= sj["f1"] - sj["f0"] <= 11 and sj["framing"] in ("full_bleed_center", "inner_window", "circular_optic", "deep_field_trace"):
                    run.append(sj); j += 1
                else:
                    break
            if len(run) >= 2 and rng2.random() < 0.42:
                for k, sj in enumerate(run):
                    sj["glitch"] = "pframe_mosh"
                    sj["glitch_amt"] = round(rng2.uniform(0.84, 0.93), 3)
                    sj["mosh_reset"] = (k == 0)
                    sj["mosh_mode"] = k % 3
                    sj["text_mode"] = None
                chain_count += 1
                i = j
                continue
        i += 1
    return chain_count

def validate_and_report(timeline):
    durations = [s["f1"] - s["f0"] for s in timeline]
    bins = {"1-2f": 0, "3-4f": 0, "5-8f": 0, "9-15f": 0, "16-31f": 0, "32f+": 0}
    for d in durations:
        if d <= 2: bins["1-2f"] += 1
        elif d <= 4: bins["3-4f"] += 1
        elif d <= 8: bins["5-8f"] += 1
        elif d <= 15: bins["9-15f"] += 1
        elif d <= 31: bins["16-31f"] += 1
        else: bins["32f+"] += 1

    fam_uses = collections.Counter()
    moss_uses = collections.Counter()
    arch_uses = collections.Counter()
    pair_texts = collections.Counter()
    phrases_seen = collections.Counter()
    frams = collections.Counter(); grades = collections.Counter(); curves = collections.Counter()
    glitches = collections.Counter()

    # Reconstruct ledger adjacency violations from final rendered shots (main source only)
    last_fam_time = {}
    min_gap_by_kind = {}
    close_repeats = 0
    for s in timeline:
        dur = s["f1"] - s["f0"]
        t = t_of_f(s["f0"])
        fam = s.get("family")
        if fam and s.get("pure_color") is None and not s.get("black_bg") and s.get("text_mode") not in ("chapter", "tiny_center", "oversize_crop", "cutout_patch"):
            if fam in last_fam_time:
                dt = t - last_fam_time[fam]
                kind = s["source_kind"]
                if dt < FAM_RULES[kind]["sec"] * 0.8:
                    close_repeats += 1
            last_fam_time[fam] = t
            fam_uses[fam] += 1
            if s["source_kind"] == "moss": moss_uses[s["source_id"]] += 1
            if s["source_kind"] == "archive": arch_uses[s["source_id"]] += 1

        frams[s.get("framing", "black")] += 1
        grades[s.get("grade", "none")] += 1
        curves[f"{s.get('curve')}|{s.get('curve_mode')}"] += 1
        glitches[s.get("glitch", "none")] += 1

        tm = s.get("text_mode")
        txt = s.get("text")
        if txt:
            pair_texts[(txt, tm)] += 1
            is_long = (tm == "margin_note") or any(ord(ch) > 0x2E7F for ch in txt) or len(txt.split()) >= 2 or (txt not in ALL_WORDS and txt.isupper() is False)
            if txt not in ("SILENTROOM — ANGEL ECHO", "残光圣物匣 · RELIQUARY"):
                if is_long:
                    phrases_seen[txt] += 1

    report = {
        "total_shots": len(timeline),
        "total_frames": sum(durations),
        "duration_seconds": N_FRAMES / FPS,
        "duration_bins": bins,
        "median_shot_frames": float(np.median(durations)),
        "mean_shot_frames": round(float(np.mean(durations)), 2),
        "close_family_repeats_vs_rule": close_repeats,
        "max_moss_uses_main": max(moss_uses.values()) if moss_uses else 0,
        "moss_distinct_used_main": len(moss_uses),
        "max_archive_uses_main": max(arch_uses.values()) if arch_uses else 0,
        "archive_distinct_used_main": len(arch_uses),
        "repeated_word_mode_pairs": {f"{k[0]}|{k[1]}": v for k, v in pair_texts.items() if v > 1},
        "repeated_phrases": {k: v for k, v in phrases_seen.items() if v > 1},
        "framing_counts": frams,
        "grade_counts": grades,
        "curve_counts": curves,
        "glitch_counts": glitches,
        "distinct_families_main": len(fam_uses),
    }
    # Compute 16th grid adherence of cuts (exact same metric as reference 80.5% within +-30ms of 16th grid)
    cut_frames = [s["f0"] for s in timeline[1:]]
    hits30 = 0
    for f in cut_frames:
        t = f / FPS
        k = round((t - T_GRID0) / U16)
        dg = abs(t - (T_GRID0 + k * U16))
        if dg * 1000 <= 30.0:
            hits30 += 1
    report["cuts_on_16th_grid_within_30ms_pct_ref80_5"] = round(100.0 * hits30 / max(1, len(cut_frames)), 1)
    return report

if __name__ == "__main__":
    tl = build_timeline()
    chains = postprocess(tl)
    rep = validate_and_report(tl)
    rep["cross_shot_mosh_chains"] = chains

    # Save storyboard JSON (pure serializable)
    with open(os.path.join(OUT_DIR, "shots_full.json"), "w", encoding="utf-8") as f:
        json.dump(tl, f, ensure_ascii=False, indent=1)
    with open(os.path.join(OUT_DIR, "storyboard_report.json"), "w", encoding="utf-8") as f:
        json.dump(rep, f, ensure_ascii=False, indent=2, default=str)
    print(json.dumps(rep, ensure_ascii=False, indent=2, default=str))
