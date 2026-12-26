# -*- coding: utf-8 -*-
"""Render 8 real x264 long-GOP no-B-frame Datamosh carcass sequences to .npy memmaps."""
import os, glob, subprocess
import numpy as np, cv2
from PIL import Image
import imageio_ffmpeg

from pathlib import Path
PROJ = str(Path(__file__).resolve().parents[1])
OUT = os.path.join(PROJ, "assets", "datamosh_carcass")
os.makedirs(OUT, exist_ok=True)
FF = imageio_ffmpeg.get_ffmpeg_exe()
W,H = 1280,544
moss_files = sorted(glob.glob(os.path.join(PROJ,"assets","moss","*.png")))

def load_plate(i, seed):
    if moss_files:
        p = moss_files[(i*7 + seed*3) % len(moss_files)]
        im = Image.open(p).convert("RGB").resize((W,H), Image.Resampling.LANCZOS)
        return np.asarray(im)
    yy,xx = np.mgrid[0:H,0:W]
    g = (np.sin(xx*0.025+i)+np.cos(yy*0.04-i))>0
    return np.stack([g*230,(~g)*180,np.ones((H,W))*90],axis=-1).astype(np.uint8)

def make_input_sequence(seed, n=96):
    frames=[]
    base = load_plate(seed,seed)
    cur = base.copy()
    # Slide/cross-source feed designed to drag P-frame motion vectors
    for f in range(n):
        if f % 12 == 0 and f>0:
            cur = load_plate(seed*11+f,seed).astype(np.uint8)
        elif f % 4 == 0 and f%12!=0:
            # abrupt partial swap (left half vs right half)
            other = load_plate(seed*23+f,seed+1).astype(np.uint8)
            if f%8==0: cur = np.concatenate([cur[:,:W//2],other[:,W//2:]],axis=1)
            else: cur = np.concatenate([other[:,:W//2],cur[:,W//2:]],axis=1)
        # translate/rotate current feed to create strong motion vectors
        dx = int(22*np.sin(f*0.24+seed)); dy = int(14*np.cos(f*0.19))
        M = np.float32([[1,0,dx],[0,1,dy]])
        moved = cv2.warpAffine(cur, M, (W,H), borderMode=cv2.BORDER_REFLECT)
        # high-contrast ink accents so encoder tracks edges
        if f%3==0:
            gray=cv2.cvtColor(moved,cv2.COLOR_RGB2GRAY)
            edge=cv2.Canny(gray,90,160)
            moved[edge>0]=(235,230,218)
        frames.append(moved)
    return frames

manifest=[]
for k in range(8):
    n=96
    out_npy=os.path.join(OUT,f"carcass_{k:02d}.npy")
    if not os.path.exists(out_npy):
        frames=make_input_sequence(k+3,n)
        raw_tmp=os.path.join(OUT,f"_feed_{k:02d}.yuv")
        # write raw rgb via stdin to x264 long GOP
        enc_mp4=os.path.join(OUT,f"_enc_{k:02d}.mp4")
        cmd=[FF,"-y","-loglevel","error","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r","24","-i","-",
             "-an","-c:v","libx264","-preset","medium","-crf","33","-bf","0",
             "-x264-params","keyint=2000:min-keyint=2000:scenecut=0:ipratio=40:aq-mode=0:psy-rd=0:deblock=-3,-3",
             "-pix_fmt","yuv420p",enc_mp4]
        pr=subprocess.Popen(cmd,stdin=subprocess.PIPE)
        for fr in frames: pr.stdin.write(fr.tobytes())
        pr.stdin.close(); rc=pr.wait()
        # decode MP4 frames (decoder reconstructs P-frame ghost trails)
        dec=[FF,"-loglevel","error","-i",enc_mp4,"-f","rawvideo","-pix_fmt","rgb24","-"]
        p2=subprocess.Popen(dec,stdout=subprocess.PIPE)
        nbytes=W*H*3
        arr=[]
        for _ in range(n):
            b=p2.stdout.read(nbytes)
            if len(b)<nbytes: break
            arr.append(np.frombuffer(b,dtype=np.uint8).reshape(H,W,3).copy())
        p2.stdout.close(); p2.wait()
        os.remove(enc_mp4)
        arr=np.array(arr,dtype=np.uint8)
        mm=np.lib.format.open_memmap(out_npy,mode="w+",dtype=np.uint8,shape=arr.shape)
        mm[:]=arr; mm.flush(); del mm
    mm=np.load(out_npy,mmap_mode="r")
    manifest.append({"id":f"carcass_{k:02d}","path":out_npy,"frames":int(mm.shape[0]),"w":W,"h":H})
    # save diagnostic contact sheet of frames 0,4,8,12,24,48
    if k<2:
        sel=[0,2,4,8,14,24,48,72]
        sheet=np.zeros((4*(H//4+22),2*(W//4)+30,3),np.uint8)
        from PIL import ImageDraw
        sim=Image.new("RGB",(sheet.shape[1],sheet.shape[0]),(18,18,20)); d=ImageDraw.Draw(sim)
        for j,s in enumerate(sel):
            r,c=divmod(j,2); im=Image.fromarray(mm[s]).resize((W//4,H//4))
            x=10+c*(W//4+10); y=8+r*(H//4+22)
            sim.paste(im,(x,y)); d.text((x,y+H//4+3),f"carcass {k} f{s}",fill=(230,230,230))
        sim.save(os.path.join(OUT,f"diag_{k}.jpg"),quality=90)

import json
json.dump(manifest,open(os.path.join(OUT,"manifest.json"),"w"),indent=2)
print("Built",len(manifest),"real x264 carcass sequences")
