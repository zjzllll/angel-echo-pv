# -*- coding: utf-8 -*-
"""Sequential MOSS-Image batch runner with resume, progress log and safe GPU memory behavior."""
import json, os, sys, time, uuid
import urllib.request, urllib.parse

BASE = "http://127.0.0.1:8188"
from pathlib import Path
PROJ = str(Path(__file__).resolve().parents[1])
manifest_path = os.path.join(PROJ, "comfy", "moss_jobs.json")
jobs = json.load(open(manifest_path, encoding="utf-8"))
for job in jobs:
    job["out"] = os.path.join(os.path.dirname(PROJ), job["out"])

limit = None
offset = 0
args = sys.argv[1:]
for i,a in enumerate(args):
    if a == "--limit": limit = int(args[i+1])
    if a == "--offset": offset = int(args[i+1])
selected = jobs[offset:offset+limit if limit is not None else None]
LOG = os.path.join(PROJ, "comfy", "moss_batch.log")

def log(msg):
    line = f"[{time.strftime('%H:%M:%S')}] {msg}"
    print(line, flush=True)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(line+"\n")

def graph(j, seed):
    return {
        "1": {"class_type": "UNETLoader", "inputs": {"unet_name": "moss_image_sft_int8_convrot.safetensors", "weight_dtype": "default"}},
        "2": {"class_type": "CLIPLoader", "inputs": {"clip_name": "qwen3.5_9b_int8_convrot.safetensors", "type": "moss_image", "device": "default"}},
        "3": {"class_type": "VAELoader", "inputs": {"vae_name": "flux2-vae.safetensors"}},
        "4": {"class_type": "CLIPTextEncode", "inputs": {"text": j["prompt"], "clip": ["2", 0]}},
        "5": {"class_type": "CLIPTextEncode", "inputs": {"text": j["negative"], "clip": ["2", 0]}},
        "6": {"class_type": "EmptyFlux2LatentImage", "inputs": {"width": j["w"], "height": j["h"], "batch_size": 1}},
        "7": {"class_type": "KSampler", "inputs": {"model": ["1", 0], "positive": ["4", 0], "negative": ["5", 0], "latent_image": ["6", 0], "seed": seed, "steps": j["steps"], "cfg": j["cfg"], "sampler_name": "er_sde", "scheduler": "simple", "denoise": 1}},
        "8": {"class_type": "VAEDecode", "inputs": {"samples": ["7", 0], "vae": ["3", 0]}},
        "9": {"class_type": "SaveImage", "inputs": {"images": ["8", 0], "filename_prefix": j["filename_prefix"]}},
    }

def generate_one(j, attempt):
    os.makedirs(os.path.dirname(j["out"]), exist_ok=True)
    cid = uuid.uuid4().hex
    payload = json.dumps({"prompt": graph(j, j["seed"]+attempt*7919), "client_id": cid}).encode("utf-8")
    req = urllib.request.Request(BASE+"/prompt", data=payload, headers={"Content-Type":"application/json"})
    pid = json.loads(urllib.request.urlopen(req, timeout=60).read().decode())["prompt_id"]
    t0 = time.time()
    while time.time()-t0 < 900:
        time.sleep(2.5)
        try:
            h = json.loads(urllib.request.urlopen(BASE+"/history/"+pid, timeout=60).read().decode())
        except Exception as e:
            log(f"history poll transient: {e}")
            continue
        if pid not in h:
            continue
        e = h[pid]
        st = e.get("status", {})
        if st.get("status_str") == "error" or st.get("completed") is False:
            msgs = [m for m in st.get("messages", []) if m[0]=="execution_error"]
            raise RuntimeError(str(msgs)[:600])
        ims = (e.get("outputs") or {}).get("9", {}).get("images") or []
        if ims:
            it = ims[0]
            q = urllib.parse.urlencode({"filename": it["filename"], "subfolder": it.get("subfolder",""), "type": it.get("type","output")})
            data = urllib.request.urlopen(BASE+"/view?"+q, timeout=120).read()
            with open(j["out"], "wb") as f:
                f.write(data)
            return time.time()-t0, len(data)
    raise TimeoutError("job timeout")

ok=0; skip=0; fail=0
t_start = time.time()
for idx, j in enumerate(selected, start=offset):
    if os.path.exists(j["out"]) and os.path.getsize(j["out"]) > 100000:
        skip += 1
        log(f"SKIP {idx+1}/{len(jobs)} {j['id']}")
        continue
    done = False
    for att in range(3):
        try:
            dt, nb = generate_one(j, att)
            ok += 1; done = True
            elapsed = time.time()-t_start
            completed_n = ok + skip
            remaining = len(jobs) - (offset + (idx-offset) + 1)
            log(f"OK {idx+1}/{len(jobs)} {j['id']} in {dt:.1f}s ({nb//1024}KB) | batch_avg {elapsed/max(1,ok):.1f}s | remaining~{remaining} imgs")
            break
        except Exception as ex:
            log(f"ERR attempt {att+1} {j['id']}: {str(ex)[:300]}")
            time.sleep(5)
    if not done:
        fail += 1
        log(f"FAIL {j['id']} skipped after 3 attempts")

log(f"BATCH DONE ok={ok} skip={skip} fail={fail} total_time={(time.time()-t_start)/60:.1f}min")
