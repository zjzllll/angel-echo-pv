# -*- coding: utf-8 -*-
"""Design-token typography, bespoke AE-0 sigil, archival labels and frame masks.
Returns uint8 RGB or alpha overlays on the internal 1280x544 canvas.
"""
import os, math, random
from functools import lru_cache
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

FONT_DIR = r"C:\Windows\Fonts"
FONTS = {
    "serif": os.path.join(FONT_DIR, "BOD_R.TTF"),
    "serif_b": os.path.join(FONT_DIR, "BOD_B.TTF"),
    "serif_i": os.path.join(FONT_DIR, "BOD_I.TTF"),
    "gara": os.path.join(FONT_DIR, "GARA.TTF"),
    "gara_i": os.path.join(FONT_DIR, "GARAIT.TTF"),
    "mono": os.path.join(FONT_DIR, "consola.ttf"),
    "mono_b": os.path.join(FONT_DIR, "consolab.ttf"),
    "cond": os.path.join(FONT_DIR, "bahnschrift.ttf"),
    "cjk": os.path.join(FONT_DIR, "simsun.ttc"),
}

TOKENS = {
    "void_ink": (5,6,7), "carbon_slate": (17,22,26), "bone": (216,210,196),
    "chalk": (241,239,233), "ash_silver": (126,137,145), "verdigris": (78,124,122),
    "abyss_teal": (24,61,69), "amber_ember": (198,123,60), "ochre_rust": (139,67,43),
    "cobalt_oxide": (36,71,184), "spore_sage": (126,148,120), "bruise_violet": (87,74,120)
}

def _hex(t):
    if isinstance(t, tuple): return t
    return TOKENS.get(t, (216,210,196))

@lru_cache(maxsize=256)
def load_font(key, size):
    p = FONTS.get(key, key)
    return ImageFont.truetype(p, int(size))

def draw_tracked(draw, xy, text, font, fill, tracking=0, anchor_center=False):
    tracking = float(tracking)
    widths = [font.getlength(ch) for ch in text]
    total = sum(widths) + tracking * max(0, len(text)-1)
    x, y = xy
    if anchor_center:
        x -= total/2
    for ch, w in zip(text, widths):
        draw.text((x, y), ch, font=font, fill=fill)
        x += w + tracking
    return total

@lru_cache(maxsize=512)
def text_rgba_cached(text, font_key, size, tracking, color, pad=12):
    col = _hex(color)
    font = load_font(font_key, size)
    # measure
    w = int(sum(font.getlength(ch) for ch in text) + abs(tracking)*max(0,len(text)-1) + pad*2 + 4)
    h = int(size*1.8 + pad*2)
    im = Image.new("RGBA", (max(16,w), h), (0,0,0,0))
    d = ImageDraw.Draw(im)
    draw_tracked(d, (pad, pad - int(size*0.22)), text, font, col+(255,), tracking=tracking)
    bbox = im.getbbox()
    if bbox: im = im.crop((max(0,bbox[0]-4), max(0,bbox[1]-4), min(im.width,bbox[2]+4), min(im.height,bbox[3]+4)))
    return im

def paste_alpha(canvas, layer, x, y, alpha=1.0, blend="normal"):
    """canvas uint8 HxWx3, layer RGBA PIL image."""
    if alpha <= 0.001: return canvas
    if layer.mode != "RGBA": layer = layer.convert("RGBA")
    W, H = canvas.shape[1], canvas.shape[0]
    lw, lh = layer.size
    x0, y0 = int(round(x)), int(round(y))
    sx0, sy0 = max(0, -x0), max(0, -y0)
    dx0, dy0 = max(0, x0), max(0, y0)
    cw, ch = min(lw-sx0, W-dx0), min(lh-sy0, H-dy0)
    if cw <= 0 or ch <= 0: return canvas
    sub = layer.crop((sx0, sy0, sx0+cw, sy0+ch))
    arr = np.asarray(sub).astype(np.float32)
    a = (arr[:,:,3:4]/255.0)*alpha
    dst = canvas[dy0:dy0+ch, dx0:dx0+cw].astype(np.float32)
    if blend == "screen":
        out = 255 - (255-dst)*(255-arr[:,:,:3]*a)/(255.0)
    elif blend == "add":
        out = np.clip(dst + arr[:,:,:3]*a, 0, 255)
    else:
        out = dst*(1-a) + arr[:,:,:3]*a
    canvas[dy0:dy0+ch, dx0:dx0+cw] = np.clip(out,0,255).astype(np.uint8)
    return canvas

def make_sigil(width_px=900, opacity=1.0, color="bone", accent="verdigris", phase=0.0, ticks_profile=None, angle_deg=0.0):
    """Original AE-0 double-ellipse phase-reliquary sigil. Rendered supersampled on transparent RGBA."""
    w = int(max(80, width_px))
    ss = 2 if w > 500 else 3
    W = int(w*1.26*ss)
    H = int(w*0.52*ss)
    im = Image.new("RGBA", (W,H), (0,0,0,0))
    d = ImageDraw.Draw(im)
    cx, cy = W/2, H*0.44
    col = _hex(color) + (int(255*min(1,opacity)),)
    acc = _hex(accent) + (int(255*min(1,opacity)*0.85),)
    lw_main = max(2, int(W*0.0042))
    lw_hair = max(1, int(W*0.0014))

    def ellipse_pts(ex, ey, rx, ry, rot, a0, a1, n=180):
        rot = math.radians(rot)
        ca, sa = math.cos(rot), math.sin(rot)
        pts=[]
        for k in range(n+1):
            t = a0 + (a1-a0)*k/n
            x, y = rx*math.cos(t), ry*math.sin(t)
            pts.append((ex + x*ca - y*sa, ey + x*sa + y*ca))
        return pts

    r = w*0.29*ss; ry = H*0.34
    # Two phase-offset ellipses with intentional breaks (echo arriving after original)
    for side, rot, ex_off, ph in [(-1, 15, -w*0.075*ss, phase), (1, -15, w*0.075*ss, -phase*0.7)]:
        ex = cx + ex_off
        for seg0, seg1, lw in [(0.06+ph, 2.62+ph, lw_main), (2.86+ph, 5.95+ph, lw_main), (0.15+ph, 6.15+ph, lw_hair)]:
            if seg1 > seg0 + 0.04:
                d.line(ellipse_pts(ex,cy,r*(1.02 if lw==lw_hair else 1.0),ry*1.03,rot,seg0,seg1), fill=col if lw==lw_main else acc, width=lw, joint="curve")
    # Broken central halo ring
    for a0,a1 in [(0.2,1.55),(1.85,3.9),(4.3,6.05)]:
        d.line(ellipse_pts(cx,cy,H*0.23,H*0.23,0,a0+phase*0.4,a1+phase*0.4,90), fill=acc, width=lw_hair)

    # Central resonance filament with harmonic gaps and tiny crossbars
    top, bot = cy-H*0.38, cy+H*0.38
    gaps = [(0.20,0.23),(0.47,0.49),(0.76,0.79)]
    last = 0.0
    for g0,g1 in gaps:
        d.line([(cx,top+(bot-top)*last),(cx,top+(bot-top)*g0)], fill=col, width=lw_hair)
        last = g1
    d.line([(cx,top+(bot-top)*last),(cx,bot)], fill=col, width=lw_main)
    for yy, half in [(top+(bot-top)*0.20, w*0.028*ss), (top+(bot-top)*0.79, w*0.036*ss), (top+(bot-top)*0.33, w*0.016*ss)]:
        d.line([(cx-half,yy),(cx+half,yy)], fill=acc, width=lw_hair)
        # tiny star ticks
        d.line([(cx-half*0.5,yy-5*ss),(cx-half*0.5,yy+5*ss)], fill=acc, width=lw_hair)
        d.line([(cx+half*0.5,yy-5*ss),(cx+half*0.5,yy+5*ss)], fill=acc, width=lw_hair)

    # Baseline with real audio transient ticks if provided
    yb = H*0.80
    x0, x1 = cx - w*0.56*ss, cx + w*0.56*ss
    d.line([(x0,yb),(x1,yb)], fill=col, width=lw_hair)
    for frac in [0.05,0.32,0.68,0.95]:
        xx=x0+(x1-x0)*frac
        d.line([(xx,yb-4*ss),(xx,yb+4*ss)], fill=col, width=lw_hair)
    # calibration impulse clusters around 0.27 and 0.73 (inspired by waveform meter, not logo text)
    for center_frac, kseed in [(0.255,1),(0.705,2)]:
        for k in range(7):
            xx = x0 + (x1-x0)*(center_frac + (k-3)*0.0042)
            if ticks_profile is not None and len(ticks_profile)>0:
                amp = float(ticks_profile[(k*3+kseed*7)%len(ticks_profile)])
            else:
                amp = [0.2,0.6,1.0,0.45,0.85,0.35,0.18][k]
            hh = (5 + 24*amp)*ss
            d.line([(xx,yb-hh/2),(xx,yb+hh/2)], fill=col, width=lw_hair)

    # Tiny metadata labels under baseline (clean typography, never the ANGEL outline logotype)
    f_small = ImageFont.truetype(FONTS["mono"], max(7,int(7.4*ss)))
    for tx, txt, align in [(x0,"AE-0 / RESIDUUM","left"),(cx,"ANGEL ECHO","center"),(x1,"SILENTROOM","right")]:
        fnt = f_small
        tw = fnt.getlength(txt)
        xx = tx if align=="left" else (tx-tw/2 if align=="center" else tx-tw)
        d.text((xx, yb + 7*ss), txt, font=fnt, fill=col)

    im = im.resize((W//ss, H//ss), Image.Resampling.LANCZOS)
    if abs(angle_deg) > 0.05:
        im = im.rotate(angle_deg, resample=Image.Resampling.BICUBIC, expand=False)
    return im

def chapter_card_layer(canon_num_str, t_in_norm=0.0, accent="ash_silver"):
    W,H=1280,544
    im = Image.new("RGBA",(W,H),(0,0,0,0))
    d = ImageDraw.Draw(im)
    f1 = load_font("gara", 13)
    f2 = load_font("mono", 11)
    f3 = load_font("serif_i", 10)
    draw_tracked(d,(W/2,H/2-18),"C H A P T E R",f1,(210,206,196,235),tracking=4.5,anchor_center=True)
    d.text((W/2-f2.getlength(canon_num_str)/2,H/2+8),canon_num_str,font=f2,fill=(170,176,176,220))
    # Ultra fine 18px hairline
    d.line([(W/2-9,H/2+30),(W/2+9,H/2+30)],fill=_hex(accent)+(180,),width=1)
    return im

def _has_cjk(s):
    return any(ord(ch) > 0x2E7F for ch in s)

def word_flash_layer(text, mode="tiny_center", color="bone", accent="verdigris", font_key=None, angle=0.0):
    W,H=1280,544
    im=Image.new("RGBA",(W,H),(0,0,0,0))
    cjk = _has_cjk(text)
    if mode=="tiny_center":
        fk = font_key or ("cjk" if cjk else "gara")
        layer=text_rgba_cached(text,fk,14 if cjk else 15,5.0 if cjk else 5.2,color)
        im.alpha_composite(layer,((W-layer.width)//2,(H-layer.height)//2-2))
    elif mode=="oversize_crop":
        if cjk:
            fnt=font_key or "cjk"
            size=max(90, min(168, int(780/max(2,len(text)))))
            tracking=14.0
        else:
            fnt=font_key or ("serif_i" if len(text)<12 else "serif")
            size=max(105, min(210, int(1550/max(4,len(text)))))
            tracking=-2.0
        layer=text_rgba_cached(text,fnt,size,tracking,color)
        im.alpha_composite(layer,(int(W*0.5-layer.width*0.5),int(H*0.5-layer.height*0.54)))
    elif mode=="cutout_patch":
        fnt=font_key or ("cjk" if cjk else ("serif_b" if len(text)<=8 else "cond"))
        size=(min(40,max(24,int(360/max(2,len(text))))) if cjk else min(48,max(26,int(330/max(4,len(text))))))
        txt=text_rgba_cached(text,fnt,size,2.0,"void_ink")
        pw,ph=txt.width+44,txt.height+20
        patch=Image.new("RGBA",(pw,ph),_hex("bone")+(245,))
        pd=ImageDraw.Draw(patch)
        # paper fiber speckle
        rng=random.Random(sum(ord(c) for c in text))
        for _ in range(pw*ph//80):
            x=rng.randrange(pw); y=rng.randrange(ph)
            pd.point((x,y),fill=(180,174,160,90))
        patch.alpha_composite(txt,((pw-txt.width)//2,(ph-txt.height)//2))
        if angle==0.0: angle = -1.8 + (sum(ord(c) for c in text)%37)/10.0
        patch=patch.rotate(angle,Image.Resampling.BICUBIC,expand=True)
        im.alpha_composite(patch,((W-patch.width)//2,(H-patch.height)//2))
    return im

def lissajous_overlay(audio_stereo, sample_idx, sr, span_ms=28.0, size_frac=0.62, color="bone", line_w=1, opacity=0.75):
    """Draw a real L/R stereo oscilloscope trace from stereo PCM around sample_idx."""
    W,H=1280,544
    im=Image.new("RGBA",(W,H),(0,0,0,0))
    if audio_stereo is None: return im
    n=int(span_ms*sr/1000.0)
    s0=max(0,min(audio_stereo.shape[0]-n-1,int(sample_idx)))
    if n<16: return im
    L=audio_stereo[s0:s0+n,0].astype(np.float32)
    R=audio_stereo[s0:s0+n,1].astype(np.float32)
    # rotate Lissajous slightly by mid/side relationship for sculptural motion
    mid=(L+R)*0.5; side=(L-R)*0.5
    ang=0.65
    x=mid*np.cos(ang)+side*np.sin(ang)
    y=mid*np.sin(ang)-side*np.cos(ang)
    scale=max(np.percentile(np.abs(x),98),np.percentile(np.abs(y),98),0.025)
    x=x/scale; y=y/scale
    pts=[]
    rad=min(W,H)*size_frac*0.5
    for xx,yy in zip(x[::2],y[::2]):
        px=W/2+float(np.clip(xx,-1.6,1.6))*rad
        py=H/2+float(np.clip(yy,-1.6,1.6))*rad
        pts.append((px,py))
    d=ImageDraw.Draw(im)
    col=_hex(color)+(int(255*opacity),)
    if len(pts)>2: d.line(pts,fill=col,width=line_w,joint="curve")
    return im

def chapter_number_str(idx):
    nums=["I","II","III","IV","V","VI","VII","VIII","IX","X","XI","XII","XIII","XIV","XV"]
    return nums[idx-1] if 1<=idx<=len(nums) else str(idx)
