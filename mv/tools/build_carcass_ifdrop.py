# -*- coding: utf-8 -*-
"""Build 10 high-res genuine I-frame-dropped MPEG-2 Datamosh sequences (AVIglitch principle)."""
import os, glob, subprocess, json
import numpy as np, cv2
from PIL import Image, ImageDraw
import imageio_ffmpeg

from pathlib import Path
PROJ = str(Path(__file__).resolve().parents[1])
OUT = os.path.join(PROJ, "assets", "datamosh_ifdrop")
os.makedirs(OUT, exist_ok=True)
FF = imageio_ffmpeg.get_ffmpeg_exe()
W, H = 1280, 544

moss = sorted(glob.glob(os.path.join(PROJ, "assets", "moss", "*.png")))
arch = sorted(glob.glob(os.path.join(PROJ, "assets", "archive_stills", "[0-9][0-9][0-9]_*.jpg")))
arch = [p for p in arch if "_thumb" not in p]
plates = moss + arch

def load_plate(idx):
    if not plates:
        yy,xx = np.mgrid[0:H,0:W]
        g=((xx*0.08+yy*0.05)%20<10)
        return np.stack([g*220,g*210,g*190],-1).astype(np.uint8)
    p = plates[idx % len(plates)]
    im = Image.open(p).convert("RGB")
    # cover crop to W,H
    s = max(W/im.width, H/im.height)
    im = im.resize((int(im.width*s)+1,int(im.height*s)+1), Image.Resampling.LANCZOS)
    l=(im.width-W)//2; t=(im.height-H)//2
    return np.asarray(im.crop((l,t,l+W,t+H)))

def encode_and_drop(frames):
    src = os.path.join(OUT, "_tmp_src.m2v")
    cor = os.path.join(OUT, "_tmp_corrupt.m2v")
    cmd = [FF,"-y","-loglevel","error","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r","24","-i","-",
           "-an","-c:v","mpeg2video","-g","10","-bf","0","-qscale:v","2",src]
    pr=subprocess.Popen(cmd,stdin=subprocess.PIPE)
    for f in frames: pr.stdin.write(f.tobytes())
    pr.stdin.close()
    if pr.wait()!=0: raise RuntimeError("mpeg2 encode failed")
    data=open(src,"rb").read()
    starts=[]; pos=0
    while True:
        i=data.find(b"\x00\x00\x01",pos)
        if i<0: break
        starts.append(i); pos=i+3
    units=[data[s:(starts[k+1] if k+1<len(starts) else len(data))] for k,s in enumerate(starts)]
    pics=[]; head=[]; cur=None
    for u in units:
        c=u[3]
        if c==0x00:
            if cur is not None: pics.append(cur)
            cur=[u]
        elif cur is None:
            head.append(u)
        else:
            cur.append(u)
    if cur is not None: pics.append(cur)
    out_units=list(head)
    for k,pu in enumerate(pics):
        ctype=(pu[0][5]>>3)&7
        if ctype==1 and k>0:
            # also drop trailing sequence header only if it immediately belongs to deleted pic? keep non-pic headers for stability
            continue
        out_units.extend(pu)
    open(cor,"wb").write(b"".join(out_units))
    p2=subprocess.Popen([FF,"-loglevel","error","-err_detect","ignore_err","-flags2","+showall","-i",cor,
                         "-f","rawvideo","-pix_fmt","rgb24","-"],stdout=subprocess.PIPE)
    nb=W*H*3; decoded=[]
    while True:
        b=p2.stdout.read(nb)
        if len(b)<nb: break
        decoded.append(np.frombuffer(b,np.uint8).reshape(H,W,3).copy())
    p2.stdout.close(); p2.wait()
    for f in (src,cor):
        try: os.remove(f)
        except: pass
    return np.array(decoded,dtype=np.uint8) if decoded else np.array(frames,dtype=np.uint8)

manifest=[]
rng=np.random.default_rng(190)
for k in range(10):
    outp=os.path.join(OUT,f"ifdrop_{k:02d}.npy")
    n=120
    if not os.path.exists(outp):
        frames=[]
        idx0=int(rng.integers(0,max(1,len(plates))))
        for f in range(n):
            # Change primary reference every 16 frames -> I-frame dropped leaves previous ghost
            a = load_plate(idx0 + (f//16)*5 + k*13).astype(np.uint8)
            # pan and scale motion
            dx=int(95*np.sin(f*0.13+k)); dy=int(32*np.cos(f*0.21+k))
            zoom=1.0 + 0.22*np.sin(f*0.05+k)
            M=np.float32([[zoom,0,dx],[0,zoom,dy]])
            a=cv2.warpAffine(a,M,(W,H),borderMode=cv2.BORDER_REFLECT)
            # Insert geometric panels of a second source on certain steps (P-frames partially update them)
            if (f%10)>=4:
                b = load_plate(idx0 + (f//8)*11 + 27).astype(np.uint8)
                mode = (k + f//10) % 3
                if mode==0:
                    x1=int(W*(0.25+0.12*np.sin(f*0.3))); x2=x1+int(W*0.38)
                    a[:,x1:x2]=b[:,x1:x2]
                elif mode==1:
                    a[80:H-60,:]=b[80:H-60,:]
                else:
                    # central square insert
                    a[70:H-70, W//2-190:W//2+190] = b[70:H-70, W//2-190:W//2+190]
            frames.append(a)
        dec=encode_and_drop(frames)
        # resample decoded timeline to exact n frames (decoded has ~n - dropped_I frames)
        pick=np.linspace(0,len(dec)-1,n).round().astype(int)
        arr=dec[pick]
        mm=np.lib.format.open_memmap(outp,mode="w+",dtype=np.uint8,shape=arr.shape)
        mm[:]=arr; mm.flush(); del mm
    mm=np.load(outp,mmap_mode="r")
    manifest.append({"id":f"ifdrop_{k:02d}","path":outp,"frames":int(mm.shape[0]),"w":W,"h":H})
    print(f"built {manifest[-1]['id']}",flush=True)

json.dump(manifest,open(os.path.join(OUT,"manifest.json"),"w"),indent=2)
# overview sheet from middle of each carcass
sim=Image.new("RGB",(5*400,2*195),(15,15,18)); d=ImageDraw.Draw(sim)
for k,m in enumerate(manifest):
    fr=np.array(np.load(m["path"],mmap_mode="r")[52])
    im=Image.fromarray(fr).resize((392,167))
    x=(k%5)*400+4; y=(k//5)*195+4
    sim.paste(im,(x,y)); d.text((x,y+169),m["id"]+" f52",fill=(230,230,230))
sim.save(os.path.join(OUT,"overview.jpg"),quality=92)
print("Done 10 genuine I-frame-drop carcass clips")
