# -*- coding: utf-8 -*-
"""Offline MV frame engine: unified frame sources, tokens, framing, typography, glitch and optical finish."""
import os, math, json, glob, random, hashlib, re
from collections import OrderedDict
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFilter
import librosa

from gfx_tokens import (
    TOKENS, _hex, load_font, draw_tracked, make_sigil, chapter_card_layer,
    word_flash_layer, lissajous_overlay, text_rgba_cached
)
from datamosh_engine import PFrameMosh, bayer_dither, spot_plate_screen, BAYER8

from pathlib import Path
PROJ = str(Path(__file__).resolve().parents[1])
AUDIO_PATH = os.path.join(os.path.dirname(PROJ), "Silentroom - Angel Echo.mp3")

CURVES = {
    "linear": lambda u: u,
    "ease_in": lambda u: u**2.2,
    "ease_out": lambda u: 1.0-(1.0-u)**3,
    "ease_in_out": lambda u: 0.5-0.5*math.cos(math.pi*u),
    "exp": lambda u: 1.0-math.exp(-3.5*u),
}

ARCHIVE_BLACKLIST_TAGS = set()
ARCHIVE_BLACKLIST_IDS = ['025_diatoms', '026_diatoms', '030_insect_wings', '033_insect_wings', '035_butterfly_scales', '045_astrolabes', '073_ferrofluids', '074_ferrofluids', '075_ferrofluids', '076_ferrofluids', '077_ferrofluids', '082_nautilus_ammonite', '083_nautilus_ammonite', '084_nautilus_ammonite', '085_coral_skeleton', '086_coral_skeleton', '090_lichens', '095_physarum', '097_mycelium', '102_salt_flats', '103_salt_flats', '104_salt_flats', '105_river_deltas', '106_river_deltas', '107_river_deltas', '108_nebulae_hubble', '109_nebulae_hubble', '110_nebulae_hubble']

def ease(u, mode):
    u = max(0.0, min(1.0, float(u)))
    if mode == "stepped":
        return math.floor(u*4.0)/4.0
    f = CURVES.get(mode, CURVES["linear"])
    return float(f(u))

class MotionItem:
    def __init__(self, rec, kind, default_ch="ALL"):
        self.id = rec.get("id") or os.path.basename(rec["npy_path"] if "npy_path" in rec else rec["path"])[:-4]
        self.kind = kind  # footage, three, glsl, blender, carcass
        self.name = rec.get("name", self.id)
        self.path = rec.get("npy_path") or rec.get("path")
        self.meta = rec
        self.chapter = rec.get("chapter", default_ch)
        self._mm = None
        self.frames = int(rec.get("frames") or rec.get("local_frames") or 0)
        self.w = int(rec.get("w") or 768)
        self.h = int(rec.get("h") or 432)
    def mm(self):
        if self._mm is None:
            self._mm = np.load(self.path, mmap_mode="r")
            self.frames = self._mm.shape[0]
            self.h, self.w = self._mm.shape[1:3]
        return self._mm
    def get(self, idx):
        arr = self.mm()
        i = int(max(0, min(arr.shape[0]-1, idx)))
        return np.array(arr[i])

class Engine:
    def __init__(self, W=1280, H=544, seed=19095):
        self.W, self.H = W, H
        self.rng = np.random.default_rng(seed)
        self.tokens = json.load(open(os.path.join(PROJ,"design","design_tokens.json"),encoding="utf-8"))
        z = np.load(os.path.join(PROJ,"analysis","curves_24fps.npz"))
        self.curves = {k:z[k] for k in z.files}
        self.fps = 24.0
        self.structure = json.load(open(os.path.join(PROJ,"analysis","music_structure.json"),encoding="utf-8"))
        self.lexicon = self.tokens["lexicon"]

        # stereo PCM for true Lissajous
        y_st, sr_st = librosa.load(AUDIO_PATH, sr=22050, mono=False)
        if y_st.ndim == 1:
            y_st = np.vstack([y_st, y_st])
        self.stereo = y_st.T.astype(np.float32)
        self.sr_st = sr_st

        # Precomputed vignette
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        r = np.sqrt(((xx-W/2)/(W*0.62))**2 + ((yy-H/2)/(H*0.72))**2)
        self.vignette = np.clip(1.0 - 0.28*np.clip(r-0.35,0,1)**1.6, 0.55, 1.0)[:,:,None].astype(np.float32)

        self.stills_cache = OrderedDict()
        self.stills_max = 22
        self.motion_by_id = {}
        self.moss = []       # dicts {id,path,meta}
        self.archive = []
        self.motion_lists = {"footage":[], "three":[], "glsl":[], "blender":[], "carcass":[]}
        self._scan_assets()

        self.mosh = PFrameMosh(W,H,seed=seed)
        self.prev_frame = None
        self.prev2_frame = None
        self.prev_residual = None
        self.sigil_cache = {}

    def _scan_assets(self):
        jobs = {j["id"]:j for j in json.load(open(os.path.join(PROJ,"comfy","moss_jobs.json"),encoding="utf-8"))}
        for p in sorted(glob.glob(os.path.join(PROJ,"assets","moss","*.png"))):
            jid=os.path.basename(p)[:-4]
            m=jobs.get(jid,{})
            self.moss.append({"id":jid,"path":p,"meta":m,"chapter":(m.get("chapter_tag") or "X").split("_")[-1]})

        arch_manifest_path=os.path.join(PROJ,"assets","archive_stills","manifest.json")
        if os.path.exists(arch_manifest_path):
            for r in json.load(open(arch_manifest_path,encoding="utf-8")):
                r["path"]=os.path.join(os.path.dirname(PROJ),r["path"])
                if r["id"] not in ARCHIVE_BLACKLIST_IDS and os.path.exists(r["path"]):
                    self.archive.append(r)
        else:
            for p in sorted(glob.glob(os.path.join(PROJ,"assets","archive_stills","[0-9][0-9][0-9]_*.jpg"))):
                if "_thumb" in p: continue
                iid=os.path.basename(p)[:-4]
                if iid in ARCHIVE_BLACKLIST_IDS: continue
                self.archive.append({"id":iid,"path":p,"chapter":"ALL","license":"see manifest","title":iid})

        def load_manifest(path, kind):
            if not os.path.exists(path): return
            try:
                data=json.load(open(path,encoding="utf-8"))
            except Exception:
                return
            for rec in data:
                for key in ("path","npy_path"):
                    if rec.get(key):rec[key]=os.path.join(os.path.dirname(PROJ),rec[key])
                p=rec.get("npy_path") or rec.get("path")
                if not p or not os.path.exists(p): continue
                mi=MotionItem(rec,kind)
                if mi.frames<=0: continue
                self.motion_by_id[mi.id]=mi
                self.motion_lists[kind].append(mi)

        bl_path = os.path.join(PROJ,"assets","motion_blacklist.json")
        bl_set = set(json.load(open(bl_path,encoding="utf-8"))) if os.path.exists(bl_path) else set()
        load_manifest(os.path.join(PROJ,"assets","motion_clips","motion_manifest.json"),"footage")
        # NASA candidates visually rejected; apply curated blacklist on manifest-loaded items
        for k in list(self.motion_by_id.keys()):
            if k in bl_set or k.startswith("nasa_"):
                mi = self.motion_by_id.pop(k)
                if mi in self.motion_lists.get(mi.kind,[]):
                    self.motion_lists[mi.kind].remove(mi)
        # Also include any finished motion clip memmaps not yet in manifest
        known_paths = {m.path for m in self.motion_lists["footage"]}
        for npy_p in sorted(glob.glob(os.path.join(PROJ,"assets","motion_clips","*.npy"))):
            cid = os.path.basename(npy_p)[:-4]
            if npy_p in known_paths or cid in bl_set: continue
            tag = cid.split("_")[0]
            ch_map = {"jellyfish":"IV","coral":"IV","ink":"IV","fungus":"VIII","clouds":"V","lightning":"IX","pendulum":"X","telescope":"V","water":"I","flame":"VII","murmuration":"IX","aurora":"V","salv":"VIII"}
            if cid.startswith("nasa_"): continue
            mi = MotionItem({"id":cid,"npy_path":npy_p,"chapter":ch_map.get(tag,"ALL"),"tag":tag,"title":cid}, "footage")
            self.motion_by_id[mi.id]=mi
            self.motion_lists["footage"].append(mi)
        load_manifest(os.path.join(PROJ,"assets","three_worlds","manifest.json"),"three")
        load_manifest(os.path.join(PROJ,"assets","glsl_worlds","manifest.json"),"glsl")
        load_manifest(os.path.join(PROJ,"assets","blender_worlds","manifest.json"),"blender")
        # carcass both real ifdrop and old carcass
        load_manifest(os.path.join(PROJ,"assets","datamosh_ifdrop","manifest.json"),"carcass")

    def cur(self, key, frame_idx):
        arr = self.curves.get(key)
        if arr is None: return 0.0
        i = max(0, min(len(arr)-1, int(frame_idx)))
        return float(arr[i])

    def family_of(self, source_kind, obj):
        if source_kind == "motion":
            mi = obj
            if mi.kind == "glsl":
                return "glsl:" + mi.name
            # strip trailing window letter a/b for footage so two windows from same raw video share family
            base = re.sub(r"[ab]$", "", mi.id)
            return "motion:" + base
        return source_kind + ":" + obj["id"]

    def chapter_info(self, t):
        for c in self.tokens["chapter_color_story"]:
            if c["range"][0] <= t < c["range"][1]:
                return c
        return self.tokens["chapter_color_story"][-1]

    def load_still(self, item):
        p = item["path"]
        if p in self.stills_cache:
            im = self.stills_cache.pop(p)
            self.stills_cache[p] = im
            return im
        pil = Image.open(p).convert("RGB")
        # upscale/store up to 1680 wide preserving ratio for crisp pan
        maxw = 1680
        if pil.width > maxw or pil.width < 1100:
            nw = maxw
            nh = max(1, int(pil.height * maxw / pil.width))
            pil = pil.resize((nw, nh), Image.Resampling.LANCZOS)
        arr = np.asarray(pil).astype(np.uint8)
        self.stills_cache[p] = arr
        while len(self.stills_cache) > self.stills_max:
            self.stills_cache.popitem(last=False)
        return arr

    def sample_frame(self, source_ref, frame_idx, u, shot_frames, curve="linear", curve_mode="push_in", src_start=0, src_speed=1.0, extra_scale=1.0, pan_jitter=0.0):
        """source_ref is ('moss', item), ('archive', item), or ('motion', MotionItem)."""
        kind, obj = source_ref
        e = ease(u, curve)
        W, H = self.W, self.H
        if kind in ("moss", "archive"):
            full = self.load_still(obj)
            sh, sw = full.shape[:2]
            seed = int(hashlib.md5(f"{obj['id']}|{frame_idx//max(1,shot_frames)}|{src_start}".encode()).hexdigest()[:8],16)
            rng = random.Random(seed)
            cx0 = sw*0.5 + rng.uniform(-0.06,0.06)*sw
            cy0 = sh*0.5 + rng.uniform(-0.04,0.04)*sh
            if curve_mode == "push_in":
                sc0, sc1 = 1.02, 1.27
            elif curve_mode == "pull_out":
                sc0, sc1 = 1.30, 1.03
            elif curve_mode == "truck_right":
                sc0, sc1 = 1.18, 1.22
            elif curve_mode == "truck_left":
                sc0, sc1 = 1.22, 1.16
            elif curve_mode == "crane_up":
                sc0, sc1 = 1.15, 1.26
            elif curve_mode == "orbit":
                sc0, sc1 = 1.18, 1.25
            elif curve_mode == "detent":
                sc0, sc1 = 1.0, 1.62
            else:
                sc0, sc1 = 1.06, 1.12
            sc = (sc0 + (sc1-sc0)*e) * extra_scale
            # target aspect window inside source
            aspect = W/H
            win_h = sh / sc
            win_w = win_h * aspect
            if win_w > sw:
                win_w = sw*0.96; win_h = win_w/aspect
            if curve_mode == "truck_right":
                dx = (-0.14 + 0.28*e)*sw
            elif curve_mode == "truck_left":
                dx = (0.14 - 0.28*e)*sw
            else:
                dx = math.sin(seed%17)*0.05*sw*(e-0.5)
            if curve_mode == "crane_up":
                dy = (0.12 - 0.24*e)*sh
            else:
                dy = math.cos(seed%23)*0.04*sh*(e-0.5)
            dx += pan_jitter * math.sin(frame_idx*0.7)
            cx = max(win_w/2, min(sw-win_w/2, cx0+dx))
            cy = max(win_h/2, min(sh-win_h/2, cy0+dy))
            roll = (u-0.5)*2.6 if curve_mode=="orbit" else math.sin(seed)*0.4
            src_cx = cx / sw * W
            src_cy = cy / sh * H
            # Map full source resized? Use warpAffine directly with source->dest mapping in pixels
            s_per_d = win_w / W
            M = cv2.getRotationMatrix2D((cx, cy), roll, 1.0/s_per_d)
            M[0,2] += W/2 - cx/s_per_d*0 # compute translation below explicitly
            # cleaner matrix: dst = (src - center)/s_per_d + center_d with rotation
            ca, sa = math.cos(math.radians(roll)), math.sin(math.radians(roll))
            A = 1.0/s_per_d
            a00, a01 = A*ca, -A*sa
            a10, a11 = A*sa,  A*ca
            tx = W/2 - (a00*cx + a01*cy)
            ty = H/2 - (a10*cx + a11*cy)
            M = np.array([[a00,a01,tx],[a10,a11,ty]],dtype=np.float32)
            interp = cv2.INTER_LANCZOS4 if kind=="moss" else cv2.INTER_LINEAR
            out = cv2.warpAffine(full, M, (W,H), flags=interp, borderMode=cv2.BORDER_REFLECT_101)
            return out

        # motion source
        mi = obj
        n = mi.frames
        span = max(1, int(shot_frames * max(0.25, abs(src_speed))))
        max_start = max(0, n - span - 1)
        s0 = int(src_start)
        if max_start > 0:
            s0 = s0 % (max_start+1) if src_speed >= 0 else max(0, min(max_start, s0))
        else:
            s0 = 0
        # play progress linearly by default to preserve physical motion, with gentle curve modulation if requested
        p = u if curve == "linear" else (0.35*u + 0.65*e)
        if src_speed >= 0:
            idxf = s0 + p * span
        else:
            idxf = s0 + (1.0 - p) * span
        idx = int(math.floor(idxf))
        base = mi.get(idx)
        bh,bw = base.shape[:2]
        sc = extra_scale * (1.02 + 0.10*e) if curve_mode in ("push_in","orbit") else extra_scale*(1.10 - 0.08*e)
        if curve_mode == "detent":
            sc = extra_scale * (1.0 + 0.35*e)
        sc = max(1.0, sc)
        ox = (1 if curve_mode=="truck_right" else 0)*(e-0.5)*0.12 + (1 if curve_mode=="truck_left" else 0)*(0.5-e)*0.12
        oy = (0.5-e)*0.08 if curve_mode=="crane_up" else 0.0
        # Single affine map from source pixels directly to canvas
        base_unit = max(W/bw, H/bh)
        A = base_unit / sc
        # source center corresponding to canvas center
        cx = bw/2 + ox*bw
        cy = bh/2 + oy*bh
        M = np.array([[A, 0.0, W/2 - A*cx], [0.0, A, H/2 - A*cy]], dtype=np.float32)
        return cv2.warpAffine(base, M, (W,H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)

    def get_source_ref(self, source_kind, source_id):
        if source_kind == "moss":
            for m in self.moss:
                if m["id"]==source_id: return ("moss", m)
        elif source_kind == "archive":
            for a in self.archive:
                if a["id"]==source_id: return ("archive", a)
        else:
            if source_id in self.motion_by_id:
                return ("motion", self.motion_by_id[source_id])
        return None

    # ---------- Grading (LUT cached) ----------
    def _get_grade_luts(self, mode):
        if not hasattr(self,"_lut_cache"): self._lut_cache={}
        key=(mode,)
        if key in self._lut_cache: return self._lut_cache[key]
        x=np.arange(256,dtype=np.float32)/255.0
        luts=None
        if mode=="natural":
            y=np.clip((x*x*(3-2*x)*0.55+x*0.45)*1.05,0,1)
            luts=[(y*255).astype(np.uint8)]*3
        elif mode=="silver":
            y=np.clip((x-0.04)*1.25,0,1)**1.12
            b=np.array(TOKENS["bone"],np.float32); v=np.array(TOKENS["void_ink"],np.float32)
            luts=[np.clip(v[c]+y*(b[c]-v[c]),0,255).astype(np.uint8) for c in range(3)]
        elif mode=="verdigris":
            lum=np.clip(x*1.22,0,1)**1.15
            d=np.array(TOKENS["void_ink"],np.float32); m=np.array(TOKENS["abyss_teal"],np.float32); h=np.array(TOKENS["bone"],np.float32)
            luts=[np.clip(np.where(lum<0.5, d[c]+(m[c]-d[c])*lum*2, m[c]+(h[c]-m[c])*(lum-0.5)*2),0,255).astype(np.uint8) for c in range(3)]
        elif mode=="amber_oxide":
            lum=np.clip(x*1.18,0,1)
            d=np.array(TOKENS["void_ink"],np.float32); m=np.array(TOKENS["ochre_rust"],np.float32); h=np.array(TOKENS["bone"],np.float32)
            luts=[np.clip(np.where(lum<0.45, d[c]+(m[c]-d[c])*(lum/0.45), m[c]+(h[c]-m[c])*((lum-0.45)/0.55)),0,255).astype(np.uint8) for c in range(3)]
        elif mode=="blueprint":
            lum=np.clip((x-0.03)*1.35,0,1)
            d=np.array((7,14,32),np.float32); m=np.array(TOKENS["cobalt_oxide"],np.float32); h=np.array(TOKENS["bone"],np.float32)
            luts=[np.clip(np.where(lum<0.5, d[c]+(m[c]-d[c])*lum*2, m[c]+(h[c]-m[c])*(lum-0.5)*2),0,255).astype(np.uint8) for c in range(3)]
        elif mode=="solarize":
            s=np.sin(np.clip(x,0,1)*math.pi*1.35-0.2)*0.5+0.5
            y=np.clip(x*0.35+s*0.75,0,1)
            luts=[(y*255).astype(np.uint8)]*3
        elif mode=="negative":
            y=np.clip(1.0-x,0,1)
            luts=[(y*255).astype(np.uint8)]*3
        self._lut_cache[key]=luts
        return luts

    def grade(self, img, mode="natural", accent="verdigris", strength=1.0, frame_idx=0):
        luts=self._get_grade_luts(mode)
        if luts is not None:
            chans=[cv2.LUT(img[:,:,c],luts[c]) for c in range(3)]
            out=cv2.merge(chans)
            if strength<0.99:
                out=cv2.addWeighted(img,1.0-strength,out,strength,0)
            return out
        if mode=="engrave":
            f=img.astype(np.float32)/255.0
            H,W=img.shape[:2]
            if not hasattr(self,"_engrave_line"):
                yy,xx=np.mgrid[0:H,0:W].astype(np.float32)
                coord=(xx*math.cos(0.42)+yy*math.sin(0.42))/3.6
                self._engrave_line=(np.cos(coord*2*math.pi)*0.5+0.5).astype(np.float32)
            lum=0.299*f[:,:,0]+0.587*f[:,:,1]+0.114*f[:,:,2]
            ink=np.clip((lum*1.25-(1-self._engrave_line)*0.95)*2.4,0,1)
            inv_mode=(frame_idx%3==0)
            pcol=np.array(TOKENS["void_ink"] if inv_mode else TOKENS["bone"],np.float32)
            bgcol=np.array(TOKENS["bone"] if inv_mode else (20,22,24),np.float32)
            out=bgcol[None,None,:]+ink[:,:,None]*(pcol-bgcol)[None,None,:]
            out=np.clip(out,0,255).astype(np.uint8)
            if strength<0.99: out=cv2.addWeighted(img,1.0-strength,out,strength,0)
            return out
        return img

    def bloom(self, img, amount=0.25, tint="bone"):
        if amount<=0.01: return img
        W,H=self.W,self.H
        sm=cv2.resize(img,(W//4,H//4),interpolation=cv2.INTER_AREA).astype(np.float32)
        mask=np.clip((sm-135.0)/120.0,0,1)
        b=cv2.GaussianBlur(sm*mask,(0,0),5.5)
        b=cv2.resize(b,(W,H),interpolation=cv2.INTER_LINEAR)
        col=np.array(TOKENS.get(tint,(216,210,196)),np.float32)/255.0
        out=img.astype(np.float32)+b*amount*0.7*col[None,None,:]
        return np.clip(out,0,255).astype(np.uint8)

    def grain_vignette(self, img, frame_idx, grain_amt=4.0):
        H,W=self.H,self.w if hasattr(self,'w') else self.W
        f=img.astype(np.float32)*self.vignette
        rng=np.random.default_rng(frame_idx*7919+13)
        small=rng.normal(0,grain_amt,(H//2,W//2)).astype(np.float32)
        g=cv2.resize(small,(W,H),interpolation=cv2.INTER_LINEAR)[:,:,None]
        return np.clip(f+g,0,255).astype(np.uint8)

    # ---------- Typography fast blit ----------
    def blit(self, canvas, rgba, x, y, alpha=1.0, mode="normal"):
        if alpha<=0.002: return canvas
        if isinstance(rgba, Image.Image):
            arr=np.asarray(rgba.convert("RGBA"))
        else:
            arr=rgba
        H,W=canvas.shape[:2]
        lh,lw=arr.shape[:2]
        x0,y0=int(round(x)),int(round(y))
        sx0,sy0=max(0,-x0),max(0,-y0)
        dx0,dy0=max(0,x0),max(0,y0)
        cw=min(lw-sx0,W-dx0); ch=min(lh-sy0,H-dy0)
        if cw<=0 or ch<=0: return canvas
        sub=arr[sy0:sy0+ch, sx0:sx0+cw]
        a=(sub[:,:,3:4].astype(np.float32)/255.0)*alpha
        dst=canvas[dy0:dy0+ch, dx0:dx0+cw].astype(np.float32)
        src=sub[:,:,:3].astype(np.float32)
        if mode=="screen":
            res=255-(255-dst)*(255-src*a)/255.0
        elif mode=="add":
            res=dst+src*a
        else:
            res=dst*(1-a)+src*a
        canvas[dy0:dy0+ch, dx0:dx0+cw]=np.clip(res,0,255).astype(np.uint8)
        return canvas

    def label_rgba(self, text, font_key="mono", size=11, tracking=1.2, color="bone"):
        return text_rgba_cached(text, font_key, size, tracking, color)

    # ---------- Framing tokens ----------
    def compose_frame(self, shot, frame_idx, extra_sources=None):
        """Render a complete frame for shot dict at global frame_idx."""
        W,H=self.W,self.H
        t = frame_idx/self.fps
        if shot.get("pure_color") is not None and shot.get("text_mode") is None and shot.get("glitch","none")=="none" and not shot.get("lissajous"):
            canvas = np.empty((H,W,3),np.uint8)
            canvas[:] = tuple(shot["pure_color"])
            self.prev2_frame=self.prev_frame
            self.prev_frame=canvas.copy()
            return canvas
        s0, s1 = shot["f0"], shot["f1"]
        dur = max(1, s1-s0)
        u = (frame_idx - s0)/max(1,dur-1)
        curve = shot.get("curve","ease_in_out")
        e = ease(u, curve)
        shot_frames = dur

        kind = shot["source_kind"]; sid = shot["source_id"]
        ref = self.get_source_ref(kind, sid)
        if ref is None:
            # fallback to GLSL motion
            mi = self.motion_lists["glsl"][0]
            ref = ("motion", mi); kind="glsl"; sid=mi.id

        base = self.sample_frame(ref, frame_idx, u, shot_frames,
                                 curve=curve, curve_mode=shot.get("curve_mode","push_in"),
                                 src_start=shot.get("src_start",0), src_speed=shot.get("src_speed",1.0),
                                 extra_scale=shot.get("scale_boost",1.0))
        exp0 = float(shot.get("exposure", 1.0))
        exp1 = float(shot.get("exposure_end", exp0))
        if exp0 != 1.0 or exp1 != exp0:
            ef = exp0 + (exp1-exp0)*e
            base = np.clip(base.astype(np.float32)*ef, 0, 255).astype(np.uint8)

        grade_mode = shot.get("grade","natural")
        accent = shot.get("accent","verdigris")
        graded = self.grade(base, grade_mode, accent, shot.get("grade_strength",1.0), frame_idx)

        framing = shot.get("framing","full_bleed_center")
        void = np.array(TOKENS["void_ink"],np.uint8)
        bone = TOKENS["bone"]; ash = TOKENS["ash_silver"]

        canvas = graded.copy()

        if framing == "inner_window":
            canvas[:] = void
            # very dark ambient halo of image behind window
            amb = cv2.resize(graded,(W//4,H//4))
            amb = cv2.GaussianBlur(amb,(0,0),4)
            canvas = cv2.resize(amb,(W,H))
            canvas = (canvas.astype(np.float32)*0.13).astype(np.uint8)
            ratio = shot.get("inner_ratio", 0.68)
            wfrac = ratio*(0.96 + 0.07*e)
            win_w = int(W*wfrac)
            ar = shot.get("inner_ar", 1.85)
            win_h = int(min(H-44, win_w/ar))
            win_w = int(win_h*ar) if win_h==int(H-44) else win_w
            # resize graded into window (from base via cover fit)
            graded_w = np.clip(graded.astype(np.float32)*1.10, 0, 255).astype(np.uint8)
            win_img = self._fit_image(graded_w, win_w, win_h, zoom=1.0+0.12*e)
            x0 = (W-win_w)//2 + int(shot.get("offset_x",0))
            y0 = (H-win_h)//2 + int(shot.get("offset_y",0))
            canvas[y0:y0+win_h, x0:x0+win_w] = win_img
            # hairline border
            cv2.rectangle(canvas,(x0-1,y0-1),(x0+win_w,y0+win_h),(118,116,108),1,cv2.LINE_AA)
            # tiny catalog label outside window
            lab = shot.get("label","SPEC. 07-C")
            lr = self.label_rgba(lab,"mono",10,1.3,"ash_silver")
            self.blit(canvas,lr,x0,y0+win_h+7,0.85)

        elif framing == "triptych":
            canvas[:] = void
            widths = shot.get("tri_weights",[0.27,0.45,0.28])
            ssum=sum(widths); widths=[w/ssum for w in widths]
            gap=shot.get("gap",14)
            usable=W-gap*4
            xs=gap; ys_off=shot.get("panel_offsets",[-14,0,16])
            for i,wf in enumerate(widths):
                pw=int(usable*wf)
                ph=H-84-abs(ys_off[i%3])*2
                x=xs; y=(H-ph)//2+ys_off[i%3]
                # sample different time phase or zoom per panel from base + transforms
                variant=self._panel_variant(graded, pw, ph, i, u, shot)
                canvas[y:y+ph, x:x+pw] = variant
                cv2.rectangle(canvas,(x-1,y-1),(x+pw,y+ph),(72,80,82),1)
                xs += pw+gap
            # optional halftone erosion on one panel on later part
            if shot.get("tri_erosion",False) and u>0.35:
                xmid=int(W*0.36)
                sub=canvas[:, xmid:xmid+int(W*0.25)]
                amt=min(0.75,(u-0.35)*1.2)
                dot=bayer_dither(sub,tuple(TOKENS["void_ink"]),tuple(TOKENS[accent]),threshold_bias=0.05,grid=4,tint_strength=amt)
                canvas[:, xmid:xmid+dot.shape[1]]=dot

        elif framing == "specimen_sheet":
            paper = shot.get("paper", False)
            bg = (202,195,180) if paper else (15,19,22)
            canvas[:] = bg
            # paper fiber noise
            if paper:
                rng=np.random.default_rng(shot.get("seed",1))
                tex=rng.normal(0,4.5,(H,W)).astype(np.float32)
                canvas=np.clip(canvas.astype(np.float32)+tex[:,:,None],0,255).astype(np.uint8)
            cols, rows = shot.get("grid",(2,2))
            margin=34; gap=18
            cw=(W-margin*2-gap*(cols-1))//cols
            ch=(H-margin*2-gap*(rows-1))//rows
            palette_ink = (22,24,25) if paper else bone
            for j in range(rows):
                for i in range(cols):
                    x=margin+i*(cw+gap); y=margin+j*(ch+gap)
                    # choose extra frame or derived variant
                    cell_img=None
                    if extra_sources:
                        idx_c=(j*cols+i)%len(extra_sources)
                        r2=self.get_source_ref(extra_sources[idx_c][0],extra_sources[idx_c][1])
                        if r2:
                            sub=self.sample_frame(r2,frame_idx,min(1.0,(u+i*0.17+j*0.11)%1.0),max(12,shot_frames),
                                                  curve="linear",curve_mode="push_in",src_start=shot.get("src_start",0)+i*19+j*31,src_speed=0.8,extra_scale=1.1)
                            cell_img=self.grade(sub,shot.get("cell_grade","natural"),accent)
                    if cell_img is None:
                        cell_img=self._panel_variant(graded,cw,ch-14,i+j*cols,u,shot)
                    else:
                        cell_img=self._fit_image(cell_img,cw,ch-14,zoom=1.05)
                    canvas[y:y+ch-14, x:x+cw]=cell_img
                    # pins at corners
                    pin_col = (235,230,218) if paper else (200,195,180)
                    for px,py in [(x+4,y+4),(x+cw-5,y+4),(x+4,y+ch-19),(x+cw-5,y+ch-19)]:
                        cv2.circle(canvas,(px,py),2,pin_col,-1,cv2.LINE_AA)
                    lab = f"{shot.get('label','FIG.07')}·{j*cols+i+1}"
                    lr=self.label_rgba(lab,"mono",9,1.0,"void_ink" if paper else "bone")
                    self.blit(canvas,lr,x+2,y+ch-11,0.85)

        elif framing == "circular_optic":
            canvas[:] = void
            R = int(shot.get("optic_r", H*0.39))
            cx = W//2 + int(shot.get("optic_dx",0))
            cy = H//2 + int(shot.get("optic_dy",0))
            yy,xx=np.mgrid[0:H,0:W]
            dist2=(xx-cx)**2+(yy-cy)**2
            r2=R*R
            inside=dist2<=r2
            # map graded image into circle with slight barrel magnification
            graded_o = np.clip(graded.astype(np.float32)*1.16, 0, 255).astype(np.uint8)
            inner=self._fit_image(graded_o, 2*R+4, 2*R+4, zoom=1.06)
            canvas[cy-R-2:cy+R+2, cx-R-2:cx+R+2][inside[cy-R-2:cy+R+2, cx-R-2:cx+R+2]] = inner[:2*R+4,:2*R+4][inside[cy-R-2:cy+R+2, cx-R-2:cx+R+2]]
            # outer rim + tick marks + crosshairs
            cv2.circle(canvas,(cx,cy),R,(150,152,146),1,cv2.LINE_AA)
            cv2.circle(canvas,(cx,cy),R+6,(55,62,65),1,cv2.LINE_AA)
            for k in range(48):
                a=k/48*2*math.pi + t*0.05
                l1=8 if k%4==0 else 4
                p1=(int(cx+math.cos(a)*(R+8)),int(cy+math.sin(a)*(R+8)))
                p2=(int(cx+math.cos(a)*(R+8+l1)),int(cy+math.sin(a)*(R+8+l1)))
                cv2.line(canvas,p1,p2,(170,170,162) if k%4==0 else (90,98,100),1,cv2.LINE_AA)
            # thin reticle segments (breaks in center so subject not obscured)
            cl=(128,132,130)
            cv2.line(canvas,(cx-R+14,cy),(cx-42,cy),cl,1,cv2.LINE_AA)
            cv2.line(canvas,(cx+42,cy),(cx+R-14,cy),cl,1,cv2.LINE_AA)
            cv2.line(canvas,(cx,cy-R+14),(cx,cy-42),cl,1,cv2.LINE_AA)
            cv2.line(canvas,(cx,cy+42),(cx,cy+R-14),cl,1,cv2.LINE_AA)
            cv2.circle(canvas,(cx,cy),34,(110,118,116),1,cv2.LINE_AA)
            # telemetry corners
            for (tx,ty,txt) in [(28,24,shot.get("code","LAMBDA 436.2 nm")),(W-190,24,"MAG 40x"),(28,H-36,f"F {frame_idx:05d}"),(W-190,H-36,f"GAIN {self.cur('rms',frame_idx)*18-24:+.1f} dB")]:
                lr=self.label_rgba(txt,"mono",10,1.0,"ash_silver")
                self.blit(canvas,lr,tx,ty,0.8)

        elif framing == "negative_strip":
            canvas[:] = void
            sh_=shot.get("strip_h",350)
            y0=(H-sh_)//2
            canvas[max(0,y0-32):min(H,y0+sh_+32),:]=(10,11,12)
            hole_col=(118,120,116)
            step=34; shift=(frame_idx//2)%step
            for x in range(-step,W+step,step):
                xx=x+shift
                cv2.rectangle(canvas,(xx,max(0,y0-25)),(xx+16,max(0,y0-11)),hole_col,-1)
                cv2.rectangle(canvas,(xx,min(H-2,y0+sh_+11)),(xx+16,min(H-1,y0+sh_+25)),hole_col,-1)
            fw=int(sh_*1.78); fh=sh_
            fx0=(W-fw)//2
            for k in (-1,0,1):
                if k==0:
                    fit=self._fit_image(graded,fw-12,fh,zoom=1.03+0.06*e)
                else:
                    fit=self._panel_variant(graded,fw-12,fh,k+1,u*0.5+k*0.23,shot)
                tx=fx0+k*(fw+10)
                if tx>=0 and tx+fw-12<=W:
                    alpha_k=1.0 if k==0 else 0.62
                    canvas[y0:y0+fh, tx:tx+fw-12]=(fit*alpha_k).astype(np.uint8)
                    cv2.rectangle(canvas,(tx-2,y0-2),(tx+fw-10,y0+fh+1),(48,50,50),1)
            # frame code marks
            lr=self.label_rgba(f"{7+shot.get('seed',0)%19:02d}A", "mono", 11, 1.5, "amber_ember")
            self.blit(canvas,lr,fx0-8,y0+fh+8,0.7)

        elif framing == "deep_field_trace":
            # dark graded full bleed + sparse vector constellation lines
            canvas[:] = (graded.astype(np.float32)*0.86).astype(np.uint8)
            pil=Image.new("RGBA",(W,H),(0,0,0,0)); d=ImageDraw.Draw(pil)
            rng=random.Random(shot.get("seed",7))
            nodes=[]
            for k in range(5):
                nx=W*(0.26+0.12*k)+rng.uniform(-24,24)*math.sin(u*2+k)
                ny=H*0.5+rng.uniform(-0.23,0.23)*H+math.sin(u*3+k)*12
                nodes.append((nx,ny))
            col=_hex(accent)+(155,)
            bcol=bone+(120,)
            for a,b in zip(nodes[:-1],nodes[1:]):
                d.line([a,b],fill=col,width=1)
            for i,(nx,ny) in enumerate(nodes):
                r=3 if i%2 else 6
                d.ellipse((nx-r,ny-r,nx+r,ny+r),outline=bcol,width=1)
            # big orbit ellipse
            bbox=(W*0.5-W*0.36, H*0.5-H*0.34-e*10, W*0.5+W*0.36, H*0.5+H*0.34+e*10)
            d.arc(bbox, start=int(u*110), end=int(u*110)+205, fill=bcol, width=1)
            self.blit(canvas,np.asarray(pil),0,0,0.85)

        if shot.get("black_bg", False):
            canvas[:] = void
        if shot.get("pure_color") is not None:
            canvas[:] = tuple(shot["pure_color"])

        # ---- Sigil or typographic overlay token ----
        txt_mode = shot.get("text_mode")
        if txt_mode == "sigil":
            width = shot.get("sigil_w", 820)
            # allow dynamic shrink on early emblem shots
            if shot.get("sigil_shrink",False):
                width = int(860*(1-0.78*ease(u,"ease_out")))
            key=(width//8, round(e*8), accent)
            if key not in self.sigil_cache:
                self.sigil_cache[key]=make_sigil(width, color="bone", accent=accent, phase=(t*0.5)%2.0)
            sig=self.sigil_cache[key]
            alpha=shot.get("sigil_alpha",0.95)
            self.blit(canvas,sig,(W-sig.width)//2,(H-sig.height)//2-4,alpha,mode="screen")
        elif txt_mode == "chapter":
            lab=chapter_card_layer(shot.get("roman","I"))
            canvas[:] = void
            self.blit(canvas,lab,0,0,1.0)
        elif txt_mode in ("tiny_center","oversize_crop","cutout_patch"):
            txt=shot.get("text","RESIDUUM")
            fg=shot.get("text_color","bone")
            wl=word_flash_layer(txt, mode=txt_mode, color=fg)
            op=shot.get("text_alpha",0.92)
            self.blit(canvas,wl,0,0,op, mode="normal" if txt_mode!="cutout_patch" else "normal")
        elif txt_mode == "margin_note":
            # tiny side note on vertical or upper strip, 1-2 lines
            txt=shot.get("text","what the wing kept")
            fk = "cjk" if any(ord(ch)>0x2E7F for ch in txt) else "gara_i"
            lr=self.label_rgba(txt,fk,12,1.2 if fk=="cjk" else 0.6,"bone")
            x=shot.get("note_x",36); y=shot.get("note_y",H-42)
            self.blit(canvas,lr,x,y,0.8)
            code=self.label_rgba(shot.get("code","SLIDE 04/19"),"mono",9,1.2,"ash_silver")
            self.blit(canvas,code,x,y+22,0.65)

        # Extra lissajous line overlay (real stereo phase)
        if shot.get("lissajous",False):
            sidx=int(t*self.sr_st)
            li=lissajous_overlay(self.stereo,sidx,self.sr_st,span_ms=shot.get("liss_span",22.0),
                                 size_frac=shot.get("liss_size",0.65),color=shot.get("liss_color","bone"),
                                 opacity=0.62)
            self.blit(canvas,li,0,0,shot.get("liss_alpha",0.75),mode="screen")

        # ---- Glitch token ----
        glitch = shot.get("glitch","none")
        g_amt = shot.get("glitch_amt",0.6)
        if glitch == "ifdrop_layer":
            car = self.motion_lists["carcass"]
            if car:
                ci=shot.get("carcass_idx",0)%len(car)
                cframe=car[ci].get(shot.get("carcass_start",0) + (frame_idx-s0))
                # blend via luma screen or dark multiplication depending phase
                c2=self._fit_image(cframe,W,H,zoom=1.0)
                if shot.get("carcass_blend","screen")=="screen":
                    out=255-(255-canvas.astype(np.float32))*(255-c2.astype(np.float32))/255.0
                    canvas=(canvas*(1-g_amt)+out*g_amt).astype(np.uint8)
                else:
                    a=g_amt*0.9
                    canvas=(canvas*(1-a)+c2*a).astype(np.uint8)
        elif glitch == "pframe_mosh":
            # reset Mosh buffer on entering a dedicated burst sequence
            if (frame_idx-s0)==0 and shot.get("mosh_reset",False):
                self.mosh.buf_small=None
            canvas=self.mosh.step(canvas,strength=min(0.97,g_amt),cut_reset=0.12,seed_offset=frame_idx-s0,mode=shot.get("mosh_mode",0))
        elif glitch == "bayer_lattice":
            dcol=tuple(TOKENS.get(accent,(78,124,122)))
            dot=bayer_dither(canvas,palette_dark=tuple(TOKENS["void_ink"]),palette_light=dcol,threshold_bias=(u-0.5)*0.35,tint_strength=1.0)
            # partial dot mosaic so image breathes between photo and lattice
            amt=min(1.0,g_amt*(0.5+0.5*self.cur("hi",frame_idx)+0.3))
            canvas=(canvas*(1-amt)+dot*amt).astype(np.uint8)
        elif glitch == "spot_screen":
            mask=np.zeros((H,W),np.float32)
            if shot.get("mask_shape","circle")=="circle":
                yy,xx=np.mgrid[0:H,0:W]
                r=np.hypot((xx-W/2)/(W*0.42),(yy-H/2)/(H*0.48))
                mask=(r<1.0).astype(np.float32)
            else:
                x0=int(W*(0.18+0.12*e)); x1=int(W*(0.82+0.05*e))
                mask[:,max(0,x0):min(W,x1)]=1.0
            sc=spot_plate_screen(canvas,mask=mask,angle1=shot.get("screen_ang1",15),angle2=45,accent=tuple(TOKENS.get(accent,(36,71,184))))
            canvas=sc
        elif glitch == "field_parity":
            src_prev = self.prev2_frame if self.prev2_frame is not None else canvas
            comb=canvas.copy()
            # odd lines from 2 frames earlier with temporal offset
            odd=src_prev[1::2]
            h2=min(odd.shape[0],(H+1)//2)
            comb[1:2*h2:2]=odd[:h2]
            canvas=canvas*(1-g_amt)+comb*g_amt
            canvas=np.clip(canvas,0,255).astype(np.uint8)
        elif glitch == "droste":
            if self.prev_residual is None:
                self.prev_residual = canvas.copy()
            pil=Image.new("RGBA",(W,H),(0,0,0,0))
            res_img=self.prev_residual
            for depth in range(4,0,-1):
                sc=(0.26**depth)*1.65 + 0.05
                # better recursion: nested quad scales 0.55^d
            # perspective recursive embedding into centered tilted quad, weight decays over shot
            w_amt=g_amt*(1.0-e)**1.4
            layer=canvas.copy()
            for d in range(3):
                s=0.58**(d+1)
                nw,nh=int(W*s),int(H*s)
                small=cv2.resize(res_img,(nw,nh),interpolation=cv2.INTER_AREA)
                # rotate small quad slightly
                ang=(d%2*2-1)*(4+shot.get("seed",1)%5) + u*6
                M=cv2.getRotationMatrix2D((nw/2,nh/2),ang,1.0)
                small=cv2.warpAffine(small,M,(nw,nh),borderValue=tuple(int(v) for v in void))
                x0=(W-nw)//2 + int(24*math.sin(u*3+d)); y0=(H-nh)//2 + int(12*math.cos(u*4+d))
                cv2.rectangle(layer,(x0-2,y0-2),(x0+nw+1,y0+nh+1),(180,176,164),1)
                layer[y0:y0+nh,x0:x0+nw]=(small.astype(np.float32)*(0.85**d)).astype(np.uint8)
            canvas=(canvas*(1-w_amt)+layer*w_amt).astype(np.uint8)
        elif glitch == "solarize_bleach":
            f=canvas.astype(np.float32)/255.0
            lum=0.299*f[:,:,0]+0.587*f[:,:,1]+0.114*f[:,:,2]
            inv=1.0-lum
            curve_t=np.where(lum<0.45, lum*0.55, inv*1.35)
            out=np.stack([curve_t*1.08, curve_t*1.04, curve_t*0.96],axis=-1)
            a=g_amt*math.sin(math.pi*min(1,max(0,u)))
            canvas=np.clip((f*(1-a)+np.clip(out,0,1)*a)*255,0,255).astype(np.uint8)

        # Optical halation and grain finish
        canvas=self.bloom(canvas, amount=shot.get("bloom",0.16), tint=shot.get("bloom_tint","bone"))
        canvas=self.grain_vignette(canvas, frame_idx, grain_amt=shot.get("grain",4.0))
        # Global luma ceiling guard: prevent accidental washed-out paper/negative flashes from breaking dark aesthetic
        ml = float(canvas.mean())/255.0
        cap = shot.get("luma_cap", 0.48 if shot.get("allow_bright",False) else 0.34)
        if ml > cap and ml > 0.01:
            k = cap / ml
            # gentle toe so deep blacks stay deep while highlights compress
            f = canvas.astype(np.float32)/255.0
            gamma = math.log(max(0.05,min(0.95,cap)))/math.log(max(0.05,min(0.95,ml)))
            gamma = max(0.6, min(1.8, gamma))
            canvas = np.clip((f**gamma)*255.0*(k**0.35),0,255).astype(np.uint8)

        # Update temporal references
        self.prev2_frame=self.prev_frame
        self.prev_frame=canvas.copy()
        if shot.get("capture_residual",False) or (u>0.75 and (frame_idx%6)==0):
            self.prev_residual=canvas.copy()
        return canvas

    def _fit_image(self, img, tw, th, zoom=1.0):
        ih,iw=img.shape[:2]
        s=max(tw/iw,th/ih)*zoom
        nw,nh=max(1,int(iw*s)),max(1,int(ih*s))
        r=cv2.resize(img,(nw,nh),interpolation=cv2.INTER_LINEAR)
        x0=(nw-tw)//2; y0=(nh-th)//2
        if nw<tw or nh<th:
            out=np.zeros((th,tw,3),np.uint8); out[:]=TOKENS["void_ink"]
            out[:min(nh,th),:min(nw,tw)]=r[:min(nh,th),:min(nw,tw)]
            return out
        return r[y0:y0+th,x0:x0+tw]

    def _panel_variant(self, graded, pw, ph, idx, u, shot):
        ih,iw=graded.shape[:2]
        # each panel picks a distinct crop window across source; varies as u progresses
        zoom=1.05+0.08*u + (idx*0.11)
        s=max(pw/iw,ph/ih)*zoom
        nw,nh=int(iw*s),int(ih*s)
        big=cv2.resize(graded,(max(pw+4,nw),max(ph+4,nh)),interpolation=cv2.INTER_LINEAR)
        maxx=max(1,big.shape[1]-pw); maxy=max(1,big.shape[0]-ph)
        if shot.get("panel_mode","mixed")=="pan_across":
            # contiguous macro panorama: slice left/middle/right of wide field
            pos=(idx+0.5)/3.0
            x0=int(maxx*(0.25+0.5*pos)+ (u-0.5)*maxx*0.25)
        else:
            pos=((idx*0.37 + shot.get("seed",1)*0.13 + u*0.18)%1.0)
            x0=int(pos*maxx)
        y0=int((0.5+0.2*math.sin(idx*2.1+u*2+shot.get("seed",1)))*maxy)
        x0=max(0,min(maxx,x0)); y0=max(0,min(maxy,y0))
        return big[y0:y0+ph, x0:x0+pw]
