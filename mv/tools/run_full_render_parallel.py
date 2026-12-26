# -*- coding: utf-8 -*-
"""
Orchestrate full MV production once MOSS + Three.js + Blender assets are complete:
  1. Verify asset manifests
  2. Regenerate storyboard with full source catalog
  3. Full storyboard dry-run (must have 0 exceptions)
  4. Parallel offline render across K workers (each process runs its own Engine & FFmpeg TS encoder)
  5. Assemble segments + mux audio + full QC
"""
import os, sys, json, time, subprocess, argparse

from pathlib import Path
PROJ = str(Path(__file__).resolve().parents[1])
PY312 = sys.executable
LOG = os.path.join(PROJ, "render", "parallel_orchestrator.log")
os.makedirs(os.path.dirname(LOG), exist_ok=True)

def log(msg):
    line = f"[{time.strftime('%H:%M:%S')}] {msg}"
    print(line, flush=True)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(line + "\n")

def check_assets(require_full=True):
    moss = [f for f in os.listdir(os.path.join(PROJ, "assets", "moss")) if f.endswith(".png")]
    three_m = os.path.join(PROJ, "assets", "three_worlds", "manifest.json")
    blend_m = os.path.join(PROJ, "assets", "blender_worlds", "manifest.json")
    three_n = len(json.load(open(three_m, encoding="utf-8"))) if os.path.exists(three_m) else 0
    blend_n = len(json.load(open(blend_m, encoding="utf-8"))) if os.path.exists(blend_m) else 0
    log(f"Assets: moss={len(moss)} three={three_n} blender={blend_n}")
    if require_full:
        assert len(moss) >= 108, f"MOSS incomplete: {len(moss)}"
        assert three_n >= 20, f"Three scenes incomplete: {three_n}"
        assert blend_n >= 4, f"Blender scenes too few: {blend_n}"
    return len(moss), three_n, blend_n

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=3)
    ap.add_argument("--require-full", action="store_true", default=True)
    ap.add_argument("--only-render", action="store_true", default=False)
    args = ap.parse_args()

    check_assets(args.require_full)

    if not args.only_render:
        # 1. Plan full storyboard
        log("Running plan_full_storyboard.py...")
        r = subprocess.run([PY312, os.path.join(PROJ, "tools", "plan_full_storyboard.py")], capture_output=True, text=True)
        if r.returncode != 0:
            log("Planner failed: " + r.stderr[-1500:])
            raise SystemExit(1)
        rep = json.loads(r.stdout[r.stdout.index("{"):])
        log(f"Storyboard planned: shots={rep['total_shots']} median_f={rep['median_shot_frames']} close_repeats={rep['close_family_repeats_vs_rule']} grid16_pct={rep.get('cuts_on_16th_grid_within_30ms_pct_ref80_5')}")

        # 2. Dry-run
        log("Running full storyboard dry-run...")
        r = subprocess.run([PY312, os.path.join(PROJ, "tools", "render_full_mv.py"), "--dry-run"], capture_output=True, text=True)
        log(r.stdout[-1500:])
        if r.returncode != 0:
            log("Dry-run process failed: " + r.stderr[-1500:])
            raise SystemExit(1)
        errs_path = os.path.join(PROJ, "storyboard", "dry_run_errors.json")
        errs = json.load(open(errs_path, encoding="utf-8"))
        if errs:
            log(f"ABORT before full render: dry-run had {len(errs)} shot errors. See dry_run_errors.json")
            raise SystemExit(2)
        log("Dry-run clean (0 shot exceptions). Storyboard viewer and contact sheets exported.")

    # 3. Parallel workers
    K = args.workers
    log(f"Starting {K} parallel full-render workers...")
    procs = []
    logs = []
    os.makedirs(os.path.join(PROJ, "render", "segments"), exist_ok=True)
    script_p = os.path.join(PROJ, "tools", "render_full_mv.py")
    for w in range(K):
        lf = open(os.path.join(PROJ, "render", "segments", f"worker_{w}.log"), "w", encoding="utf-8")
        logs.append(lf)
        p = subprocess.Popen([PY312, script_p, "--worker", str(w), "--workers", str(K)],
                             stdout=lf, stderr=subprocess.STDOUT)
        procs.append(p)
    t0 = time.time()
    while any(p.poll() is None for p in procs):
        time.sleep(20)
        alive = sum(1 for p in procs if p.poll() is None)
        log(f"Workers still running: {alive}/{K}, elapsed {time.time()-t0:.0f}s")
    for lf in logs:
        lf.close()
    rcs = [p.returncode for p in procs]
    log(f"All workers exited, return codes = {rcs}, total render wall time = {time.time()-t0:.0f}s")
    if any(rc != 0 for rc in rcs):
        raise SystemExit(3)

    # 4. Assemble + QC
    log("Assembling segments and running QC...")
    r = subprocess.run([PY312, os.path.join(PROJ, "tools", "render_full_mv.py"), "--assemble"], capture_output=True, text=True)
    log(r.stdout[-3500:])
    if r.returncode != 0:
        log("Assemble failed: " + r.stderr[-2000:])
        raise SystemExit(4)

    status = {"done": True, "time": time.strftime("%F %T"), "workers": K, "render_wall_seconds": round(time.time()-t0, 1)}
    json.dump(status, open(os.path.join(PROJ, "out", "full_render_done.json"), "w"), indent=2)
    log("FULL RENDER PIPELINE COMPLETE: " + json.dumps(status))

if __name__ == "__main__":
    main()
