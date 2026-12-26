# -*- coding: utf-8 -*-
"""Music-driven chapter segmentation and 24fps-locked control curves for MV rendering."""
import os, json
import numpy as np
import librosa
from scipy.signal import find_peaks
from scipy.ndimage import gaussian_filter1d

from pathlib import Path
ROOT = str(Path(__file__).resolve().parents[1])
ANA = os.path.join(ROOT, "analysis")
os.makedirs(ANA, exist_ok=True)
AUDIO = os.path.join(os.path.dirname(ROOT), "Silentroom - Angel Echo.mp3")

y, sr = librosa.load(AUDIO, sr=22050, mono=True)
dur = len(y)/sr
hop = 256
S = np.abs(librosa.stft(y, n_fft=2048, hop_length=hop))
Sdb = librosa.amplitude_to_db(S, ref=np.max)
freqs = librosa.fft_frequencies(sr=sr, n_fft=2048)
t = np.arange(S.shape[1])*hop/sr
rms = librosa.feature.rms(S=S, hop_length=hop)[0]
cent = librosa.feature.spectral_centroid(S=S, sr=sr, hop_length=hop)[0]
flat = librosa.feature.spectral_flatness(S=S, hop_length=hop)[0]
mfcc = librosa.feature.mfcc(S=Sdb, sr=sr, n_mfcc=20, hop_length=hop)
chroma = librosa.feature.chroma_cqt(y=y, sr=sr, hop_length=hop)

def be(fn, a, b):
    m=(freqs>=a)&(freqs<b)
    return np.sqrt(np.mean(S[m]**2, axis=0))

bands = [be(None,20,70), be(None,70,160), be(None,160,600), be(None,600,2500), be(None,2500,9000), be(None,9000,16000)]
def nrm(x):
    lo,hi=np.percentile(x,[5,98]); return np.clip((x-lo)/(hi-lo+1e-9),0,1)
bn = [nrm(x) for x in bands]

# HPSS for percussive / harmonic onset channels
harm, perc = librosa.effects.hpss(y)
hop_o = 128
o_all = librosa.onset.onset_strength(y=y, sr=sr, hop_length=hop_o, aggregate=np.mean)
o_per = librosa.onset.onset_strength(y=perc, sr=sr, hop_length=hop_o, aggregate=np.median)
o_harm = librosa.onset.onset_strength(y=harm, sr=sr, hop_length=hop_o, aggregate=np.median)
t_o = np.arange(len(o_all))*hop_o/sr

# Bar grid: half-time bar at 95 BPM = 2.52631579s; fitted phase -0.0395s
bar = 4*60/95.0
bar_t0 = -0.03947
starts=[]; feats=[]
for k in range(-1, int((dur-bar_t0)/bar)+2):
    a = bar_t0 + k*bar; b = a+bar
    if b < 0 or a > 296: continue
    m = (t>=max(0,a)) & (t<min(dur,b))
    if m.sum()<4: continue
    mo = (t_o>=max(0,a)) & (t_o<min(dur,b))
    # spectral bands normalized per-bar inside feature separately
    v = np.concatenate([
        mfcc[:,m].mean(1)/12.0,
        mfcc[:,m].std(1)/10.0,
        chroma[:,m].mean(1)*2.5,
        [np.log(np.mean(rms[m])+1e-6)*1.2, np.mean(cent[m])/1000.0, np.mean(flat[m])*400.0],
        [np.mean(bn[i][m]) for i in range(6)],
        [np.max(o_per[mo])/(np.percentile(o_per,95)+1e-6) if mo.sum() else 0]
    ])
    starts.append(max(0.0, a))
    feats.append(v)
F = np.array(feats).T
Fz = (F - F.mean(1, keepdims=True))/(F.std(1, keepdims=True)+1e-6)
N = Fz.shape[1]

# Optimal contiguous segmentation (SSE) DP for K=16..26, choose elbow on cost reduction
# Precompute segment cost using prefix sums
Fs = Fz.T  # N x D
cs = np.vstack([np.zeros((1,Fs.shape[1])), np.cumsum(Fs,axis=0)])
cs2 = np.concatenate([[0], np.cumsum(np.sum(Fs**2,axis=1))])
def seg_cost(i,j): # [i,j)
    if j<=i: return 1e9
    s = cs[j]-cs[i]
    n = j-i
    return float(cs2[j]-cs2[i] - np.sum(s*s)/n)

maxK = 28
dp = np.full((maxK+1,N+1), np.inf); prev = np.full((maxK+1,N+1), -1, int)
dp[0,0]=0
for k in range(1,maxK+1):
    for j in range(k*3, N+1):  # each chapter >= ~3 bars (~7.6s) unless very tail
        # allow final tiny segment only at end
        for i in range((k-1)*3, j-2):
            c = dp[k-1,i] + seg_cost(i,j)
            if c < dp[k,j]: dp[k,j]=c; prev[k,j]=i

costs = [(k, dp[k,N]) for k in range(12,maxK+1)]
print("DP costs:", [(k, round(c,1)) for k,c in costs])
# Pick K where improvement drops sharply and musical macro structure matches
# Print boundaries for K=20, 22, 24
bestK = 22
k = bestK; j = N; bounds=[]
while k>0 and j>0:
    i = prev[k,j]
    if i<0: i=0
    bounds.append((int(i),int(j))); j=i; k-=1
bounds=bounds[::-1]
segments=[]
for idx,(a,b) in enumerate(bounds):
    t0 = 0.0 if idx==0 else starts[a]
    t1 = dur if b==N else starts[b]
    m = (t>=t0)&(t<t1)
    mo=(t_o>=t0)&(t_o<t1)
    pk,_ = find_peaks(o_per[(t_o>=t0)&(t_o<min(t1,dur))], height=np.percentile(o_per,65), distance=int(0.06*sr/hop_o)) if t1>t0 else ([],None)
    on_rate = len(pk)/max(t1-t0,0.01)
    segments.append({
        "index":idx, "bar_i0":int(a), "bar_i1":int(b),
        "t0":round(float(t0),4), "t1":round(float(t1),4), "dur":round(float(t1-t0),3),
        "rms_db":round(float(20*np.log10(np.sqrt(np.mean(rms[m]**2))+1e-9)),2),
        "centroid_hz":round(float(np.mean(cent[m])),1),
        "flatness":round(float(np.mean(flat[m])),4),
        "onset_per_sec":round(float(on_rate),2),
        "band_sub":round(float(np.mean(bn[0][m])),3),
        "band_kick":round(float(np.mean(bn[1][m])),3),
        "band_low":round(float(np.mean(bn[2][m])),3),
        "band_mid":round(float(np.mean(bn[3][m])),3),
        "band_hi":round(float(np.mean(bn[4][m])),3),
        "chroma_mean":np.round(chroma[:,m].mean(1),3).tolist()
    })
    print(f"Ch{idx+1:02d} {t0:7.3f}-{t1:7.3f} ({t1-t0:5.2f}s, bars {b-a:2d}) rms {segments[-1]['rms_db']:5.1f}dB cent {segments[-1]['centroid_hz']:4.0f} on/s {on_rate:4.1f} flat {segments[-1]['flatness']:.3f} hi {segments[-1]['band_hi']:.2f}")

# High-resolution 24fps control curves
FPS=24
NFRAMES=int(round(299.1666667*FPS))  # 7180
vt = np.arange(NFRAMES)/FPS
def interp_to_v(x, tx=t):
    return np.interp(vt, tx, x)

curves = {
    "fps":FPS, "n_frames":NFRAMES, "duration":NFRAMES/FPS,
    "bar_sec":bar, "bar_t0":bar_t0,
    "bpm_half":95.0, "bpm_double":190.0,
    "quarter_sec":60/190.0, "sixteenth_sec":60/190/4,
    "t16_phase":0.0085,
    "rms":np.round(interp_to_v(nrm(rms)),4).tolist(),
    "centroid":np.round(interp_to_v(cent/3500),4).tolist(),
    "flatness":np.round(interp_to_v(np.clip(flat/0.035,0,1.5)),4).tolist(),
    "sub":np.round(interp_to_v(bn[0]),4).tolist(),
    "kick":np.round(interp_to_v(bn[1]),4).tolist(),
    "low":np.round(interp_to_v(bn[2]),4).tolist(),
    "mid":np.round(interp_to_v(bn[3]),4).tolist(),
    "hi":np.round(interp_to_v(bn[4]),4).tolist(),
    "air":np.round(interp_to_v(bn[5]),4).tolist(),
    "onset_perc":np.round(interp_to_v(o_per, t_o)/np.percentile(o_per,98),4).tolist(),
    "onset_all":np.round(interp_to_v(o_all, t_o)/np.percentile(o_all,98),4).tolist(),
    "onset_harm":np.round(interp_to_v(o_harm, t_o)/np.percentile(o_harm,98),4).tolist(),
}
for key in ["onset_perc","onset_all","onset_harm"]:
    curves[key] = [round(float(min(1.5,x)),4) for x in curves[key]]

# Detect specific transient families: kick-like low pulse, snare/hi crack, stutter/glitch bursts (dense >10 events/s)
def snap16(tg):
    fr = int(round(tg*FPS))
    return max(0, min(NFRAMES-1, fr))
onsets_per = librosa.onset.onset_detect(onset_envelope=o_per, sr=sr, hop_length=hop_o, delta=0.13, wait=int(0.045*sr/hop_o), units='time')
onsets_harm = librosa.onset.onset_detect(onset_envelope=o_harm, sr=sr, hop_length=hop_o, delta=0.16, wait=int(0.08*sr/hop_o), units='time')
# envelope smooth at 0.12s to find glitch density (rapid high peaks)
hi_env = np.interp(t_o, t, bn[4])
dens_pk,_ = find_peaks(gaussian_filter1d(o_per,8), height=np.percentile(o_per,72), distance=int(.09*sr/hop_o))
density_mask = np.zeros(len(t_o),bool)
for p in dens_pk: density_mask[max(0,p-12):min(len(t_o),p+13)] = True
density_sm = gaussian_filter1d(density_mask.astype(float), int(.15*sr/hop_o))
glitch_times = t_o[density_sm > 0.42]

chapters_meta = {
    "segments":segments,
    "chapters_meta_only":True,
    "bar_grid":{"bar_sec":bar, "t0":bar_t0, "note":"4 quarter notes at 95 BPM (= 2 bars of 190 double-time)"},
    "onsets_perc":np.round(onsets_per,4).tolist(),
    "onsets_harm":np.round(onsets_harm,4).tolist(),
    "sixteenth_grid_t0":curves["t16_phase"],
    "sixteenth_grid_u":curves["sixteenth_sec"],
}
json.dump(chapters_meta, open(os.path.join(ANA,"music_structure.json"),"w",encoding="utf-8"), indent=2, ensure_ascii=False)
json.dump(curves, open(os.path.join(ANA,"frame_curves_24fps.json"),"w",encoding="utf-8"), separators=(',',':'))
np.savez_compressed(os.path.join(ANA,"curves_24fps.npz"), **{k:v for k,v in curves.items() if isinstance(v,list)})
print("Saved curves for", NFRAMES, "frames, duration", NFRAMES/FPS, "onsets", len(onsets_per), "perc", len(onsets_harm), "harm")
