# -*- coding: utf-8 -*-
"""Wait for MOSS batch completion, then sequentially render Three.js and Blender scenes on the GPU."""
import os, sys, time, subprocess, json

from pathlib import Path
PROJ = str(Path(__file__).resolve().parents[1])
LOG = os.path.join(PROJ, "analysis", "gpu_pipeline_after_moss.log")
MOSS_LOG = os.path.join(PROJ, "comfy", "moss_batch.log")

def log(msg):
    line=f"[{time.strftime('%H:%M:%S')}] {msg}"
    print(line,flush=True)
    with open(LOG,"a",encoding="utf-8") as f: f.write(line+"\n")

log("GPU relay waiting for MOSS batch completion...")
while True:
    txt=""
    if os.path.exists(MOSS_LOG):
        txt=open(MOSS_LOG,encoding="utf-8",errors="ignore").read()
    cnt=len([f for f in os.listdir(os.path.join(PROJ,"assets","moss")) if f.endswith(".png")]) if os.path.exists(os.path.join(PROJ,"assets","moss")) else 0
    if "BATCH DONE" in txt or cnt>=108:
        log(f"MOSS finished condition met (files={cnt}, has BATCH DONE={'BATCH DONE' in txt}). Waiting 20s for VRAM release...")
        time.sleep(20)
        break
    time.sleep(30)

# 1) Three.js 24 worlds (uses default 'python' which has Playwright + PIL + numpy)
log("Starting Three.js 24-scene render...")
three_cmd=[sys.executable, os.path.join(PROJ,"tools","render_three_worlds.py"), "--seconds","6.0"]
r1=subprocess.run(three_cmd, cwd=os.path.join(PROJ,"tools"))
log(f"Three.js stage exit code {r1.returncode}")

# 2) Blender 8 hero scenes
log("Starting Blender 8-hero-scene render...")
bl_cmd=[sys.executable,
        os.path.join(PROJ,"tools","run_blender_heroes.py")]
r2=subprocess.run(bl_cmd, cwd=PROJ)
log(f"Blender stage exit code {r2.returncode}")

# Write a status flag for the main agent
status={"moss_done":True,"three_rc":r1.returncode,"blender_rc":r2.returncode,"time":time.strftime("%F %T")}
json.dump(status,open(os.path.join(PROJ,"render","gpu_relay_done.json"),"w"),indent=2)
log("GPU RELAY COMPLETE: "+json.dumps(status))
