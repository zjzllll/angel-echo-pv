import av,glob,subprocess,os,sys,shutil
from pathlib import Path
root=Path(__file__).parent.resolve()
os.chdir(root)
ff=glob.glob('../production/deps/imageio_ffmpeg/binaries/*.exe')[0]
def movie(infile,dst):
 s=av.open(infile).streams.video[0]
 assert (s.frames,s.width,s.height,s.average_rate)==(8976,1920,864,30),(s.frames,s.width,s.height,s.average_rate)
 a=[';FFMETADATA1','title=Angel Echo II | The Listening Machine','artist=Silentroom']
 starts=[0,1212,2424,3637,4849,7275,8976]
 for i,k in enumerate(['Sounding','Immersion','Incubation','The Choir','Rupture','Afterimage']):
  a+=['[CHAPTER]','TIMEBASE=1/30','START='+str(starts[i]),'END='+str(starts[i+1]),'title='+k]
 Path('chapters.ffmeta').write_text('\n'.join(a)+'\n')
 subprocess.run([ff,'-hide_banner','-loglevel','warning','-y','-i',infile,'-i','../Silentroom - Angel Echo.mp3','-i','chapters.ffmeta','-map','0:v:0','-map','1:a:0','-map_chapters','2','-map_metadata','2','-c:a','copy','-c:v','h264_nvenc','-profile:v','high','-preset','p6','-rc','vbr','-cq','16','-b:v','0','-g','90','-pix_fmt','yuv420p','-color_primaries','bt709','-colorspace','bt709','-color_trc','bt709','-video_track_timescale','30000','-movie_timescale','44100','-movflags','+faststart',dst],check=True)
 print('output',dst,os.path.getsize(dst),flush=True)
 subprocess.run([ff,'-loglevel','error','-ss','20.78','-i',dst,'-frames:v','1','-q:v','2','-y','../Angel Echo II.jpg'],check=True)
def check():
 for name in ['verify','audit']:
  with open(name+'.log','w',encoding='utf8') as f:subprocess.run([sys.executable,name+'.py'],stdout=f,stderr=subprocess.STDOUT,check=True)
if __name__=='__main__':
 if 'check' not in sys.argv:movie('Composite.mov','../Angel Echo II.mp4')
 check()

