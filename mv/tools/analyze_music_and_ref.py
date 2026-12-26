# -*- coding: utf-8 -*-
"""Analyze Angel Echo audio and HeDokiDoki reference edit grammar."""
import os, json, math
import numpy as np
import cv2
import soundfile as sf
import librosa
import librosa.display
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from scipy.signal import find_peaks
from scipy.ndimage import gaussian_filter1d
import imageio_ffmpeg

from pathlib import Path
ROOT = str(Path(__file__).resolve().parents[1].parent)
PROJ = os.path.join(ROOT, "mv")
ANA = os.path.join(PROJ, "analysis")
REF_DIR = os.path.join(PROJ, "ref_study")
os.makedirs(ANA, exist_ok=True)
os.makedirs(REF_DIR, exist_ok=True)
AUDIO = os.path.join(ROOT, "Silentroom - Angel Echo.mp3")
REFVID = os.path.join(ROOT, "video_Angel Echo_0.mp4")
FF = imageio_ffmpeg.get_ffmpeg_exe()

print("Loading audio...", flush=True)
y, sr = librosa.load(AUDIO, sr=22050, mono=True)
dur = len(y) / sr
hop = 256
fps_a = sr / hop
S = np.abs(librosa.stft(y, n_fft=2048, hop_length=hop))
Sdb = librosa.amplitude_to_db(S, ref=np.max)
freqs = librosa.fft_frequencies(sr=sr, n_fft=2048)
rms = librosa.feature.rms(S=S, frame_length=2048, hop_length=hop)[0]
cent = librosa.feature.spectral_centroid(S=S, sr=sr, hop_length=hop)[0]
flat = librosa.feature.spectral_flatness(S=S, hop_length=hop)[0]
zcr = librosa.feature.zero_crossing_rate(y, frame_length=2048, hop_length=hop)[0]
chroma = librosa.feature.chroma_cqt(y=y, sr=sr, hop_length=hop)
mfcc = librosa.feature.mfcc(S=Sdb, sr=sr, n_mfcc=20, hop_length=hop)

def band_e(f0, f1):
    m = (freqs >= f0) & (freqs < f1)
    return np.sqrt(np.mean(S[m] ** 2, axis=0))

b_sub = band_e(20, 80)
b_kick = band_e(60, 150)
b_low = band_e(150, 500)
b_mid = band_e(500, 2500)
b_hi = band_e(2500, 9000)
b_air = band_e(9000, 11000)

# Normalize each band envelope robustly to 0..1 for features and visualization
def norm01(x):
    lo, hi = np.percentile(x, [5, 98])
    return np.clip((x - lo) / max(hi - lo, 1e-9), 0, 1)

# Drum-like onset strength (high-frequency percussion + broadband)
onset_env = librosa.onset.onset_strength(y=y, sr=sr, hop_length=hop, aggregate=np.median, lag=1, max_size=1)
onset_hi = librosa.onset.onset_strength(S=Sdb, sr=sr, hop_length=hop, fmax=11000)
tempo, beats = librosa.beat.beat_track(onset_envelope=onset_env, sr=sr, hop_length=hop, trim=False)
tempo_val = float(np.ravel(tempo)[0])
beat_times = librosa.frames_to_time(beats, sr=sr, hop_length=hop)
onset_frames = librosa.onset.onset_detect(onset_envelope=onset_env, sr=sr, hop_length=hop, backtrack=False, units='frames', delta=0.12, wait=int(0.07*fps_a))
onset_times = librosa.frames_to_time(onset_frames, sr=sr, hop_length=hop)
peak_frames, peak_props = find_peaks(onset_env, height=np.percentile(onset_env, 68), distance=int(0.075*fps_a), prominence=np.percentile(onset_env, 45))
strong_onsets = [{"t": round(i/fps_a, 4), "strength": round(float(onset_env[i]/np.percentile(onset_env,98)), 3)} for i in peak_frames]

# Local tempo per 8-second window to verify BPM and half-time/double-time feel
tempo_curve = []
for t0 in np.arange(0, dur-8, 4):
    a, b = int(t0*fps_a), int((t0+8)*fps_a)
    te = librosa.feature.tempo(onset_envelope=onset_env[a:b], sr=sr, hop_length=hop, aggregate=np.median)
    tempo_curve.append((float(t0), float(np.ravel(te)[0])))

# Chapter / structural novelty: 1-second feature vectors (chroma + timbre + spectral contrast + energy)
win = int(fps_a)  # 1s blocks
nb = int(math.ceil(dur))
feats = []
for i in range(nb):
    a, b = i*win, min(len(y)-2048, (i+1)*win)
    if b <= a: break
    ys = y[a:b]
    c = librosa.feature.chroma_cqt(y=ys, sr=sr, hop_length=1024).mean(axis=1)
    m = librosa.feature.mfcc(y=ys, sr=sr, n_mfcc=12, hop_length=1024).mean(axis=1)
    m = m / (np.linalg.norm(m) + 1e-9)
    e = np.array([np.mean(b_sub[a//(sr//fps_a):max(1,b//(sr//fps_a))]) if False else np.sqrt(np.mean(ys**2)),
                  np.percentile(np.abs(ys), 95),
                  np.mean(librosa.feature.zero_crossing_rate(ys))])
    feats.append(np.concatenate([c*0.6, m*1.5, e[:2]/ (np.max(rms)+1e-6)*0.5, [e[2]*2]]))
F = np.array(feats).T
F = (F - F.mean(axis=1, keepdims=True)) / (F.std(axis=1, keepdims=True) + 1e-6)
# Self similarity + kernel novelty along diagonal
N = F.shape[1]
K = np.corrcoef(F.T)
L = 8
nov = np.zeros(N)
for t in range(L, N-L):
    before = K[t-L:t, t-L:t].mean()
    after = K[t:t+L, t:t+L].mean()
    cross = K[t-L:t, t:t+L].mean()
    nov[t] = before + after - 2*cross
nov_s = gaussian_filter1d(nov, 1.2)
novelty_peaks, _ = find_peaks(nov_s, distance=8, prominence=0.08)
# Also include major energy/onset activity regime boundaries
rms_s = gaussian_filter1d(rms, int(fps_a*0.5))
flat_s = gaussian_filter1d(flat, int(fps_a*0.5))
act = norm01(rms_s) + 0.45*norm01(flat_s)
change = np.abs(np.gradient(gaussian_filter1d(act, int(fps_a*1.5)))) * fps_a
change_sec = np.array([change[min(len(change)-1, i*int(fps_a))] for i in range(N)])

# Decode reference audio to PCM wav for alignment
ref_wav = os.path.join(REF_DIR, "ref_audio.wav")
if not os.path.exists(ref_wav):
    import subprocess
    subprocess.run([FF, "-y", "-i", REFVID, "-vn", "-ac", "1", "-ar", "22050", "-c:a", "pcm_s16le", ref_wav], check=True, capture_output=True)
yr, srr = sf.read(ref_wav)
if yr.ndim > 1: yr = yr.mean(axis=1)
# Cross-correlate downsampled envelope / waveform in candidate lags 0..170 sec
from scipy.signal import correlate, correlation_lags
# waveform coarse at 2000 Hz via resample_poly
from scipy.signal import resample_poly
y_c = resample_poly(y[:min(len(y), int(180*sr))], 2, 22)
yref_c = resample_poly(yr, 2, 22)
cor = correlate(y_c, yref_c, mode='valid', method='fft')
lag_samples = int(np.argmax(np.abs(cor)))
# polarity
lag_off = float(lag_samples / (sr*2/22))
ref_sign = 1 if cor[lag_samples] >= 0 else -1
# refine at full sr around lag +/- 0.05s
s0 = max(0, int((lag_off-0.08)*sr))
s1 = min(len(y)-len(yr), int((lag_off+0.08)*sr))
best_lag, best_c = s0, -1e30
ref_norm = yr - yr.mean()
for st in range(s0, s1, 8):
    seg = y[st:st+len(yr)]
    # use first 40 seconds for speed
    n = min(len(yr), int(40*sr))
    val = float(np.dot(y[st:st+n] - y[st:st+n].mean(), ref_norm[:n]))
    if abs(val) > best_c:
        best_c, best_lag = abs(val), st
lag_off = best_lag / sr
# verify residual correlation coefficient over 30s
n = int(30*sr)
r0 = y[best_lag:best_lag+n]
r1 = yr[:n]
corr_coef = float(np.corrcoef(r0, r1)[0,1])
print(f"Tempo estimate: {tempo_val:.2f} BPM, beats={len(beat_times)}, ref offset={lag_off:.4f}s, sign={ref_sign}, corr={corr_coef:.3f}", flush=True)

# Reference video pass: every frame metric, hard cut detection, contact sheets of every shot
cap = cv2.VideoCapture(REFVID)
fps_v = cap.get(cv2.CAP_PROP_FPS)
nframes = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
W, H = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
print(f"Reference video: {W}x{H}, {fps_v} fps, {nframes} frames", flush=True)
metrics = []
prev = None
thumbs = []
fi = 0
while True:
    ok, fr = cap.read()
    if not ok: break
    small = cv2.resize(fr, (160, 68), interpolation=cv2.INTER_AREA)
    gray = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)
    hsv = cv2.cvtColor(small, cv2.COLOR_BGR2HSV)
    mad = float(np.mean(np.abs(gray.astype(np.float32) - prev.astype(np.float32)))) if prev is not None else 0.0
    # histogram intersection distance
    h1 = cv2.calcHist([hsv], [0,1], None, [18,8], [0,180,0,256])
    cv2.normalize(h1, h1)
    if fi % 2 == 0 or True:
        pass
    bright = float(gray.mean()/255)
    dark_frac = float((gray < 22).mean())
    white_frac = float((gray > 232).mean())
    sat = float(hsv[:,:,1].mean()/255)
    center_g = gray[14:54, 50:110]
    edge_mask = np.ones_like(gray, dtype=bool)
    edge_mask[14:54, 50:110] = False
    center_bias = float(center_g.std() - gray[edge_mask].std())
    metrics.append((mad, bright, dark_frac, white_frac, sat, center_bias))
    if fi % 3 == 0:  # thumbnail every 3 frames for dense study sheets
        th = cv2.resize(fr, (320, 136), interpolation=cv2.INTER_AREA)
        thumbs.append((fi, th))
    prev = gray
    fi += 1
cap.release()
M = np.array(metrics)
mad = M[:,0]
# Also use 2nd derivative to avoid flashes being mistaken for two cuts
smooth_mad = gaussian_filter1d(mad, 0.6)
cut_peaks, props = find_peaks(mad, height=19.0, distance=2, prominence=11.0)
# Keep strongest peak in runs of frames within 3 frames if overlapping? hard cuts can be 2 frames apart in micro montage.
cuts_frames = [0] + [int(i) for i in cut_peaks if i > 0] + [nframes]
shots = []
for idx in range(len(cuts_frames)-1):
    a, b = cuts_frames[idx], cuts_frames[idx+1]
    t_a = a / fps_v
    t_b = b / fps_v
    shots.append({"id": idx, "f0": a, "f1": b, "t0": round(t_a, 4), "t1": round(t_b, 4),
                  "dur": round(t_b-t_a, 4), "frames": b-a,
                  "track_t0": round(t_a + lag_off, 4), "track_t1": round(t_b + lag_off, 4),
                  "bright": round(float(M[a:b,1].mean()),3), "sat": round(float(M[a:b,4].mean()),3),
                  "center_bias": round(float(M[a:b,5].mean()),2)})

# Extract representative frame at middle of each shot + first frame for flash study
cap = cv2.VideoCapture(REFVID)
shot_reps = []
for s in shots:
    mid = (s["f0"] + s["f1"] - 1)//2
    cap.set(cv2.CAP_PROP_POS_FRAMES, mid)
    ok, fr = cap.read()
    if ok:
        th = cv2.resize(fr, (320,136), interpolation=cv2.INTER_AREA)
        shot_reps.append((s["id"], s["t0"], s["dur"], th))
cap.release()

def make_sheets(items, labeler, prefix, cols=4, rows=4, tw=400, thh=170):
    per = cols*rows
    out_paths = []
    for k in range(0, len(items), per):
        chunk = items[k:k+per]
        sheet = np.full((rows*(thh+28)+12, cols*(tw+12)+12, 3), 18, np.uint8)
        for j, it in enumerate(chunk):
            r, c = divmod(j, cols)
            x = 12 + c*(tw+12)
            y0 = 12 + r*(thh+28)
            im = cv2.resize(it[-1], (tw, thh), interpolation=cv2.INTER_AREA)
            sheet[y0:y0+thh, x:x+tw] = im
            txt = labeler(it)
            cv2.putText(sheet, txt, (x, y0+thh+19), cv2.FONT_HERSHEY_SIMPLEX, 0.48, (230,235,240), 1, cv2.LINE_AA)
        p = os.path.join(REF_DIR, f"{prefix}_{k//per:02d}.jpg")
        cv2.imwrite(p, sheet, [cv2.IMWRITE_JPEG_QUALITY, 88])
        out_paths.append(p)
    return out_paths

shot_sheets = make_sheets(shot_reps, lambda it: f"S{it[0]:03d} {it[1]:6.2f}s d={it[2]:.2f}", "shots", 4, 4, 360, 153)
dense_items = [(f, t, img) for (f,img), (f2,t) in zip(thumbs, [(f,f/fps_v) for f,_ in thumbs])]
dense_sheets = make_sheets(dense_items, lambda it: f"{it[1]:6.3f}s f{it[0]}", "dense3f", 5, 5, 300, 128)

durs = np.array([s['frames'] for s in shots if s['id']>0 and s['f1']-s['f0']>0])
short_shots = shots[1:]
cut_track = np.array([s['track_t0'] for s in short_shots])
# Distance to nearest beat and nearest 16th subdivision given tempo
beat_period = 60.0 / tempo_val
phase_dist = np.abs(((cut_track - beat_times[0] + beat_period/2) % beat_period) - beat_period/2) if len(beat_times) else np.zeros(len(cut_track))

# Hue/saturation overview from shots
bright_all = float(M[:,1].mean())
dark_share = float((M[:,2] > 0.55).mean())
white_flash_share = float((M[:,3] > 0.45).mean())

# Plots
times = np.arange(len(rms))/fps_a
fig, axes = plt.subplots(5, 1, figsize=(22, 14), sharex=True, constrained_layout=True)
axes[0].plot(np.linspace(0,dur,len(y))[::32], y[::32], lw=0.25, color='#9db8b8')
axes[0].set_ylabel('waveform')
librosa.display.specshow(Sdb, sr=sr, hop_length=hop, x_axis='time', y_axis='log', ax=axes[1], cmap='magma')
axes[1].set_ylabel('log Hz')
for arr, name, col in [(b_sub,'sub20-80','#e63946'),(b_kick,'kick60-150','#f4a261'),(b_mid,'mid500-2k5','#2a9d8f'),(b_hi,'hi2k5-9k','#457b9d')]:
    axes[2].plot(times, gaussian_filter1d(norm01(arr),3), label=name, lw=0.9, color=col)
axes[2].legend(loc='upper right', ncol=4); axes[2].set_ylabel('band energy norm')
axes[3].plot(times, norm01(onset_env), color='white', lw=0.4)
axes[3].set_facecolor('#161b22'); axes[3].set_ylabel('onset strength')
axes[4].plot(np.arange(len(nov_s)), nov_s, color='#e9c46a'); axes[4].set_ylabel('structure novelty (sec)')
for b in beat_times[::4]:
    axes[2].axvline(b, color='white', alpha=0.06, lw=0.5)
for ax in axes:
    ax.grid(alpha=0.15)
fig.savefig(os.path.join(ANA, 'audio_overview.png'), dpi=120)
plt.close(fig)

# 10s-detail plots for 6 regions with onsets and beat grid
detail_windows = [(0,30),(30,65),(65,100),(100,140),(140,180),(180,225),(225,265),(265,299)]
for di,(a,b) in enumerate(detail_windows):
    ia, ib = int(a*fps_a), min(len(rms), int(b*fps_a))
    fig, axs = plt.subplots(3,1,figsize=(20,7),sharex=True,constrained_layout=True)
    ta = times[ia:ib]
    axs[0].plot(ta, norm01(rms[ia:ib]), color='#a8dadc', label='RMS')
    axs[0].plot(ta, gaussian_filter1d(norm01(b_kick[ia:ib]),2), color='#e76f51', alpha=.8, label='60-150Hz')
    axs[0].plot(ta, gaussian_filter1d(norm01(b_hi[ia:ib]),2), color='#e9c46a', alpha=.8, label='2.5-9kHz')
    axs[0].legend(loc='upper right'); axs[0].set_title(f'{a}-{b}s dynamics & bands')
    axs[1].plot(ta, norm01(onset_env[ia:ib]), color='#f4a261', lw=0.9)
    axs[1].set_title('Onset envelope')
    librosa.display.specshow(Sdb[:,ia:ib], sr=sr, hop_length=hop, x_axis='time', y_axis='log', ax=axs[2], cmap='magma')
    axs[2].set_xlim(ta[0], ta[-1])
    for bt in beat_times:
        if a <= bt <= b:
            for ax in axs: ax.axvline(bt, color='cyan', alpha=0.22, lw=0.6)
    for ot in onset_times:
        if a <= ot <= b:
            axs[1].axvline(ot, color='magenta', alpha=0.18, lw=0.5)
    fig.savefig(os.path.join(ANA, f'audio_detail_{a:03d}_{b:03d}.png'), dpi=105)
    plt.close(fig)

# Save frame-level arrays compressed
np.savez_compressed(os.path.join(ANA, 'features.npz'),
                    sr=sr, hop=hop, rms=rms, b_sub=b_sub, b_kick=b_kick, b_low=b_low,
                    b_mid=b_mid, b_hi=b_hi, b_air=b_air, cent=cent, flat=flat, zcr=zcr,
                    chroma=chroma, onset_env=onset_env, beat_times=beat_times,
                    ref_metrics=M, ref_mad=mad, novel_sec=nov_s)

summary = {
    "duration": dur, "sr": sr, "tempo_bpm": tempo_val, "beat_count": len(beat_times),
    "first_beats": [round(float(x),4) for x in beat_times[:32]],
    "beat_intervals_median": float(np.median(np.diff(beat_times))),
    "tempo_curve_8s": tempo_curve,
    "onset_count": len(onset_times), "strong_onset_count": len(strong_onsets),
    "novelty_peaks_sec": [int(x) for x in novelty_peaks],
    "ref_offset_sec": lag_off, "ref_corr_coef": corr_coef,
    "ref_shot_count_est": len(short_shots),
    "ref_frames_percentiles": {str(p): float(np.percentile(durs,p)) for p in [10,25,50,75,90,95]} if len(durs) else {},
    "ref_shots_under_0_25s_share": float(np.mean(durs < 0.25*fps_v)) if len(durs) else 0,
    "ref_shots_under_0_5s_share": float(np.mean(durs < 0.5*fps_v)) if len(durs) else 0,
    "ref_bright_mean": bright_all, "ref_dark_frame_share": dark_share,
    "ref_white_flash_share": white_flash_share,
    "ref_center_bias_median": float(np.median(M[:,5])),
    "ref_cut_to_beat_median_ms": float(np.median(phase_dist)*1000) if len(phase_dist) else None,
    "ref_cut_to_beat_within_60ms_share": float(np.mean(phase_dist < 0.06)) if len(phase_dist) else None,
}
json.dump(summary, open(os.path.join(ANA,'analysis_summary.json'),'w',encoding='utf-8'), indent=2, ensure_ascii=False)
json.dump(shots, open(os.path.join(REF_DIR,'ref_shots.json'),'w',encoding='utf-8'), indent=2, ensure_ascii=False)
json.dump(strong_onsets, open(os.path.join(ANA,'strong_onsets.json'),'w',encoding='utf-8'), indent=1)
print(json.dumps(summary, indent=2, ensure_ascii=False), flush=True)
print(f"Shot sheets: {len(shot_sheets)}, dense sheets: {len(dense_sheets)}", flush=True)
