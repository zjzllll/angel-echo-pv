import os, subprocess, numpy as np, av, imageio_ffmpeg, librosa
from scipy.signal import correlate
FF = imageio_ffmpeg.get_ffmpeg_exe()
from pathlib import Path
d = str(Path(__file__).resolve().parents[1] / 'render/seg_test')
lst = os.path.join(d, 'list.txt')
au = str(Path(__file__).resolve().parents[1].parent / 'Silentroom - Angel Echo.mp3')
mp4 = os.path.join(d, 'out.mp4')
r = subprocess.run([FF,'-y','-loglevel','warning','-f','concat','-safe','0','-i',lst,'-i',au,'-map','0:v:0','-map','1:a:0','-c:v','copy','-c:a','aac','-b:a','320k','-ar','48000','-movflags','+faststart',mp4], capture_output=True, text=True)
print('rc', r.returncode, r.stderr[-600:])
c = av.open(mp4)
n = sum(1 for _ in c.decode(video=0))
print('decoded video frames', n, 'expected 144', 'container dur', round(c.duration/1e6, 4))
c.close()
# audio sync test vs original mp3
c = av.open(mp4)
chunks = []
for pkt in c.demux(audio=0):
    for fr in pkt.decode():
        chunks.append(fr.to_ndarray())
c.close()
ao = np.concatenate(chunks, axis=-1)
print('audio dtype', ao.dtype, 'shape', ao.shape)
ao = ao.astype(np.float32) / (32768.0 if ao.dtype in (np.int16, np.int32) else 1.0)
if ao.ndim > 1: ao = ao.mean(axis=0)
y, sr = librosa.load(au, sr=48000, mono=True, duration=4.0)
n0 = min(len(y), len(ao), int(3.5*sr))
x1 = y[:n0]-y[:n0].mean(); x2 = ao[:n0]-ao[:n0].mean()
cc = correlate(x1, x2, mode='full', method='fft')
lags = np.arange(-len(x2)+1, len(x1))
m = np.abs(lags) < 2400
idx = np.where(m)[0][np.argmax(cc[m])]
print('lag samples', int(lags[idx]), 'ms', round(lags[idx]/48.0, 3), 'corr', round(float(cc[idx]/(np.linalg.norm(x1)*np.linalg.norm(x2))), 4))
