# -*- coding: utf-8 -*-
"""Demo A/B v2 with strict non-repeating base-source pools and refined tokens."""
import os, sys, json, subprocess, random, math, time
import numpy as np
from PIL import Image, ImageDraw
import imageio_ffmpeg, cv2

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from render_engine import Engine, PROJ

FF = imageio_ffmpeg.get_ffmpeg_exe()
AUDIO = os.path.join(os.path.dirname(PROJ), "Silentroom - Angel Echo.mp3")
OUT_DIR = os.path.join(PROJ, "out", "demos_final")
def oid(o): return o["id"] if isinstance(o,dict) else o.id
os.makedirs(OUT_DIR, exist_ok=True)

class PoolSampler:
    """Assigns unique source bases so no two shots in a demo repeat a base asset."""
    def __init__(self, eng, rng, allow_archive=True):
        self.eng=eng; self.rng=rng
        self.moss=[( "moss", m ) for m in eng.moss]
        self.arch=[("archive", a) for a in eng.archive] if allow_archive else []
        self.glsl=[("glsl", g) for g in eng.motion_lists["glsl"]]
        self.carc=[("carcass", c) for c in eng.motion_lists["carcass"]]
        self.used=set()
    def take(self, kind=None, prefer_id_prefix=None):
        def oid(o): return o["id"] if isinstance(o,dict) else o.id
        pool = {"moss":self.moss,"archive":self.arch,"glsl":self.glsl,"carcass":self.carc}[kind] if kind else (self.moss+self.arch+self.glsl)
        pool=[(k,o) for (k,o) in pool if oid(o) not in self.used]
        if prefer_id_prefix:
            pref=[(k,o) for (k,o) in pool if oid(o).startswith(prefer_id_prefix)]
            if pref: pool=pref
        if not pool:
            rem=[(k,o) for (k,o) in (self.moss+self.arch+self.glsl+self.carc) if oid(o) not in self.used]
            pool=rem if rem else self.glsl
        k,o=self.rng.choice(pool)
        self.used.add(oid(o))
        return k,o

def make_A(eng):
    rng=random.Random(1901)
    pool=PoolSampler(eng,rng)
    shots=[]
    t_start=19.40; t_end=25.40
    f0=int(round(t_start*24)); f_imp=int(round(20.17*24)); f_end=int(round(t_end*24))
    st=eng.structure; onsets=st["onsets_perc"]; t16=st["sixteenth_grid_t0"]; u16=st["sixteenth_grid_u"]

    # 1) Pre-impact: 5 wholly distinct source types on sparse onset times
    pre_cuts=[f0, int(round(19.62*24)), int(round(19.78*24)), int(round(19.93*24)), f_imp-4, f_imp]
    # ensure monotonic
    pc=[f0]
    for f in pre_cuts[1:]:
        if f-pc[-1]>=2 and f<f_imp: pc.append(f)
    pc.append(f_imp)
    pre_framings=["circular_optic","inner_window","negative_strip","inner_window","inner_window"]
    for i in range(len(pc)-1):
        a,b=pc[i],pc[i+1]
        kind,obj = pool.take(["moss","glsl","archive","moss","moss"][i])
        sh={"f0":a,"f1":b,"chapter":"Prologue","role":"pre_impact","source_kind":kind,"source_id":oid(obj),
            "framing":pre_framings[i] if not (kind=="archive") else "inner_window",
            "curve":"linear" if i%2==0 else "ease_in","curve_mode":"push_in" if i%2 else "truck_right",
            "grade":"silver" if kind=="archive" else "natural","accent":"verdigris",
            "src_start":rng.randint(0,60),"src_speed":0.7,"inner_ratio":0.40+0.06*i,"inner_ar":1.33 if kind=="archive" else 1.85,
            "optic_r":205,"strip_h":350,"label":f"SLIDE {i+3:02d}",
            "lissajous":(i==2),"liss_alpha":0.5,"bloom":0.12,"grain":4.5,"glitch":"none","seed":100+i}
        shots.append(sh)

    # 2) Emblem impact and retreat: backgrounds strictly unique, sigil shrinks to >=300px and exits cleanly
    end_sig=int(round(22.95*24))
    # Candidate cut frames on 16th grid + strong audio onsets
    cand=set()
    for n in range(int((20.0-t16)/u16), int((23.2-t16)/u16)+3):
        tt=t16+n*u16
        fr=int(round(tt*24))
        if f_imp<fr<end_sig: cand.add(fr)
    for ot in onsets:
        if 20.2<ot<22.9:
            fr=int(round(ot*24))
            if fr%4 in (1,2): cand.add(fr)
    cl=sorted(cand)
    cuts=[f_imp]
    for c in cl:
        d=c-cuts[-1]
        if d<3: continue
        # rhythmic accents + 5-10 frame holds, occasional 2-3f punctuation
        on=eng.cur("onset_perc",c)
        if d>=8 or (d>=3 and on>0.42) or (cuts[-1]>f_imp+70 and d>=4):
            cuts.append(c)
    if cuts[-1]<end_sig-4: cuts.append(end_sig)
    else: cuts[-1]=end_sig

    ncs=len(cuts)-1
    framings=["full_bleed_center","inner_window","full_bleed_center","triptych","circular_optic","inner_window","negative_strip","specimen_sheet","circular_optic","inner_window","full_bleed_center","triptych"]
    sig_widths=[880,820,740,660,590,520,450,390,330,290]
    for i in range(ncs):
        a,b=cuts[i],cuts[i+1]
        # chapter-aligned sources from early + venation pools
        kind,obj=pool.take(["moss","archive","glsl","moss"][i%4] if i>=2 else "moss")
        fr=framings[i%len(framings)]
        if kind=="archive" and fr=="full_bleed_center": fr="inner_window"
        prog=i/max(1,ncs-1)
        sw = int(880 - (880-285)*(prog**0.85)) if i<len(sig_widths)*1.2 else 285
        sh={"f0":a,"f1":b,"chapter":"Prologue","role":"emblem_reveal","source_kind":kind,"source_id":oid(obj),
            "framing":fr,"curve":["ease_out","ease_in","ease_in_out","linear"][i%4],
            "curve_mode":["push_in","truck_left","pull_out","detent"][i%4],
            "grade":["natural","silver","natural","amber_oxide"][i%4],"accent":"amber_ember" if i%3==0 else "verdigris",
            "src_start":rng.randint(0,90),"src_speed":0.9,
            "inner_ratio":0.56+0.04*(i%4),"inner_ar":[1.85,1.33,2.05][i%3],
            "tri_weights":[0.26,0.46,0.28],"optic_r":210,"strip_h":350,"paper":False,"grid":(2,2),
            "text_mode":"sigil","sigil_w":max(285,sw),"sigil_alpha":min(1.0,0.96-(max(0,prog-0.7)*2.0)),
            "label":f"FIG. {i+1:02d}","bloom":0.20 if i<4 else 0.14,"grain":4.0,
            "glitch":"solarize_bleach" if (b-a<=3 and i%4==0) else "none","glitch_amt":0.30,"seed":200+i}
        shots.append(sh)

    # 2.5 frames of black breath + a 3-frame tracked phrase card before tail burst
    br0=end_sig; br1=min(end_sig+6,f_end)
    shots.append({"f0":br0,"f1":br1,"chapter":"Prologue","role":"breath_card","source_kind":"glsl","source_id":eng.motion_lists["glsl"][0].id,
                  "black_bg":True,"framing":"full_bleed_center","text_mode":"tiny_center","text":"what the wing kept",
                  "curve":"linear","grade":"natural","glitch":"none","bloom":0.0,"grain":2.5,"seed":299})

    # 3) Tail burst 23.2-25.4: distinct source each shot, mix macro words & plates
    t_cuts=[br1]
    for ot in onsets:
        if br1/24+0.05<ot<t_end-0.04:
            fr=int(round(ot*24))
            if fr-t_cuts[-1]>=2: t_cuts.append(fr)
    for n in range(int(br1/24/u16), int(t_end/u16)+2):
        fr=int(round((t16+n*u16)*24))
        if br1<=fr<=f_end and fr-t_cuts[-1]>=4 and (fr%3==0): t_cuts.append(fr)
    t_cuts=sorted(set(t_cuts))
    tc=[t_cuts[0]]
    for c in t_cuts[1:]:
        if c>f_end: break
        d=c-tc[-1]
        if d>=2 and (d>=5 or eng.cur("onset_perc",c)>0.35): tc.append(c)
    if tc[-1]<f_end-2: tc.append(f_end)
    else: tc[-1]=f_end

    wtexts=[None,"RESIDUUM","ALA",None,"残响",None,"CORONA","MEMORIA",None,"CINIS",None,"ECHO"]
    for i in range(len(tc)-1):
        a,b=tc[i],tc[i+1]
        if b<=a: continue
        kind,obj=pool.take(["moss","archive","glsl","moss","archive"][i%5])
        d=b-a
        fr=["full_bleed_center","triptych","inner_window","circular_optic","negative_strip","specimen_sheet"][i%6]
        if kind=="archive" and fr in ("full_bleed_center","triptych"): fr="inner_window" if i%2 else "negative_strip"
        wm=wtexts[i%len(wtexts)]
        # Pure macro word flashes on 3 special 2-3f cuts
        pure_word = (i in (2,7,12) and d<=8)
        sh={"f0":a,"f1":b,"chapter":"Prologue","role":"micro_word" if pure_word else ("micro_insert" if d<=4 else "macro_tail"),
            "source_kind":kind,"source_id":oid(obj),
            "framing":"full_bleed_center" if pure_word else fr,
            "curve":["ease_out","linear","ease_in","stepped"][i%4],"curve_mode":["detent","truck_right","push_in","pull_out"][i%4],
            "grade":["natural","engrave","silver","negative","natural"][i%5],"accent":["verdigris","amber_ember","cobalt_oxide"][i%3],
            "src_start":rng.randint(0,90),"src_speed":1.1,"inner_ratio":0.54,"inner_ar":1.33,"strip_h":350,"grid":(2,1) if i%2 else (2,2),
            "black_bg":pure_word,"text_mode":"tiny_center" if pure_word else ("margin_note" if (wm and d>=7) else None),
            "text":wm or "SPECIMEN","text_color":"bone","label":f"PLATE {i+4}","code":f"PLATE {i+4}",
            "glitch":"none" if pure_word else (["none","ifdrop_layer","bayer_lattice","droste"][i%4]),
            "glitch_amt":0.42,"carcass_idx":i%10,"carcass_start":20+(i*7)%60,"carcass_blend":"screen",
            "bloom":0.14,"grain":4.2,"seed":400+i}
        shots.append(sh)

    shots=sorted(shots,key=lambda x:x["f0"])
    return normalize_shots(shots,f0,f_end)

def make_B(eng):
    rng=random.Random(19190)
    pool=PoolSampler(eng,rng)
    shots=[]
    t_start=110.40; t_end=116.40
    f0=int(round(t_start*24)); f_end=int(round(t_end*24))
    st=eng.structure; onsets=st["onsets_perc"]; t16=st["sixteenth_grid_t0"]; u16=st["sixteenth_grid_u"]

    # Rhythmic sixteenth patterns + percussive onsets
    patterns=[[4,2,2,3,2,3,4,2,4,2,2,2],[2,2,4,3,3,2,1,1,2,4,4,4],[4,4,2,2,2,2,6,2,2,2,2]]
    raw=[]
    n0=int((t_start-t16)/u16)-2
    for bi in range(6):
        pat=patterns[bi%3]; s=0
        for ds in pat:
            tt=t16+(n0+bi*16+s)*u16; s+=ds
            if t_start<tt<t_end: raw.append(int(round(tt*24)))
    for ot in onsets:
        if t_start<=ot<=t_end:
            fr=int(round(ot*24))
            raw.append(fr)
    raw=sorted(set(raw))
    cuts=[f0]
    for c in raw:
        if c>=f_end: continue
        d=c-cuts[-1]
        if d>=2 and (d>=4 or eng.cur("onset_perc",c)>0.40): cuts.append(c)
    # cap >22 frame runs by mid split on 16th
    cc=[cuts[0]]
    for c in cuts[1:]:
        p=cc[-1]
        while c-p>22:
            cc.append(p+max(6,min(12,(c-p)//2))); p=cc[-1]
        if c>p: cc.append(c)
    cc[-1]=f_end

    melt_windows=[(111.15,111.95,0),(113.35,114.10,1),(115.05,115.85,2)]
    bag=(lambda r: r.sample(["ALA","AGAIN","CINIS","CORONA","NULLA VOX","STILL","NERVUS","OSSIDA","CICATRIX","RESIDUUM","MEMORIA","UMBRA","PHOSPHOR","VESPER","CHORUS","LUMEN","SPECULUM","MATERIA","POLYPUS","AETHER","CRISTA","UMA", "未完成的显形", "残响"], 23))(rng)
    used_pairs=set()
    last_word={}

    sh_idx=0
    for i in range(len(cc)-1):
        a,b=cc[i],cc[i+1]
        if b<=a: continue
        ta,tb=a/24.0,b/24.0; d=b-a
        in_melt=None
        for m0,m1,mm in melt_windows:
            if ta>=m0-0.04 and tb<=m1+0.08: in_melt=mm; break

        # Word insert: pure black tracked word OR paper cutout patch over dark evidence (never repeating text in same mode)
        if d<=4 and (sh_idx%5 in (0,1)):
            if bag:
                txt=bag.pop()
            else:
                txt="POST LUCEM"
            wmode=["tiny_center","cutout_patch","oversize_crop"][sh_idx%3]
            black=(wmode=="tiny_center")
            sh={"f0":a,"f1":b,"chapter":"Signal Schism","role":"micro_word","source_kind":"glsl",
                "source_id":eng.motion_lists["glsl"][(sh_idx*3)%len(eng.motion_lists["glsl"])].id,
                "framing":"full_bleed_center","curve":"linear","curve_mode":"push_in","grade":"solarize","accent":"cobalt_oxide",
                "src_start":rng.randint(0,60),"black_bg":black,"text_mode":wmode,"text":txt,
                "text_color":"void_ink" if (wmode=="oversize_crop" and not black) else "bone",
                "glitch":"none" if black else "ifdrop_layer","glitch_amt":0.45,"carcass_idx":(i+3)%10,"carcass_start":(i*11)%80,
                "bloom":0.08,"grain":5.0,"seed":700+sh_idx}
            shots.append(sh); sh_idx+=1; continue

        kind,obj=pool.take(["moss","glsl","moss","carcass","archive","glsl"][sh_idx%6])
        if kind=="archive":
            fr=["inner_window","specimen_sheet","negative_strip","circular_optic"][sh_idx%4]
        elif kind=="glsl":
            fr=["full_bleed_center","deep_field_trace","circular_optic"][sh_idx%3]
        elif kind=="carcass":
            fr=["full_bleed_center","inner_window","triptych"][sh_idx%3]
        else:
            fr=["full_bleed_center","inner_window","triptych","circular_optic","specimen_sheet","inner_window"][sh_idx%6]

        grade=["natural","natural","silver","engrave","amber_oxide","negative"][sh_idx%6]
        glitch="none"; g_amt=0.5
        if in_melt is not None:
            glitch="pframe_mosh"; g_amt=0.88+0.04*(sh_idx%3)
        elif d<=4:
            glitch=["bayer_lattice","spot_screen","ifdrop_layer","field_parity"][sh_idx%4]; g_amt=0.85
        else:
            glitch=["none","ifdrop_layer","bayer_lattice","spot_screen","droste","solarize_bleach"][(sh_idx//2)%6]
            g_amt=0.42 if glitch in ("ifdrop_layer","droste") else 0.78

        mreset=False
        if in_melt is not None:
            # first shot within its melt window resets buffer; subsequent carry
            mreset = not any(x.get("role")=="melt_macro" and x.get("mosh_mode")==in_melt and abs(x["f1"]-a)<6 for x in shots[-4:])

        sh={"f0":a,"f1":b,"chapter":"Signal Schism","role":"melt_macro" if in_melt is not None else ("micro_insert" if d<=4 else "macro_cut"),
            "source_kind":kind,"source_id":oid(obj),"framing":fr,
            "curve":["ease_out","ease_in","linear","stepped","ease_in_out"][sh_idx%5],
            "curve_mode":["push_in","detent","truck_right","pull_out"][sh_idx%4],
            "grade":grade,"accent":["cobalt_oxide","verdigris","amber_ember","bone"][sh_idx%4],
            "src_start":rng.randint(0,110),"src_speed":1.2 if d<=4 else 1.0,
            "inner_ratio":[0.50,0.68,0.80][sh_idx%3],"inner_ar":[1.33,1.85,1.0][sh_idx%3],"optic_r":195+sh_idx%35,"strip_h":350,
            "tri_weights":[[0.22,0.54,0.24],[0.4,0.2,0.4],[0.3,0.35,0.35]][sh_idx%3],"tri_erosion":(sh_idx%5==0),
            "paper":(sh_idx%11==0),"grid":(3,1) if sh_idx%2 else (2,2),
            "glitch":glitch,"glitch_amt":g_amt,"mosh_reset":mreset,"mosh_mode":in_melt if in_melt is not None else 0,
            "carcass_idx":sh_idx%10,"carcass_start":(sh_idx*13)%90,"carcass_blend":"screen",
            "mask_shape":"circle" if sh_idx%2 else "rect","screen_ang1":15+(sh_idx%3)*15,
            "text_mode":"margin_note" if (d>=9 and sh_idx%7==0) else None,
            "text":["what the wing kept after the sound had left","the specimen opened on the seventh exposure"][sh_idx%2],
            "code":f"FIELD {sh_idx%9:02d}","label":f"SPEC. {sh_idx%40:02d}",
            "lissajous":(in_melt is not None and sh_idx%2==0),"liss_span":16+sh_idx%15,"liss_color":"bone","liss_alpha":0.48,
            "bloom":0.14,"grain":4.5,"seed":800+sh_idx}
        shots.append(sh); sh_idx+=1
    return normalize_shots(sorted(shots,key=lambda x:x["f0"]),f0,f_end)

def normalize_shots(shots,f0,f_end):
    out=[]; cursor=f0
    for s in shots:
        s=dict(s)
        if s["f1"]<=cursor: continue
        if s["f0"]<cursor: s["f0"]=cursor
        if s["f1"]>f_end: s["f1"]=f_end
        if s["f1"]>s["f0"]:
            out.append(s); cursor=s["f1"]
        if cursor>=f_end: break
    if cursor<f_end and out:
        last=dict(out[-1]); last["f0"]=cursor; last["f1"]=f_end; out.append(last)
    return out

def render_and_check(eng, label, builder):
    shots=builder(eng)
    f0=shots[0]["f0"]; f_end=shots[-1]["f1"]; n=f_end-f0
    # stats and uniqueness verification
    bases=[(s["source_kind"],s["source_id"]) for s in shots if not s.get("black_bg")]
    dup_count=len(bases)-len(set(bases))
    json.dump({"label":label,"shots":shots},open(os.path.join(OUT_DIR,f"demo_{label}_shots.json"),"w",encoding="utf-8"),indent=2,ensure_ascii=False)
    print(f"Demo {label} v2: shots={len(shots)} median_frames={np.median([s['f1']-s['f0'] for s in shots])} base_dups={dup_count} micro<=4f={sum(1 for s in shots if s['f1']-s['f0']<=4)}",flush=True)

    t0=f0/24.0; dur=n/24.0
    tmp=os.path.join(OUT_DIR,f"_v2_{label}.mp4")
    out_mp4=os.path.join(OUT_DIR,f"AngelEcho_Demo_{label}_Final_1920x816.mp4")
    cmd=[FF,"-y","-loglevel","error","-f","rawvideo","-pix_fmt","rgb24","-s","1280x544","-r","24","-i","-","-an",
         "-c:v","libx264","-preset","veryfast","-crf","14","-pix_fmt","yuv420p",tmp]
    pr=subprocess.Popen(cmd,stdin=subprocess.PIPE)
    t_start=time.time(); mosh_carry=0
    uniform=sorted(set(int(round(f0+k*(n-1)/23)) for k in range(24)))
    text_firsts={s["f0"]:s for s in shots if s.get("text_mode") in ("tiny_center","oversize_crop","cutout_patch","margin_note")}
    snaps={}
    for fi in range(f0,f_end):
        active=None
        # index via bisect
        import bisect
        if not hasattr(eng,"_bisect_cache"): pass
        # shots few (~60), linear search fine
        for s in shots:
            if s["f0"]<=fi<s["f1"]: active=s; break
        if active is None:
            active=dict(shots[-1]); active["f0"]=fi; active["f1"]=fi+1
        fr=eng.compose_frame(active,fi)
        if active.get("glitch")=="pframe_mosh": mosh_carry=6
        elif mosh_carry>0:
            fr=eng.mosh.step(fr,strength=0.80*(mosh_carry/6.0),cut_reset=0.08,seed_offset=fi,mode=fi%3)
            mosh_carry-=1
            eng.prev2_frame=eng.prev_frame; eng.prev_frame=fr.copy()
        pr.stdin.write(fr.tobytes())
        if fi in uniform or fi in text_firsts:
            snaps[fi]=Image.fromarray(fr).resize((480,204),Image.Resampling.LANCZOS)
    pr.stdin.close(); pr.wait()
    print(f"Demo {label} rendered {n}f in {time.time()-t_start:.1f}s",flush=True)

    subprocess.run([FF,"-y","-loglevel","error","-i",tmp,"-ss",f"{t0:.5f}","-t",f"{dur:.5f}","-i",AUDIO,
          "-filter_complex","[0:v]scale=1920:816:flags=lanczos,unsharp=5:5:0.42:3:3:0.0,format=yuv420p[v]",
          "-map","[v]","-map","1:a","-c:v","libx264","-preset","medium","-crf","16","-r","24",
          "-c:a","aac","-b:a","256k","-ar","48000","-movflags","+faststart","-shortest",out_mp4],check=True)
    os.remove(tmp)

    sh1=Image.new("RGB",(4*480,6*228),(14,14,16)); d1=ImageDraw.Draw(sh1)
    for i,f in enumerate(uniform):
        im=snaps.get(f)
        if im is None: continue
        x=(i%4)*480; y=(i//4)*228; sh1.paste(im,(x,y))
        d1.text((x+8,y+207),f"{f/24:.3f}s f{f} (+{(f-f0)/24:.2f}s)",fill=(220,220,220))
    sh1.save(os.path.join(OUT_DIR,f"Demo_{label}_macro_sheet.jpg"),quality=92)

    # Text overlay sheet directly from in-memory exact first-frame snapshots
    titems=list(text_firsts.items())
    if titems:
        cols=3; rows=(min(len(titems),24)+cols-1)//cols
        tsh=Image.new("RGB",(cols*480,rows*230),(14,14,16)); td=ImageDraw.Draw(tsh)
        for i,(kf,s) in enumerate(titems[:24]):
            im=snaps.get(kf)
            if im is None:
                im=Image.new("RGB",(480,204),(20,20,20))
            x=(i%cols)*480; y=(i//cols)*230; tsh.paste(im,(x,y))
            td.text((x+6,y+207),f"{s.get('text_mode')} '{str(s.get('text',''))[:22]}' d={s['f1']-s['f0']}f",fill=(225,225,225))
        tsh.save(os.path.join(OUT_DIR,f"Demo_{label}_text_sheet.jpg"),quality=92)

    # Read final mp4 frames for luma stats and 2 consecutive dense strips
    cap=cv2.VideoCapture(out_mp4); allf=[]
    while True:
        ok,fr=cap.read()
        if not ok: break
        allf.append(cv2.cvtColor(fr,cv2.COLOR_RGB2GRAY).mean()/255.0)
        if len(allf)>=n: break
    cap.release()
    print(json.dumps({"label":label,"out":out_mp4,"mean_luma":round(float(np.mean(allf)),3),"frames":len(allf)},indent=2),flush=True)

if __name__=="__main__":
    eng=Engine(1280,544)
    render_and_check(eng,"A",make_A)
    render_and_check(eng,"B",make_B)
