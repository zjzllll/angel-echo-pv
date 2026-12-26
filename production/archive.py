import requests,time,os,sys,random
from pathlib import Path
base='http://127.0.0.1:8188/'
def node(t,**kw):return dict(class_type=t,inputs=kw)
def draw(i,p,seed):
 out=Path('plates/%03d.png'%i)
 if out.exists():return
 graph={'1':node('UNETLoader',unet_name='anima-turbo-v1.1.safetensors',weight_dtype='default'),
 '2':node('CLIPLoader',clip_name='qwen_3_06b_base.safetensors',type='qwen_image',device='default'),
 '3':node('VAELoader',vae_name='qwen_image_vae.safetensors'),
 '4':node('CLIPTextEncode',clip=['2',0],text=p),
 '5':node('CLIPTextEncode',clip=['2',0],text='low quality, signature, watermark, text, colorful, cartoon, anime, abstract'),
 '6':node('EmptyLatentImage',width=1216,height=576,batch_size=1),
 '7':node('KSampler',model=['1',0],positive=['4',0],negative=['5',0],latent_image=['6',0],seed=seed,steps=9,cfg=1.4,sampler_name='euler',scheduler='simple',denoise=1.0),
 '8':node('VAEDecode',samples=['7',0],vae=['3',0]),'9':node('PreviewImage',images=['8',0])}
 r=requests.post(base+'prompt',json={'prompt':graph})
 if not r.ok:print(r.text[:1500]);quit()
 pid=r.json()['prompt_id'];t=time.time()
 while True:
  time.sleep(1)
  hist=requests.get(base+'history/'+pid).json().get(pid)
  if hist:
   if '9' not in hist['outputs']:print(str(hist['status'])[-1600:]);quit()
   im=hist['outputs']['9']['images'][0];out.write_bytes(requests.get(base+'view',params=im).content)
   print(i,round(time.time()-t,1),out,flush=True);break
Path('plates').mkdir(exist_ok=True)
for i,line in enumerate(Path('archive.txt').read_text('utf-8-sig').splitlines()):
 if not line: continue
 if line.startswith('#'):style=line[1:];continue
 draw(i,style+' '+line,73433+i)

