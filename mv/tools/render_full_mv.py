# -*- coding: utf-8 -*-
"""
Full MV offline renderer and storyboard document exporter.
Modes:
  --dry-run [--max N]        Render representative middle frame of every shot sequentially (with cross-shot mosh carry),
                             validate zero exceptions, build thumbnails, contact sheets, Markdown & HTML storyboard cards.
  --worker W --workers K     Render segment W of K (boundaries snapped to shot starts, 48-frame state warmup).
  --assemble                 Concatenate TS segments losslessly, mux AAC 320k original audio, run full QC + contact sheets.
"""
import os, sys, json, time, math, bisect, argparse, subprocess, html
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont
import imageio_ffmpeg

TOOLS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)
from render_engine import Engine, PROJ

FF = imageio_ffmpeg.get_ffmpeg_exe()
AUDIO = os.getenv("ANGEL_ECHO_AUDIO") or os.path.join(os.path.dirname(PROJ), "Silentroom - Angel Echo.mp3")
SB_DIR = os.path.join(PROJ, "storyboard")
SHOTS_JSON = os.path.join(SB_DIR, "shots_full.json")
THUMB_DIR = os.path.join(SB_DIR, "thumbs")
SHEET_DIR = os.path.join(SB_DIR, "sheets")
SEG_DIR = os.path.join(PROJ, "render", "segments")
FINAL_DIR = os.path.join(PROJ, "out")
for d in (SB_DIR, THUMB_DIR, SHEET_DIR, SEG_DIR, FINAL_DIR):
    os.makedirs(d, exist_ok=True)

FPS = 24.0
N_FRAMES = 7180

def load_shots():
    return json.load(open(SHOTS_JSON, encoding="utf-8"))

def render_step(eng, shot, fi, state):
    """Render one frame with extra cell sources and cross-shot mosh decay carry."""
    fr = eng.compose_frame(shot, fi, extra_sources=shot.get("extra_sources"))
    if shot.get("glitch") == "pframe_mosh":
        state["mosh_carry"] = 6
    elif state.get("mosh_carry", 0) > 0:
        c = state["mosh_carry"]
        fr = eng.mosh.step(fr, strength=0.80 * (c / 6.0), cut_reset=0.08, seed_offset=fi, mode=fi % 3)
        state["mosh_carry"] = c - 1
        eng.prev2_frame = eng.prev_frame
        eng.prev_frame = fr.copy()
    return fr

def build_lookup(shots):
    starts = [s["f0"] for s in shots]
    def at(fi):
        i = bisect.bisect_right(starts, fi) - 1
        i = max(0, min(len(shots) - 1, i))
        return shots[i]
    return at

def draw_thumb_label(im, lines, w=384):
    h_img = int(round(im.height * w / im.width))
    out = im.resize((w, h_img), Image.Resampling.LANCZOS)
    canvas = Image.new("RGB", (w, h_img + 18 * len(lines) + 8), (13, 14, 16))
    canvas.paste(out, (0, 0))
    d = ImageDraw.Draw(canvas)
    try:
        font = ImageFont.truetype(r"C:\Windows\Fonts\consola.ttf", 12)
    except Exception:
        font = ImageFont.load_default()
    for i, ln in enumerate(lines):
        d.text((6, h_img + 3 + i * 18), ln, font=font, fill=(225, 222, 212) if i == 0 else (165, 175, 178))
    return canvas

def run_dry_run(max_shots=None):
    from collections import Counter
    shots = load_shots()
    if max_shots:
        shots = shots[:max_shots]
    eng = Engine(1280, 544)
    cv2.setNumThreads(8)
    state = {"mosh_carry": 0}
    at = build_lookup(shots)

    # Sequentially simulate across full timeline so mosh & prev_residual states are genuine,
    # capturing each shot's mid-frame. Fast path: for shots longer than 24f, jump in steps inside non-mosh shots.
    t0 = time.time()
    errors = []
    thumbs = {}
    shot_stats = []
    target_mid = {s["f0"] + (s["f1"] - s["f0"]) // 2: i for i, s in enumerate(shots)}

    for idx, s in enumerate(shots):
        mid = s["f0"] + (s["f1"] - s["f0"]) // 2
        # Render a tiny warm window for stateful glitches, else just the mid frame
        if s.get("glitch") in ("pframe_mosh", "droste", "field_parity") and not s.get("pure_color"):
            w0 = max(s["f0"], mid - 3)
        else:
            w0 = mid
        fr = None
        for cur in range(w0, mid + 1):
            try:
                fr = render_step(eng, s, cur, state)
            except Exception as e:
                import traceback
                errors.append({"shot_f0": s["f0"], "shot_idx": idx, "frame": cur, "err": repr(e), "tb": traceback.format_exc()[-600:]})
                fr = np.zeros((544, 1280, 3), np.uint8)
        if fr is None:
            fr = np.zeros((544, 1280, 3), np.uint8)
        # keep prev_frame references fresh for subsequent field_parity / residual lookups
        eng.prev_frame = fr.copy()
        if eng.prev2_frame is None:
            eng.prev2_frame = fr.copy()
        p = os.path.join(THUMB_DIR, f"shot_{idx:04d}.jpg")
        Image.fromarray(fr).save(p, quality=88)
        thumbs[idx] = Image.fromarray(fr)
        mean_b = float(fr.mean()) / 255.0
        std_b = float(fr.std()) / 255.0
        shot_stats.append({"idx": idx, "f0": s["f0"], "f1": s["f1"], "mean_luma": round(mean_b, 4), "std_luma": round(std_b, 4)})
        if (idx + 1) % 150 == 0:
            print(f"dry-run {idx+1}/{len(shots)} shots ({time.time()-t0:.0f}s)", flush=True)

    print(f"DRY RUN DONE: {len(shots)} shots, {len(errors)} errors, {time.time()-t0:.1f}s", flush=True)
    json.dump(errors, open(os.path.join(SB_DIR, "dry_run_errors.json"), "w", encoding="utf-8"), indent=2)
    json.dump(shot_stats, open(os.path.join(SB_DIR, "dry_run_luma.json"), "w", encoding="utf-8"), indent=2)
    if errors:
        print("First 5 errors:", json.dumps(errors[:5], indent=2), flush=True)

    # Build per-chapter contact sheets and storyboard cards
    font_lbl = ImageFont.truetype(r"C:\Windows\Fonts\consola.ttf", 12)
    groups = []
    cur_group = []
    cur_label = shots[0].get("chapter_label", "")
    # Group into logical batches of ~48 shots or chapter change
    for idx, s in enumerate(shots):
        lab = s.get("chapter_label", "Other")
        if lab != cur_label and len(cur_group) >= 12:
            groups.append((cur_label, cur_group))
            cur_group = []
            cur_label = lab
        cur_group.append((idx, s))
        if len(cur_group) >= 56:
            groups.append((cur_label, cur_group))
            cur_group = []
    if cur_group:
        groups.append((cur_label, cur_group))

    sheet_files = []
    for gi, (label, items) in enumerate(groups):
        cols = 4
        rows = (len(items) + cols - 1) // cols
        card_w, card_h = 396, 240
        sheet = Image.new("RGB", (cols * card_w, rows * card_h), (10, 11, 13))
        d = ImageDraw.Draw(sheet)
        for k, (idx, s) in enumerate(items):
            r, c = divmod(k, cols)
            x, y = c * card_w + 6, r * card_h + 4
            im = thumbs.get(idx)
            if im is None:
                im = Image.open(os.path.join(THUMB_DIR, f"shot_{idx:04d}.jpg"))
            tcard = draw_thumb_label(im, [
                f"#{idx+1:03d}  {s['f0']/24:7.3f}s  {s['f1']-s['f0']}f",
                f"{s.get('framing','')[:18]} | {s.get('grade','')[:10]} | {s.get('curve','')[:10]}",
                f"{s['source_kind']}:{s['source_id'][:16]}",
            ], w=384)
            sheet.paste(tcard, (x, y))
        safe_lbl = "".join(ch if ch.isalnum() else "_" for ch in label)[:40]
        sf = os.path.join(SHEET_DIR, f"sb_{gi:02d}_{safe_lbl}.jpg")
        sheet.save(sf, quality=87)
        sheet_files.append((label, os.path.basename(sf)))

    # Markdown storyboard
    md_lines = [
        "# Silentroom — Angel Echo · 全曲 MV 分镜表《残光圣物匣》",
        "",
        f"- 规格：**1920×816（40:17 宽银幕） / 24fps / {N_FRAMES} 帧 = {N_FRAMES/24:.3f}s**",
        f"- 总镜头卡数（含黑场呼吸、章卡、字卡与标本格）：**{len(shots)}**",
        "- 音乐网格：95 BPM（190 双时值），16 分音符 78.95ms；切点由 16 分网格 + 打击乐瞬态 + PCM 重拍联合生成。",
        "- 视觉规范见 `design/DESIGN_SYSTEM.md`。每张缩略图由离线引擎真实渲染（中间帧）。",
        "",
        "| # | 时间码 (起–止 s) | 帧数 | 乐章 | 源类型 / 源ID | 构图 Framing | 调色 Grade | 运镜 曲线/模式 | 故障 Token | 文字 |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    for idx, s in enumerate(shots):
        txt = s.get("text") or ("Æ·0 SIGIL" if s.get("text_mode") == "sigil" else ("CHAPTER " + s.get("roman", "") if s.get("text_mode") == "chapter" else ("PURE FLASH" if s.get("pure_color") else "")))
        txt = txt.replace("|", "/").replace("\n", " ")
        dur = s["f1"] - s["f0"]
        md_lines.append(
            f"| {idx+1} | {s['f0']/24:.3f}–{s['f1']/24:.3f} | {dur} | {s.get('chapter_label','')} | {s['source_kind']}:{s['source_id']} | {s.get('framing','')} | {s.get('grade','')} | {s.get('curve')}/{s.get('curve_mode')} | {s.get('glitch')} | {txt[:28]} |"
        )
    open(os.path.join(SB_DIR, "STORYBOARD.md"), "w", encoding="utf-8").write("\n".join(md_lines))

    # Interactive HTML viewer with embedded lightweight thumbnails (JPEG base64) grouped with sidebar navigation
    import base64
    thumbs_b64 = {}
    for idx in range(len(shots)):
        p = os.path.join(THUMB_DIR, f"shot_{idx:04d}.jpg")
        if os.path.exists(p):
            im = Image.open(p).resize((384, 163), Image.Resampling.LANCZOS)
            import io
            buf = io.BytesIO()
            im.save(buf, format="JPEG", quality=80)
            thumbs_b64[idx] = base64.b64encode(buf.getvalue()).decode("ascii")

    rows_html = []
    for idx, s in enumerate(shots):
        txt = s.get("text") or ("Æ·0 SIGIL" if s.get("text_mode") == "sigil" else ("CHAPTER " + s.get("roman", "") if s.get("text_mode") == "chapter" else ("PURE FLASH" if s.get("pure_color") is not None else "")))
        dur = s["f1"] - s["f0"]
        lab = s.get("chapter_label", "Other")
        fr_m = s.get("framing", "black")
        gl = s.get("glitch", "none")
        b64 = thumbs_b64.get(idx, "")
        rows_html.append(
            f'<div class="card" data-ch="{html.escape(lab)}" data-fr="{html.escape(fr_m)}" data-gl="{html.escape(gl)}" data-q="{html.escape((s["source_id"]+" "+txt).lower())}">'
            f'<div class="imgwrap"><img loading="lazy" src="data:image/jpeg;base64,{b64}" onclick="this.classList.toggle(\'zoom\')"></div>'
            f'<div class="meta"><b>#{idx+1:03d}</b> <span class="tc">{s["f0"]/24:.3f}–{s["f1"]/24:.3f}s</span> <span class="dur">{dur}f</span><br>'
            f'<span class="ch">{html.escape(lab)}</span><br>'
            f'<span class="tag">{html.escape(s["source_kind"])}</span> <span class="sid">{html.escape(s["source_id"][:24])}</span><br>'
            f'构图 <b>{html.escape(fr_m)}</b> · 调色 <b>{html.escape(s.get("grade",""))}</b><br>'
            f'运镜 <b>{html.escape(str(s.get("curve")))}</b> / {html.escape(str(s.get("curve_mode")))}<br>'
            f'故障 <b>{html.escape(gl)}</b> · 字 <i>{html.escape(str(txt))[:30]}</i></div></div>'
        )
    chapters_all = sorted(set(s.get("chapter_label", "Other") for s in shots))
    opts_ch = '<option value="">全部乐章</option>' + "".join(f'<option value="{html.escape(c)}">{html.escape(c)}</option>' for c in chapters_all)
    opts_fr = '<option value="">全部构图</option>' + "".join(f'<option value="{f}">{f}</option>' for f in sorted(set(s.get("framing", "black") for s in shots)))
    page = f"""<!DOCTYPE html>
<html lang="zh"><head><meta charset="utf-8"><title>Angel Echo MV — Storyboard · 残光圣物匣</title>
<style>
body{{background:#0b0d0f;color:#d8d2c4;font-family:Consolas,'SimSun',monospace;margin:0;padding:18px}}
h1{{font-weight:normal;letter-spacing:4px;font-size:20px}}
.bar{{position:sticky;top:0;background:#12161a;padding:10px;border-bottom:1px solid #2c3a40;z-index:10;display:flex;gap:12px;flex-wrap:wrap;align-items:center}}
select,input,button{{background:#1b2228;color:#d8d2c4;border:1px solid #3a4a52;padding:5px 8px;font-family:inherit}}
.grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(400px,1fr));gap:12px;margin-top:14px}}
.card{{background:#111418;border:1px solid #232c32;display:flex;flex-direction:column}}
.imgwrap img{{width:100%;display:block;cursor:zoom-in}}
.imgwrap img.zoom{{position:fixed;left:50%;top:50%;transform:translate(-50%,-50%);width:88vw;z-index:999;border:2px solid #4e7c7a}}
.meta{{padding:8px 10px;font-size:12px;line-height:1.65}}
.tc{{color:#e6b87c}} .dur{{color:#9ab5b0}} .ch{{color:#6fa8a0;font-size:11px}} .tag{{background:#1e3538;padding:0 4px;font-size:11px}} .sid{{color:#a9b0b3;font-size:11px}} .meta b{{color:#e8e2d2;font-weight:normal}}
</style></head><body>
<h1>Æ·0 · SILENTROOM — ANGEL ECHO · 残光圣物匣 全曲分镜</h1>
<div class="bar">
  <label>乐章 <select id="fch">{opts_ch}</select></label>
  <label>构图 <select id="ffr">{opts_fr}</select></label>
  <label>检索 <input id="fq" placeholder="源ID / 文字 / glitch 名"></label>
  <span id="cnt"></span>
</div>
<div class="grid" id="grid">{''.join(rows_html)}</div>
<script>
const cards=[...document.querySelectorAll('.card')];
function apply(){{
  const ch=document.getElementById('fch').value, fr=document.getElementById('ffr').value, q=document.getElementById('fq').value.toLowerCase();
  let n=0;
  for(const c of cards){{
    const ok=(!ch||c.dataset.ch===ch)&&(!fr||c.dataset.fr===fr)&&(!q||c.dataset.q.includes(q)||c.textContent.toLowerCase().includes(q));
    c.style.display=ok?'':'none'; if(ok)n++;
  }}
  document.getElementById('cnt').textContent=n+' / '+cards.length+' shots';
}}
for(const id of ['fch','ffr','fq']) document.getElementById(id).addEventListener('input',apply);
apply();
</script></body></html>"""
    open(os.path.join(SB_DIR, "storyboard_viewer.html"), "w", encoding="utf-8").write(page)

    # Index summary HTML linking contact sheets too (lightweight, opens in preview instantly)
    idx_links = "".join(f'<li><a href="sheets/{html.escape(sf)}" target="_blank">{html.escape(lab)} ({i+1})</a></li>' for i, (lab, sf) in enumerate(sheet_files))
    open(os.path.join(SB_DIR, "storyboard_sheets_index.html"), "w", encoding="utf-8").write(
        f'<!DOCTYPE html><html><head><meta charset="utf-8"><title>分镜接触表索引</title></head><body style="background:#0b0d0f;color:#d8d2c4;font-family:monospace"><h2>全曲分镜接触表（点击放大查看每组缩略图）</h2><p><a style="color:#6fa8a0" href="storyboard_viewer.html">打开交互式逐镜分镜卡（含全部 {len(shots)} 镜）</a></p><ul style="line-height:2">{idx_links}</ul></body></html>'
    )
    # Dry-run luma summary
    lumas = np.array([x["mean_luma"] for x in shot_stats])
    print("Dry-run luma percentiles [5,25,50,75,95]:", np.percentile(lumas, [5, 25, 50, 75, 95]).round(3).tolist())
    print("Shots with mean luma > 0.42 (non chalk):", sum(1 for s, l in zip(shots, lumas) if l > 0.42 and not s.get("allow_bright") and s.get("pure_color") is None))


def compute_boundaries(shots, k):
    # Evenly spaced boundaries snapped to exact shot f0 values
    starts = sorted(set(s["f0"] for s in shots) | {0, N_FRAMES})
    bounds = [0]
    for i in range(1, k):
        target = int(round(N_FRAMES * i / k))
        idx = min(range(len(starts)), key=lambda j: abs(starts[j] - target))
        b = starts[idx]
        if b <= bounds[-1] + 60:
            b = bounds[-1] + 60
        bounds.append(b)
    bounds.append(N_FRAMES)
    return bounds


def run_worker(w, workers):
    cv2.setNumThreads(3)
    shots = load_shots()
    bounds = compute_boundaries(shots, workers)
    f_start, f_end = bounds[w], bounds[w + 1]
    warm_start = 0 if w == 0 else max(bounds[w - 1], f_start - 48)
    # Find first shot overlapping warm_start
    i0 = 0
    for i, s in enumerate(shots):
        if s["f1"] > warm_start:
            i0 = i
            break

    out_ts = os.path.join(SEG_DIR, f"seg_{w:02d}.ts")
    cmd = [
        FF, "-y", "-loglevel", "error",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1280x544", "-r", "24", "-i", "-",
        "-an",
        "-vf", "scale=1920:816:flags=lanczos,unsharp=5:5:0.42:3:3:0.0,format=yuv420p",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "14", "-threads", "4",
        "-g", "48", "-keyint_min", "24", "-video_track_timescale", "24000",
        out_ts,
    ]
    pr = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    eng = Engine(1280, 544)
    state = {"mosh_carry": 0}
    at = build_lookup(shots)

    t0 = time.time()
    written = 0
    for fi in range(warm_start, f_end):
        s = at(fi)
        try:
            fr = render_step(eng, s, fi, state)
        except Exception as e:
            print(f"[W{w}] ERROR at frame {fi} shot {s}: {e}", flush=True)
            fr = np.zeros((544, 1280, 3), np.uint8)
        if fi >= f_start:
            pr.stdin.write(fr.tobytes())
            written += 1
            if written % 400 == 0:
                dt = time.time() - t0
                # estimate pure write rate based on written frames
                print(f"[W{w}] wrote {written}/{f_end-f_start} frames ({written/dt:.1f} fps out, elapsed {dt:.0f}s)", flush=True)
    pr.stdin.close()
    rc = pr.wait()
    dt = time.time() - t0
    meta = {"worker": w, "f_start": f_start, "f_end": f_end, "warm_start": warm_start, "written": written, "rc": rc, "seconds": round(dt, 1), "path": out_ts}
    json.dump(meta, open(os.path.join(SEG_DIR, f"seg_{w:02d}_meta.json"), "w"), indent=2)
    print(f"[W{w}] DONE rc={rc} written={written} in {dt:.1f}s", flush=True)


def run_assemble(skip_mux=False):
    if skip_mux:
        do_qc_only()
        return
    # Collect segment metas sorted by worker index
    metas = []
    for fn in sorted(os.listdir(SEG_DIR)):
        if fn.startswith("seg_") and fn.endswith("_meta.json"):
            metas.append(json.load(open(os.path.join(SEG_DIR, fn), encoding="utf-8")))
    metas.sort(key=lambda m: m["f_start"])
    assert sum(m["written"] for m in metas) == N_FRAMES, f"Total written mismatch: {sum(m['written'] for m in metas)} vs {N_FRAMES}"

    list_file = os.path.join(SEG_DIR, "concat_list.txt")
    with open(list_file, "w", encoding="utf-8") as f:
        for m in metas:
            p = m["path"].replace("\\", "/")
            f.write(f"file '{p}'\n")

    final_mp4 = os.path.join(FINAL_DIR, "Silentroom_Angel_Echo_MV_ReliquaryOfResidualLight_1920x816.mp4")
    cmd = [
        FF, "-y", "-loglevel", "warning",
        "-f", "concat", "-safe", "0", "-i", list_file,
        "-map", "0:v:0",
        "-c:v", "copy",
        "-movflags", "+faststart",
    ]
    if os.path.exists(AUDIO):
        cmd += [
            "-i", AUDIO, "-map", "1:a:0",
            "-c:a", "aac", "-b:a", "320k", "-ar", "48000", "-shortest",
        ]
    else:
        print("Audio MP3 not found; assembling silent master. Set ANGEL_ECHO_AUDIO to mux licensed audio.", flush=True)
    cmd.append(final_mp4)
    print("Running concat+mux:", " ".join(cmd), flush=True)
    r = subprocess.run(cmd, capture_output=True, text=True)
    print("concat rc:", r.returncode, r.stderr[-1500:], flush=True)
    if r.returncode != 0:
        raise RuntimeError("Concat failed: " + r.stderr)
    do_qc_only()

def do_qc_only():
    final_mp4 = os.path.join(FINAL_DIR, "Silentroom_Angel_Echo_MV_ReliquaryOfResidualLight_1920x816.mp4")
    import av, librosa
    from scipy.signal import correlate
    container = av.open(final_mp4)
    vstream = [s for s in container.streams if s.type == "video"][0]
    astreams = [s for s in container.streams if s.type == "audio"]
    astream = astreams[0] if astreams else None
    v_dur = float(vstream.duration * vstream.time_base)
    a_dur = float(astream.duration * astream.time_base) if (astream is not None and astream.duration is not None) else 0.0
    frames_n = 0
    sample_step = 48
    sample_imgs = []
    prev_small = None
    freeze_runs = []
    cur_freeze = 0
    cur_freeze_start = 0
    mean_luma_sum = 0.0
    dark_runs = []
    cur_dark = 0
    cur_dark_start = 0
    for frame in container.decode(video=0):
        if frames_n % sample_step == 0 or frames_n in (456, 495, 496, 497, 944, 972, 981, 2904, 3012, 5767, 5768, 5769, 5770, 5771, 5840, 6847, 7080):
            arr = frame.to_ndarray(format="rgb24")
            sample_imgs.append((frames_n, arr))
        if frames_n % 2 == 0:
            sm = frame.reformat(width=160, height=68, format="gray").to_ndarray()
            mval = float(sm.mean()) / 255.0
            mean_luma_sum += mval
            if prev_small is not None:
                mad = float(np.abs(sm.astype(np.float32) - prev_small.astype(np.float32)).mean())
                if mad < 0.05:
                    if cur_freeze == 0: cur_freeze_start = frames_n - 2
                    cur_freeze += 2
                else:
                    if cur_freeze >= 24:
                        freeze_runs.append((round(cur_freeze_start/24.0, 2), round(frames_n/24.0, 2), cur_freeze))
                    cur_freeze = 0
            if mval < 0.012:
                if cur_dark == 0: cur_dark_start = frames_n
                cur_dark += 2
            else:
                if cur_dark >= 48:
                    dark_runs.append((round(cur_dark_start/24.0, 2), round(frames_n/24.0, 2), round(cur_dark/24.0, 2)))
                cur_dark = 0
            prev_small = sm
        frames_n += 1
    if cur_freeze >= 24:
        freeze_runs.append((round(cur_freeze_start/24.0, 2), round(frames_n/24.0, 2), cur_freeze))
    if cur_dark >= 48:
        dark_runs.append((round(cur_dark_start/24.0, 2), round(frames_n/24.0, 2), round(cur_dark/24.0, 2)))
    container.close()

    print(f"QC decoded video frames = {frames_n} (expected {N_FRAMES}), video_dur={v_dur:.4f}s, audio_dur={a_dur:.3f}s, mean_sampled_luma={mean_luma_sum/(frames_n/2):.3f}", flush=True)

    # Audio sync check (only when audio is muxed and source mp3 is available)
    lag_ms = None
    corr_norm = None
    if os.path.exists(AUDIO):
        c2 = av.open(final_mp4)
        ast2 = [s for s in c2.streams if s.type == "audio"]
        if ast2:
            pcm_out = []
            for packet in c2.demux(ast2[0]):
                for frm in packet.decode():
                    pcm_out.append(frm.to_ndarray())
            c2.close()
            if pcm_out:
                ao = np.concatenate(pcm_out, axis=-1)
                ao = ao.astype(np.float32) / (32768.0 if np.max(np.abs(ao)) > 10 else 1.0)
                if ao.ndim > 1:
                    ao = ao.mean(axis=0)
                y_orig, sr_o = librosa.load(AUDIO, sr=48000, mono=True, duration=30)
                n_chk = min(len(y_orig), len(ao), sr_o * 25)
                if n_chk > 1024:
                    x1 = y_orig[:n_chk] - y_orig[:n_chk].mean()
                    x2 = ao[:n_chk] - ao[:n_chk].mean()
                    cc = correlate(x1, x2, mode="full", method="fft")
                    lags = np.arange(-len(x2) + 1, len(x1))
                    m = np.abs(lags) < 4800
                    idx = np.where(m)[0][np.argmax(cc[m])]
                    lag_samples = int(lags[idx])
                    corr_norm = float(cc[idx] / (np.linalg.norm(x1)*np.linalg.norm(x2) + 1e-9))
                    lag_ms = round(lag_samples / 48.0, 3)

    cols = 5
    rows = (len(sample_imgs) + cols - 1) // cols
    sh = Image.new("RGB", (cols * 388, rows * 186), (12, 12, 14))
    d = ImageDraw.Draw(sh)
    for i, (fn_i, arr) in enumerate(sample_imgs):
        im = Image.fromarray(arr).resize((380, 161), Image.Resampling.LANCZOS)
        x = (i % cols) * 388 + 4; y = (i // cols) * 186 + 4
        sh.paste(im, (x, y))
        d.text((x + 2, y + 164), f"f{fn_i} {fn_i/24:.2f}s", fill=(225, 225, 225))
    qc_sheet = os.path.join(FINAL_DIR, "final_qc_overview_sheet.jpg")
    sh.save(qc_sheet, quality=90)

    qc_report = {
        "file": final_mp4,
        "size_mb": round(os.path.getsize(final_mp4) / 1e6, 2),
        "decoded_video_frames": frames_n,
        "expected_frames": N_FRAMES,
        "video_duration_s": round(v_dur, 4),
        "audio_duration_s": round(a_dur, 3),
        "mean_luma": round(mean_luma_sum / max(1, frames_n // 2), 4),
        "audio_sync_lag_ms": lag_ms,
        "audio_corr": round(corr_norm, 5),
        "freeze_runs_ge_1s": freeze_runs,
        "dark_runs_lt0.012_ge_2s": dark_runs,
        "qc_sheet": qc_sheet,
    }
    json.dump(qc_report, open(os.path.join(FINAL_DIR, "final_qc_report.json"), "w", encoding="utf-8"), indent=2)
    print("QC REPORT:", json.dumps(qc_report, indent=2), flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--max-shots", type=int, default=None)
    ap.add_argument("--worker", type=int, default=None)
    ap.add_argument("--workers", type=int, default=3)
    ap.add_argument("--assemble", action="store_true")
    ap.add_argument("--qc-only", action="store_true")
    args = ap.parse_args()
    if args.dry_run:
        run_dry_run(args.max_shots)
    if args.worker is not None:
        run_worker(args.worker, args.workers)
    if args.assemble:
        run_assemble(False)
    if args.qc_only:
        run_assemble(True)
