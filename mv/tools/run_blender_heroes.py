# -*- coding: utf-8 -*-
"""Run Blender hero scenes in one Blender process, convert JPEG sequences to .npy memmaps."""
import os, sys, glob, subprocess, json, shutil, time
import numpy as np
from PIL import Image

from pathlib import Path
PROJ = str(Path(__file__).resolve().parents[1])
BL = os.getenv("BLENDER_EXE", "blender")
JPG_ROOT = os.path.join(PROJ, "render", "blender_jpg")
OUT = os.path.join(PROJ, "assets", "blender_worlds")
os.makedirs(OUT, exist_ok=True)
NAMES = [
    "hero00_belljar_wing", "hero01_obsidian_halo_water", "hero02_slide_curtain",
    "hero03_porcelain_aperture", "hero04_pendulum_sanctuary", "hero05_meteorite_orrery",
    "hero06_ferro_spire", "hero07_chambered_spiral"
]

def main():
    scenes = sys.argv[1] if len(sys.argv)>1 else ",".join(str(i) for i in range(len(NAMES)))
    # Check which scenes already have npy and skip them in Blender if all done
    want_ids=[int(x) for x in scenes.split(",")]
    need=[i for i in want_ids if not os.path.exists(os.path.join(OUT,NAMES[i]+".npy"))]
    if need:
        t0=time.time()
        cmd=[BL,"-b","--factory-startup","--python",os.path.join(PROJ,"blender","hero_scenes.py"),"--",",".join(str(i) for i in need)]
        print("Running Blender:", " ".join(cmd), flush=True)
        pr=subprocess.run(cmd)
        if pr.returncode!=0:
            print("Blender returned nonzero",pr.returncode,flush=True)
    manifest_path=os.path.join(OUT,"manifest.json")
    manifest=json.load(open(manifest_path,encoding="utf-8")) if os.path.exists(manifest_path) else []
    for i in want_ids:
        name=NAMES[i]
        outp=os.path.join(OUT,name+".npy")
        d=os.path.join(JPG_ROOT,name)
        if os.path.exists(outp):
            print("exists",outp); continue
        files=sorted(glob.glob(os.path.join(d,"f_*.jpg")))
        if not files:
            print("missing renders for",name); continue
        arr=[]
        for p in files:
            im=Image.open(p).convert("RGB")
            arr.append(np.asarray(im,dtype=np.uint8))
        arr=np.array(arr,dtype=np.uint8)
        mm=np.lib.format.open_memmap(outp,mode="w+",dtype=np.uint8,shape=arr.shape)
        mm[:]=arr; mm.flush(); del mm,arr
        # Keep intermediate JPEGs on disk (avoid bulk-delete safety hooks; ample disk space).
        print("Converted",name,outp,flush=True)
    # Rebuild manifest from all .npy memmaps present on disk so pre-existing scenes are included
    manifest=[]
    for name in NAMES:
        outp=os.path.join(OUT,name+".npy")
        if os.path.exists(outp):
            arr=np.load(outp,mmap_mode="r")
            manifest.append({"id":name,"name":name,"path":outp,"frames":int(arr.shape[0]),"w":int(arr.shape[2]),"h":int(arr.shape[1])})
    json.dump(manifest,open(manifest_path,"w",encoding="utf-8"),indent=2)
    print("Manifest updated with",len(manifest),"scenes",flush=True)

if __name__=="__main__":
    main()
