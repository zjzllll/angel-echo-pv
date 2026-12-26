# -*- coding: utf-8 -*-
"""Render two 6-second Demo segments with original track audio and build dense frame-study sheets."""
import os, sys, json, subprocess, random, math
import numpy as np
from PIL import Image, ImageDraw
import imageio_ffmpeg

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from render_engine import Engine, PROJ
from gfx_tokens import TOKENS, text_rgba_cached

FF = imageio_ffmpeg.get_ffmpeg_exe()
AUDIO = os.path.join(os.path.dirname(PROJ), "Silentroom - Angel Echo.mp3")
OUT_DIR = os.path.join(PROJ, "out", "demos")
os.makedirs(OUT_DIR, exist_ok=True)

def make_demo_shots(eng, label):
    shots=[]
    st=eng.structure
    onsets=st["onsets_perc"]
    t16=st["sixteenth_grid_t0"]; u16=st["sixteenth_grid_u"]
    rng=random.Random(77 if label=="A" else 191)

    def nearest_onset(lo,hi):
        c=[x for x in onsets if lo<=x<=hi]
        return c if c else []

    if label=="A":
        # Pre-impact 19.40 -> impact -> 25.40
        t_start=19.40; t_end=25.40
        impact_cand=nearest_onset(20.05,20.35)
        t_imp=max(impact_cand, key=lambda t: eng.cur("onset_perc", int(t*24))) if impact_cand else 20.17
        f0=int(round(t_start*24)); f_imp=int(round(t_imp*24)); f_end=int(round(t_end*24))
        print(f"Demo A impact t={t_imp:.4f}s -> frame {f_imp}")

        # Pre-impact dark fragments snapped to nearest onsets/16ths
        pre_slots=[f0, f0+7, f0+15, f0+23, f0+31, f_imp-4, f_imp]
        # ensure strictly increasing min 3 frames
        ps=[]
        for f in pre_slots:
            f=max(f0,min(f_imp-2,f))
            if not ps or f-ps[-1]>=2: ps.append(f)
        if ps[-1]!=f_imp: ps.append(f_imp)
        moss_pre=[m for m in eng.moss if m["id"].startswith("01_I") or m["id"].startswith("02_I")]
        arch_ok=eng.archive[:20]
        framings=["inner_window","circular_optic","inner_window","negative_strip","deep_field_trace","circular_optic"]
        for i in range(len(ps)-1):
            a,b=ps[i],ps[i+1]
            m=moss_pre[i%len(moss_pre)]
            fr=framings[i%len(framings)]
            sh={
                "f0":a,"f1":b,"chapter":"Prologue","role":"pre_impact",
                "source_kind":"moss","source_id":m["id"],
                "framing":fr,"curve":"ease_in" if i%2 else "linear","curve_mode":"push_in" if i%3 else "truck_right",
                "grade":"natural" if i%3 else "silver","accent":"verdigris",
                "src_start":rng.randint(0,60),"src_speed":0.6,"inner_ratio":0.42+0.05*i,
                "text_mode":"margin_note" if i in (1,4) else None,
                "text":["an echo is not a second voice","SPEC. 07-C"][i%2],"label":"SLIDE 04/19",
                "lissajous": (i==3),"liss_alpha":0.55,"bloom":0.12,"grain":4.5,
                "glitch":"none","seed":100+i
            }
            if sh["text_mode"]=="margin_note" and i==4:
                sh["text_mode"]=None; sh["black_bg"]=True; sh["text_mode"]="tiny_center"; sh["text"]="C I C A T R I X"
            shots.append(sh)

        # Impact emblem phase: persistent AE-0 sigil shrinking while evidence backgrounds cut on onsets
        cand=set()
        for n in range(int((t_imp-0.02)*1/u16), int((t_imp+3.4)*1/u16)+2):
            t=t16+n*u16
            fr=int(round(t*24))
            if f_imp<=fr<=int(round(23.6*24)): cand.add(fr)
        # add extra percussive onset frames for irregular micro flashes
        for ot in onsets:
            if t_imp+0.6<=ot<=23.4:
                fr=int(round(ot*24))
                if fr%3==1: cand.add(fr)
        cand.add(f_imp)
        cl=sorted(cand)
        # enforce min 3-frame shot, bias to 4-14 frame shots with some 2-3 frame inserts
        cuts=[cl[0]]
        for c in cl[1:]:
            last=cuts[-1]
            dt=c-last
            # accept if >=3 frames and (on strong onset OR gap>=6 frames)
            tsec=c/24.0
            on_s=eng.cur("onset_perc",c)
            if dt>=2 and (on_s>0.42 or dt>=6 or c==cl[-1]):
                cuts.append(c)
        end_sig=int(round(23.5*24))
        if cuts[-1]<end_sig-4: cuts.append(end_sig)
        elif cuts[-1]<end_sig: cuts[-1]=end_sig

        sig_ws=[860,780,690,590,500,410,320,250,190]
        moss_imp=[m for m in eng.moss if any(m["id"].startswith(p) for p in ("01_I","02_II","03_III"))]
        glsls=eng.motion_lists["glsl"]
        for i in range(len(cuts)-1):
            a,b=cuts[i],cuts[i+1]
            m=moss_imp[(i*3)%len(moss_imp)]
            fr=["full_bleed_center","inner_window","full_bleed_center","triptych","circular_optic","inner_window","negative_strip","specimen_sheet","inner_window"][i%9]
            sh={
                "f0":a,"f1":b,"chapter":"Prologue","role":"emblem_reveal",
                "source_kind":"moss","source_id":m["id"],
                "framing":fr,"curve":["ease_out","ease_in","ease_in_out","linear"][i%4],
                "curve_mode":["push_in","truck_left","pull_out","detent"][i%4],
                "grade":["natural","natural","silver","natural"][i%4],"accent":"amber_ember" if i%2 else "verdigris",
                "src_start":rng.randint(0,80),"src_speed":0.9,
                "inner_ratio":0.62+0.03*(i%5),"inner_ar":[1.85,1.33,2.1][i%3],
                "tri_weights":[0.3,0.4,0.3] if i%2 else [0.22,0.52,0.26],
                "text_mode":"sigil" if a<end_sig-24 else None,
                "sigil_w":sig_ws[min(len(sig_ws)-1,i)] if a<end_sig-24 else 300,
                "sigil_alpha":0.92 if i>0 else 1.0,
                "label":f"FIG. {i+1:02d}", "bloom":0.22 if i<4 else 0.14, "grain":4.0,
                "glitch":"solarize_bleach" if (b-a<=4 and i%4==0) else "none","glitch_amt":0.35,
                "seed":200+i
            }
            shots.append(sh)

        # Tail 23.5-25.4 micro evidence sequence
        cuts2=[end_sig]
        for ot in onsets:
            if end_sig/24+0.06<=ot<=t_end-0.05:
                fr=int(round(ot*24))
                if fr-cuts2[-1]>=3: cuts2.append(fr)
        cuts2.append(f_end)
        glsl_pool=[g for g in glsls if g.name in ("coherent_fringes","caustic_pool","reaction_diffusion","airy_diffraction")]
        for i in range(len(cuts2)-1):
            a,b=cuts2[i],cuts2[i+1]
            if i==len(cuts2)-2 and b-a<2: continue
            # mix of archive paper specimen detail and moss / GLSL
            choice=i%4
            if choice==0 and arch_ok:
                aa=arch_ok[(i*5)%len(arch_ok)]
                sk,sid="archive",aa["id"]
                fr=["inner_window","specimen_sheet"][i%2]
            elif choice==2 and glsl_pool:
                gg=glsl_pool[(i*3)%len(glsl_pool)]
                sk,sid="glsl",gg.id
                fr=["circular_optic","deep_field_trace"][i%2]
            else:
                m=moss_imp[(i*7+5)%len(moss_imp)]
                sk,sid="moss",m["id"]
                fr=["full_bleed_center","triptych","inner_window","circular_optic"][i%4]
            words=["ALA","MEMORIA",None,"CORONA",None,"翅脉",None,"RESIDUUM"]
            wm=words[i%len(words)]
            sh={
                "f0":a,"f1":b,"chapter":"Prologue","role":"evidence_tail",
                "source_kind":sk,"source_id":sid,
                "framing":fr,"curve":["ease_out","linear","ease_in","stepped"][i%4],
                "curve_mode":["detent","truck_right","push_in","pull_out"][i%4],
                "grade":["natural","engrave","negative","silver","natural"][i%5],
                "accent":["verdigris","amber_ember","cobalt_oxide"][i%3],
                "src_start":rng.randint(0,90),"src_speed":1.1,
                "inner_ratio":0.52,"inner_ar":1.33,"paper":(i%8==0),"grid":(2,1) if i%2 else (2,2),
                "text_mode":"tiny_center" if wm and (b-a)<=7 else ("margin_note" if wm else None),
                "text":wm or "SPECIMEN","label":f"PLATE {i+4}",
                "glitch":["none","ifdrop_layer","bayer_lattice","none","droste"][(i)%5] if (b-a)>=5 else "ifdrop_layer",
                "glitch_amt":0.45,"carcass_idx":i%10,"carcass_start":20+(i*7)%60,"carcass_blend":"screen",
                "bloom":0.14,"grain":4.2,"seed":400+i
            }
            shots.append(sh)
        return sorted(shots,key=lambda x:x["f0"]), f0, f_end

    else:
        # Demo B: 110.40 - 116.40 Signal Schism
        t_start=110.40; t_end=116.40
        f0=int(round(t_start*24)); f_end=int(round(t_end*24))
        # Build music-driven slots combining 16th grid, 32nd onset syncopations and percussive peaks
        targets=[]
        n0=int((t_start-t16)/u16)-2; n1=int((t_end-t16)/u16)+2
        # groove patterns in sixteenth counts for 4-bar phrases
        patterns=[[4,2,2,3,2,3,4,2,4,2,2,2],[2,2,4,3,3,2,1,1,2,4,4,4],[4,4,2,2,2,2,6,2,2,2,2]]
        for bi in range(0,8):
            pat=patterns[bi%len(patterns)]
            base_six=n0+bi*16
            s=0
            for dur_s in pat:
                tt=t16+(base_six+s)*u16
                s+=dur_s
                if t_start+0.02<=tt<=t_end-0.02:
                    targets.append(round(tt*24))
        # Onset emphasis cuts
        for ot in onsets:
            if t_start<=ot<=t_end:
                fr=int(round(ot*24))
                targets.append(fr)

        # Merge targets with minimum 2 frames, keep strong percussive and planned groove points
        tt=sorted(set(targets))
        cuts=[f0]
        for c in tt:
            if c>=f_end: continue
            last=cuts[-1]
            d=c-last
            on=eng.cur("onset_perc",c)
            if d>=2 and (d>=4 or on>0.38):
                cuts.append(c)
        cuts.append(f_end)
        # Also cap long runs >22 frames by splitting on nearby onset or 16th
        final_cuts=[cuts[0]]
        for c in cuts[1:]:
            prev=final_cuts[-1]
            while c-prev>22:
                mid=prev+min(12, max(6,(c-prev)//2))
                final_cuts.append(mid); prev=mid
            if c>prev: final_cuts.append(c)

        moss_pool=[m for m in eng.moss if any(m["id"].startswith(p) for p in ("02_II","03_III","04_IV","05_V","06_VI"))]
        glsl_names=["reaction_diffusion","ferrofluid","coherent_fringes","marangoni_cells","thin_film","crystal_birefringence","contour_glass"]
        glsl_pool=[g for g in eng.motion_lists["glsl"] if g.name in glsl_names]

        # Designated P-frame melting intervals in seconds
        melt_windows=[(111.15,111.95,0),(113.35,114.10,1),(115.05,115.85,2)]

        words=["ALA","AGAIN","CINIS","残响","ECHOLALIA","CORONA","NULLA VOX","未完成的显形","STILL","NERVUS","OSSIDA","ECHO"]
        sh_idx=0
        for i in range(len(final_cuts)-1):
            a,b=final_cuts[i],final_cuts[i+1]
            if b<=a: continue
            ta=a/24.0; tb=b/24.0
            in_melt=None
            for m0,m1,mm in melt_windows:
                if ta>=m0-0.04 and tb<=m1+0.08:
                    in_melt=mm; break

            d=b-a
            is_micro = d<=4
            # Word / chapter-like flash cards on specific micro cuts (~40% of micro inserts)
            make_word = is_micro and (sh_idx%5 in (0,1))
            if make_word:
                # alternate pure black micro word and cutout collage patch over dark frame
                txt=words[(sh_idx*3+i)%len(words)]
                wmode=["tiny_center","cutout_patch","oversize_crop"][sh_idx%3]
                black = (wmode=="tiny_center") or (sh_idx%4==0)
                sh={
                    "f0":a,"f1":b,"chapter":"Signal Schism","role":"micro_word",
                    "source_kind":"moss","source_id":moss_pool[sh_idx%len(moss_pool)]["id"],
                    "framing":"full_bleed_center","curve":"linear","curve_mode":"push_in",
                    "grade":"negative" if wmode=="oversize_crop" else "natural",
                    "accent":"cobalt_oxide","src_start":rng.randint(0,100),"src_speed":1.0,
                    "black_bg":black,"text_mode":wmode,"text":txt,
                    "text_color":"bone" if wmode!="oversize_crop" else "void_ink",
                    "glitch":"ifdrop_layer" if not black and sh_idx%2==0 else "none",
                    "glitch_amt":0.35,"carcass_idx":(i+3)%10,"carcass_start":(i*11)%80,"bloom":0.08,"grain":5.0,
                    "seed":700+sh_idx
                }
                sh_idx+=1; shots.append(sh); continue

            # Main evidence cuts: alternate source classes with chapter palette
            kind_mode=sh_idx%6
            extra=[]
            if kind_mode in (0,2,3):
                m=moss_pool[(sh_idx*7+i)%len(moss_pool)]
                sk,sid="moss",m["id"]
                fr=["full_bleed_center","inner_window","triptych","circular_optic","specimen_sheet","inner_window"][sh_idx%6]
            elif kind_mode in (1,4):
                gg=glsl_pool[(sh_idx*5+i)%len(glsl_pool)]
                sk,sid="glsl",gg.id
                fr=["full_bleed_center","deep_field_trace","circular_optic"][sh_idx%3]
            else:
                car=eng.motion_lists["carcass"][sh_idx%len(eng.motion_lists["carcass"])]
                sk,sid="carcass",car.id
                fr=["full_bleed_center","inner_window","triptych"][sh_idx%3]

            grade=["natural","natural","silver","engrave","amber_oxide","negative"][sh_idx%6]
            glitch="none"; g_amt=0.5
            if in_melt is not None:
                glitch="pframe_mosh"; g_amt=0.88+0.06*((sh_idx%3)/2)
            elif is_micro:
                glitch=["bayer_lattice","spot_screen","ifdrop_layer","field_parity"][sh_idx%4]; g_amt=0.85
            else:
                glitch=["none","ifdrop_layer","bayer_lattice","spot_screen","droste","solarize_bleach"][(sh_idx//2)%6]
                g_amt=0.42 if glitch in ("ifdrop_layer","droste") else 0.75

            sh={
                "f0":a,"f1":b,"chapter":"Signal Schism","role":"melt_macro" if in_melt is not None else ("micro_insert" if is_micro else "macro_cut"),
                "source_kind":sk,"source_id":sid,
                "framing":fr,"curve":["ease_out","ease_in","linear","stepped","ease_in_out"][sh_idx%5],
                "curve_mode":["push_in","detent","truck_right","pull_out"][sh_idx%4],
                "grade":grade,"accent":["cobalt_oxide","verdigris","amber_ember","bone"][sh_idx%4],
                "src_start":rng.randint(0,110),"src_speed":1.2 if is_micro else 1.0,
                "inner_ratio":[0.46,0.66,0.80][sh_idx%3],"inner_ar":[1.33,1.85,1.0][sh_idx%3],
                "tri_weights":[[0.22,0.54,0.24],[0.4,0.2,0.4],[0.3,0.35,0.35]][sh_idx%3],
                "tri_erosion":(sh_idx%5==0),"paper":(sh_idx%11==0),"grid":(3,1) if sh_idx%2 else (2,2),
                "glitch":glitch,"glitch_amt":g_amt,
                "mosh_reset":bool(in_melt is not None and (i==0 or True) and abs(ta - next((m0 for m0,m1,_ in melt_windows if abs(ta-m0)<0.08),-99))<0.06),
                "mosh_mode":in_melt if in_melt is not None else 0,
                "carcass_idx":sh_idx%10,"carcass_start":(sh_idx*13)%90,"carcass_blend":"screen",
                "mask_shape":"circle" if sh_idx%2 else "rect","screen_ang1":15+(sh_idx%3)*15,
                "text_mode":"margin_note" if (not is_micro and sh_idx%7==0) else None,
                "text":["what the wing kept after the sound had left","the specimen opened on the seventh exposure"][sh_idx%2],
                "code":f"FIELD {sh_idx%9:02d}","label":f"SPEC. {sh_idx%40:02d}",
                "lissajous":(in_melt is not None and sh_idx%2==0),"liss_span":16+sh_idx%15,"liss_color":"bone","liss_alpha":0.48,
                "bloom":0.14,"grain":4.5,"seed":800+sh_idx
            }
            shots.append(sh); sh_idx+=1
        shots=sorted(shots,key=lambda x:x["f0"])
        return shots, f0, f_end

def render_demo(eng, label):
    shots, f0, f_end = make_demo_shots(eng, label)
    n=f_end-f0
    # Validate no overlaps and save shot json
    clean=[]
    cursor=f0
    for s in shots:
        if s["f1"]<=cursor: continue
        if s["f0"]<cursor:
            s=dict(s); s["f0"]=cursor
        if s["f1"]>cursor:
            clean.append(s); cursor=s["f1"]
        if cursor>=f_end: break
    shots=[s for s in clean if s["f0"]<f_end]
    # Clamp last to f_end and ensure coverage with final filler if needed
    if shots[-1]["f1"]<f_end:
        last=dict(shots[-1]); last["f0"]=cursor; last["f1"]=f_end; shots.append(last)

    json.dump({"label":label,"f0":f0,"f1":f_end,"t0":f0/24,"t1":f_end/24,"shots":shots},
              open(os.path.join(OUT_DIR,f"demo_{label}_shots.json"),"w",encoding="utf-8"),indent=2,ensure_ascii=False)

    t0=f0/24.0; dur=(f_end-f0)/24.0
    tmp1280=os.path.join(OUT_DIR,f"_demo_{label}_raw1280.mp4")
    out_mp4=os.path.join(OUT_DIR,f"AngelEcho_Demo_{label}_1920x816.mp4")

    # Store selected keyframe snapshots for contact sheet (every 0.25s + all first frame of shots under 5 frames)
    key_times=set()
    for s in shots:
        if (s["f1"]-s["f0"])<=5: key_times.add(s["f0"])
        key_times.add((s["f0"]+s["f1"])//2)
    # plus uniform 24 snapshots for macro flow sheet
    uniform=sorted(set(int(round(f0 + k*(f_end-f0-1)/23)) for k in range(24)))
    snap_map={}  # frame -> PIL small

    cmd=[FF,"-y","-loglevel","error","-f","rawvideo","-pix_fmt","rgb24","-s","1280x544","-r","24","-i","-",
         "-an","-c:v","libx264","-preset","veryfast","-crf","14","-pix_fmt","yuv420p",tmp1280]
    pr=subprocess.Popen(cmd,stdin=subprocess.PIPE)
    mosh_carry=0
    import time
    t_start=time.time()
    for fi in range(f0,f_end):
        # find active shot via simple pointer
        active=None
        for s in shots:
            if s["f0"]<=fi<s["f1"]: active=s; break
        if active is None:
            active=dict(shots[-1]); active["f0"]=fi; active["f1"]=fi+1
        fr=eng.compose_frame(active,fi)
        if active.get("glitch")=="pframe_mosh":
            mosh_carry=6
        elif mosh_carry>0:
            strength=0.82*(mosh_carry/6.0)
            fr=eng.mosh.step(fr,strength=strength,cut_reset=0.08,seed_offset=fi,mode=fi%3)
            mosh_carry-=1
            # update engine temporal refs to mosh result
            eng.prev2_frame=eng.prev_frame; eng.prev_frame=fr.copy()
        pr.stdin.write(fr.tobytes())
        if fi in key_times or fi in uniform:
            snap_map[fi]=Image.fromarray(fr).resize((480,204),Image.Resampling.LANCZOS)
    pr.stdin.close(); pr.wait()
    print(f"Demo {label} raw 1280 rendered {n} frames in {time.time()-t_start:.1f}s",flush=True)

    # Final pipeline test: 1920x816 Lanczos + subtle unsharp + original audio segment, AAC 256k, faststart
    cmd2=[FF,"-y","-loglevel","error","-i",tmp1280,"-ss",f"{t0:.5f}","-t",f"{dur:.5f}","-i",AUDIO,
          "-filter_complex","[0:v]scale=1920:816:flags=lanczos,unsharp=5:5:0.45:3:3:0.0,format=yuv420p[v]",
          "-map","[v]","-map","1:a","-c:v","libx264","-preset","medium","-crf","16","-r","24",
          "-c:a","aac","-b:a","256k","-ar","48000","-movflags","+faststart","-shortest",out_mp4]
    subprocess.run(cmd2,check=True)
    os.remove(tmp1280)
    print("Encoded",out_mp4,flush=True)

    # Macro sheet: 24 uniform frames, 4x6
    sh1=Image.new("RGB",(4*480,6*228),(14,14,16)); d1=ImageDraw.Draw(sh1)
    for i,f in enumerate(uniform):
        im=snap_map.get(f) or Image.open(out_mp4) if False else None
    # Reload from out_mp4 via ffmpeg? Snapshots uniform all captured, so use them
    for i,f in enumerate(uniform):
        im=snap_map.get(f)
        if im is None: continue
        x=(i%4)*480; y=(i//4)*228
        sh1.paste(im,(x,y)); d1.text((x+8,y+207),f"{f/24:.3f}s f{f} (+{(f-f0)/24:.2f}s)",fill=(220,220,220))
    p_sheet=os.path.join(OUT_DIR,f"Demo_{label}_macro_sheet.jpg")
    sh1.save(p_sheet,quality=92)

    # Dense frame-level sheet of EVERY frame in 3 selected windows (2s total per window -> 12x4 grid of small frames)
    # Extract frames from out_mp4 via OpenCV (encoded final output so exactly what viewer sees)
    import cv2
    cap=cv2.VideoCapture(out_mp4)
    total_f=int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    all_frames=[]
    while True:
        ok,fr=cap.read()
        if not ok: break
        all_frames.append(cv2.cvtColor(fr,cv2.COLOR_BGR2RGB))
    cap.release()
    for wi,center_rel in enumerate([0.95, 2.85, 4.65]):
        fc=int(center_rel*24)
        lo=max(0,fc-24); hi=min(len(all_frames),fc+24)
        chunk=all_frames[lo:hi]  # 48 consecutive frames = 2 seconds
        # show 24 consecutive frames (1s) at 12 columns x 2 rows
        sub=chunk[:24]
        tw,th=240,102
        sh=Image.new("RGB",(12*(tw+6)+6,2*(th+24)+6),(14,14,16)); dd=ImageDraw.Draw(sh)
        for j,arr in enumerate(sub):
            im=Image.fromarray(arr).resize((tw,th),Image.Resampling.LANCZOS)
            r,c=divmod(j,12); x=6+c*(tw+6); y=6+r*(th+24)
            sh.paste(im,(x,y)); dd.text((x,y+th+4),f"{(lo+j)/24+t0:.3f}s f{lo+j}",fill=(220,220,220))
        sh.save(os.path.join(OUT_DIR,f"Demo_{label}_dense{wi+1}_24frames.jpg"),quality=92)

    # Metrics from encoded output: mean luma, dark share, cut rate
    mean_luma=float(np.mean([cv2.cvtColor(a,cv2.COLOR_RGB2GRAY).mean()/255.0 for a in all_frames[::2]]))
    print(json.dumps({"label":label,"out":out_mp4,"shots":len(shots),"median_shot_frames":float(np.median([s["f1"]-s["f0"] for s in shots])),
                      "mean_luma_1280":round(mean_luma,3),"n_output_frames":len(all_frames)},indent=2),flush=True)
    return out_mp4

if __name__=="__main__":
    eng=Engine(1280,544)
    print("Assets:",len(eng.moss),"moss,",len(eng.archive),"archive,",len(eng.motion_lists["footage"]),"footage,",len(eng.motion_lists["glsl"]),"glsl,",len(eng.motion_lists["carcass"]),"carcass",flush=True)
    render_demo(eng,"A")
    render_demo(eng,"B")
