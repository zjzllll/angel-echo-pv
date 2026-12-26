# -*- coding: utf-8 -*-
"""Authentic P-frame motion-vector / macroblock residual feedback + x264 no-keyframe carcass builder."""
import os, math, subprocess
import numpy as np
import cv2

BAYER8 = np.array([
 [0,32,8,40,2,34,10,42],[48,16,56,24,50,18,58,26],[12,44,4,36,14,46,6,38],[60,28,52,20,62,30,54,22],
 [3,35,11,43,1,33,9,41],[51,19,59,27,49,17,57,25],[15,47,7,39,13,45,5,37],[63,31,55,23,61,29,53,21]
], dtype=np.float32)/64.0

class PFrameMosh:
    """Cross-cut codec-memory buffer operating on uint8 RGB frames.
    motion-estimated 16x16 macroblocks are carried over from previous frames, with residual quantization.
    """
    def __init__(self, w=1280, h=544, seed=0):
        self.w, self.h = w, h
        # downsample factor 4 -> macroblock 16x16 corresponds to 4x4 cells in estimation grid
        self.ew, self.eh = w//4, h//4
        self.mb_cells = 4  # 16x16 px
        self.grid_w, self.grid_h = self.ew//self.mb_cells, self.eh//self.mb_cells  # 80 x 34
        self.buf_small = None  # float32 (eh, ew, 3)
        self.seed = seed
        self.offsets = [(dx,dy) for dy in range(-8,9,2) for dx in range(-12,13,2)]  # in small-grid pixels (max +-48px original)

    def _shift_small(self, arr, dx, dy):
        H,W = arr.shape[:2]
        yy = np.clip(np.arange(H) - dy, 0, H-1)
        xx = np.clip(np.arange(W) - dx, 0, W-1)
        return arr[yy[:,None], xx[None,:]]

    def step(self, frame_rgb, strength=0.80, decay_frames=8, cut_reset=0.14, seed_offset=0, mode=0):
        """Rigid 16x16 block motion field transport with quantized residual and Intra refresh.
        mode=0 swirl/phase, mode=1 radial expansion (suction), mode=2 lateral shear.
        """
        small = cv2.resize(frame_rgb, (self.ew, self.eh), interpolation=cv2.INTER_AREA).astype(np.float32)
        if self.buf_small is None or strength < 0.02:
            self.buf_small = small.copy()
            return cv2.resize(small.astype(np.uint8), (self.w, self.h), interpolation=cv2.INTER_LINEAR)

        buf = self.buf_small
        bs = self.mb_cells
        sh, sw = self.eh, self.ew
        gh, gw = self.grid_h, self.grid_w
        yy, xx = np.mgrid[0:gh, 0:gw].astype(np.float32)
        cx, cy = gw*0.5, gh*0.5
        rad = np.hypot(xx-cx, yy-cy) + 1.0
        ang = np.arctan2(yy-cy, xx-cx)

        if mode == 0:
            mag = 4.0 + 9.0*(rad/gw)
            vx = (np.cos(ang+1.15)*mag - (yy-cy)*0.28)
            vy = (np.sin(ang+1.15)*mag + (xx-cx)*0.18)
        elif mode == 1:
            mag = 5.0 + 15.0*(rad/gw)
            vx = -(xx-cx)/rad*mag
            vy = -(yy-cy)/rad*mag
        else:
            vx = 10.0*np.sin(yy*0.55 + seed_offset*0.7) - 7.0
            vy = 4.0*np.cos(xx*0.4)
        vx = np.clip(np.round(vx/2.0)*2.0, -28, 28).astype(np.int32)
        vy = np.clip(np.round(vy/2.0)*2.0, -20, 20).astype(np.int32)
        gx = np.clip(np.arange(gw)[None,:] + vx, 0, gw-1).astype(np.int32)
        gy = np.clip(np.arange(gh)[:,None] + vy, 0, gh-1).astype(np.int32)

        rr, cc = np.mgrid[0:sh, 0:sw]
        bR, cR = (rr//bs)[:gh*bs, :gw*bs], (cc//bs)[:gh*bs, :gw*bs]
        sy = np.clip(gy[bR, cR]*bs + (rr[:gh*bs, :gw*bs]%bs), 0, sh-1)
        sx = np.clip(gx[bR, cR]*bs + (cc[:gh*bs, :gw*bs]%bs), 0, sw-1)
        # pad if grid dimension differs from small dims
        if (sh,sw) != (gh*bs, gw*bs):
            sy = np.clip(sy[:sh,:sw],0,sh-1); sx = np.clip(sx[:sh,:sw],0,sw-1)
        warped = buf[sy, sx]

        qstep = 20.0 + 26.0*strength
        resid_q = np.round((small - warped)/qstep)*qstep
        out = warped*(strength*0.62) + resid_q*(0.58+0.22*strength) + small*((1-strength)*0.60 + 0.28)

        # Edge-injection: current frame's strong edges redraw cleanly into the melting residual
        lum_s = 0.299*small[:,:,0] + 0.587*small[:,:,1] + 0.114*small[:,:,2]
        gx = np.abs(np.diff(lum_s, axis=1, prepend=lum_s[:,:1]))
        gy = np.abs(np.diff(lum_s, axis=0, prepend=lum_s[:1,:]))
        grad = gx + gy
        edge_w = np.clip((grad - 8.0)/28.0, 0.0, 1.0)[:,:,None] * (0.45 + 0.35*strength)
        out = out*(1.0-edge_w) + small*edge_w
        # contrast floor keeps subject volume readable instead of decaying to black
        out = np.maximum(out, small*0.30)

        rng = np.random.default_rng((self.seed*10007 + seed_offset*131) % 2147483647)
        mb_mask = rng.random((gh,gw)) < (cut_reset + (1-strength)*0.25)
        px_mask = np.repeat(np.repeat(mb_mask, bs, axis=0), bs, axis=1)[:sh,:sw,None]
        out = np.where(px_mask, small, out)
        out = np.clip(out, 0, 255)
        self.buf_small = out.copy()
        return cv2.resize(out.astype(np.uint8), (self.w, self.h), interpolation=cv2.INTER_NEAREST)

def bayer_dither(rgb, palette_dark=(5,6,7), palette_light=(216,210,196), threshold_bias=0.0, levels=1, grid=4, tint_strength=1.0):
    """Ordered halftone erosion to spot-color dot lattice. level=1 binary dots, level=2 two-step plate."""
    H,W = rgb.shape[:2]
    f = rgb.astype(np.float32)/255.0
    lum = (0.299*f[:,:,0] + 0.587*f[:,:,1] + 0.114*f[:,:,2])
    # local contrast emphasis for screen-print feel
    th = np.tile(BAYER8*grid/(grid), (H//8+1, W//8+1))[:H,:W]
    val = lum + threshold_bias + (th-0.5)*0.72
    on = val > 0.52
    dark = np.array(palette_dark,dtype=np.float32)
    light = np.array(palette_light,dtype=np.float32)
    out = np.where(on[:,:,None], light[None,None,:], dark[None,None,:])
    orig = np.clip(rgb.astype(np.float32),0,255)
    return np.clip(orig*(1-tint_strength) + out*tint_strength, 0,255).astype(np.uint8)

def spot_plate_screen(rgb, mask=None, angle1=15, angle2=45, accent=(36,71,184), dark=(5,6,7)):
    """True circular-dot lithographic halftone (spacing ~6.4px) developed only on lit regions."""
    H,W = rgb.shape[:2]
    f = rgb.astype(np.float32)/255.0
    lum = 0.299*f[:,:,0]+0.587*f[:,:,1]+0.114*f[:,:,2]
    yy,xx = np.mgrid[0:H,0:W].astype(np.float32)
    def dot_field(angle, spacing, phase_dx=0.0):
        a=math.radians(angle)
        u=(xx*math.cos(a)+yy*math.sin(a))/spacing + phase_dx
        v=(-xx*math.sin(a)+yy*math.cos(a))/spacing
        fu=np.mod(u,1.0)-0.5; fv=np.mod(v,1.0)-0.5
        return np.sqrt(fu*fu+fv*fv)  # 0 at dot center, ~0.707 at cell corner
    spacing=6.4
    r1=dot_field(angle1,spacing,0.0)
    r2=dot_field(angle2,spacing*1.06,0.23)
    # dot radius grows with highlight luminance (suppression below dark midtones)
    rad1=np.sqrt(np.clip(lum*1.3-0.16,0,1))*0.56
    rad2=np.sqrt(np.clip((1-lum)*0.7-0.22,0,1))*0.38
    on1=r1<rad1; on2=r2<rad2
    base=np.array(dark,np.float32)/255.0
    ac=np.array(accent,np.float32)/255.0
    bo=np.array((216,210,196),np.float32)/255.0
    o=np.empty_like(f)
    for c in range(3):
        # spot ink dots over dark ground, second plate only adds sparse registration offset highlights
        col = np.where(on1, ac[c], base[c])
        o[:,:,c] = np.where(on2 & (lum>0.62), bo[c]*0.85, col)
    o8=np.clip(o*255,0,255).astype(np.uint8)
    if mask is None:
        return o8
    # develop halftone only where subject is lit, smoothly blending to underlying dark image
    luma_gate=np.clip((lum-0.08)/0.24,0,1)
    m=mask.astype(np.float32)*luma_gate
    m=m[:,:,None]
    return np.clip(rgb.astype(np.float32)*(1-m)+o8.astype(np.float32)*m,0,255).astype(np.uint8)
