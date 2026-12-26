# -*- coding: utf-8 -*-
"""Render 24 Three.js scenes (24fps, 6s each) offline via headless GPU Chrome."""
import os, sys, json, time, base64, threading, argparse, functools
import http.server, socketserver
import numpy as np, io
from PIL import Image
from playwright.sync_api import sync_playwright

from pathlib import Path
PROJ = str(Path(__file__).resolve().parents[1])
WEB = os.path.join(PROJ, "web")
OUT = os.path.join(PROJ, "assets", "three_worlds")
os.makedirs(OUT, exist_ok=True)

class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args): pass

def start_server():
    handler = functools.partial(QuietHandler, directory=WEB)
    srv = socketserver.TCPServer(("127.0.0.1", 0), handler)
    port = srv.server_address[1]
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    return srv, port

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--scenes",type=str,default=",".join(str(i) for i in range(24)))
    ap.add_argument("--seconds",type=float,default=6.0)
    ap.add_argument("--smoke",action="store_true")
    args=ap.parse_args()

    srv, port = start_server()
    url=f"http://127.0.0.1:{port}/scenes.html"
    mp_path=os.path.join(OUT,"manifest.json")
    manifest=json.load(open(mp_path,encoding="utf-8")) if os.path.exists(mp_path) else []
    fps=24; nframes=int(args.seconds*fps)

    with sync_playwright() as p:
        browser = p.chromium.launch(
            executable_path=os.getenv("CHROME_EXE"),
            headless=True,
            args=["--use-angle=d3d11","--enable-gpu","--ignore-gpu-blocklist","--allow-file-access-from-files","--disable-dev-shm-usage"]
        )
        page = browser.new_page(viewport={"width":1600,"height":680}, device_scale_factor=1)
        errors=[]
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(url, wait_until="networkidle", timeout=120000)
        page.wait_for_function("typeof window.setupScene === 'function'", timeout=60000)
        print("Three.js loaded. Renderer page errors:", errors, flush=True)

        scenes=[int(x) for x in args.scenes.split(",") if x.strip()!=""]
        for idx in scenes:
            info = page.evaluate(f"window.setupScene({idx})")
            ename, emode = info["meta"]
            if args.smoke:
                dataurl = page.evaluate("window.renderFrame(1.5, 0.25)")
                b = base64.b64decode(dataurl.split(",",1)[1])
                np_arr=np.asarray(Image.open(io.BytesIO(b)).convert("RGB"))
                dest=os.path.join(OUT,f"smoke_{idx:02d}_{ename}.jpg")
                open(dest,"wb").write(b)
                print("smoke",idx,ename,np_arr.shape,"errors",errors[-2:],flush=True)
                continue

            for variant in (0,):
                vid=f"three_{idx:02d}_{ename}"
                npy=os.path.join(OUT,vid+".npy")
                if os.path.exists(npy):
                    print("skip existing",vid,flush=True); continue
                t0=time.time()
                mm=np.lib.format.open_memmap(npy,mode="w+",dtype=np.uint8,shape=(nframes,680,1600,3))
                page.evaluate(f"window.setupScene({idx})")
                for f in range(nframes):
                    u=f/max(1,nframes-1)
                    # motion local time progresses at base tempo; camera curve comes from scene's own easings
                    dataurl=page.evaluate(f"window.renderFrame({f/fps:.6f}, {u:.6f})")
                    raw=base64.b64decode(dataurl.split(",",1)[1])
                    rgb=np.asarray(Image.open(io.BytesIO(raw)).convert("RGB"))
                    mm[f]=rgb
                mm.flush(); del mm
                dt=time.time()-t0
                rec={"id":vid,"index":idx,"name":ename,"camera_curve":emode,"path":npy,"frames":nframes,"w":1600,"h":680}
                manifest=[m for m in manifest if m.get("id")!=vid]+[rec]
                json.dump(manifest,open(mp_path,"w"),indent=2)
                print(f"Rendered {vid} in {dt:.1f}s ({dt/nframes*1000:.0f}ms/f) errors={len(errors)}",flush=True)
                if errors:
                    print("Recent errors:",errors[-3:],flush=True)
        browser.close()
    srv.shutdown()

if __name__=="__main__":
    main()
