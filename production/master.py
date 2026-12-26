from render import *
import shutil
import sys
if __name__=='__main__':
 Path('reels').mkdir(exist_ok=True)
 if 'mux' not in sys.argv:
  if 'split' in sys.argv:
   encode(0,385,'a')
   while not Path('plates/055.png').exists():time.sleep(2)
   time.sleep(1)
   encode(385,len(rows),'b')
   Path('reels/order.txt').write_text("file 'a.mp4'\nfile 'b.mp4'\n")
   subprocess.run([ff,'-hide_banner','-loglevel','error','-y','-f','concat','-safe','0','-i','reels/order.txt','-c','copy','reels/master.mp4'],check=True)
  else:encode(0,len(rows),'master')
 lines=[';FFMETADATA1','title=Angel Echo | A Sounding in Six Parts','artist=Silentroom']
 starts=[0]+[int(r[0]) for r in rows if r[12]=='chapter'][1:]+[8976]
 for a,b,name in zip(starts,starts[1:],['The Sounding','Dry Baptism','A Living Alphabet','The Choir','The Breach','Afterimage']):
  lines+=['[CHAPTER]','TIMEBASE=1/30','START='+str(a),'END='+str(b),'title='+name]
 Path('reels/chapters.ffmeta').write_text('\n'.join(lines)+'\n')
 subprocess.run([ff,'-y','-loglevel','error','-i','reels/master.mp4','-i',glob.glob('../Silentroom*.mp3')[0],'-i','reels/chapters.ffmeta','-map','0:v:0','-map','1:a:0','-map_chapters','2','-map_metadata','2','-c','copy','-video_track_timescale','30000','-movie_timescale','44100','-movflags','+faststart','../Angel Echo.mp4'],check=True)


