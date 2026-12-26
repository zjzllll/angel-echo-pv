# -*- coding: utf-8 -*-
"""Compile-check and offline-render 12 physical GLSL worlds to .npy memmaps."""
import os, sys, json, time, argparse
import numpy as np, moderngl

from pathlib import Path
PROJ = str(Path(__file__).resolve().parents[1])
GLSL = os.path.join(PROJ, "glsl")
OUT = os.path.join(PROJ, "assets", "glsl_worlds")
os.makedirs(OUT, exist_ok=True)

def build_ctx():
    return moderngl.create_standalone_context(require=330)

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--compile-only",action="store_true")
    ap.add_argument("--worlds",type=str,default="0,1,2,3,4,5,6,7,8,9,10,11")
    ap.add_argument("--seconds",type=float,default=6.0)
    ap.add_argument("--scale",type=int,default=1)
    args=ap.parse_args()

    ctx=build_ctx()
    vert=open(os.path.join(GLSL,"worlds.vert"),encoding="utf-8").read()
    frag=open(os.path.join(GLSL,"worlds.frag"),encoding="utf-8").read()
    simfrag=open(os.path.join(GLSL,"gs_sim.frag"),encoding="utf-8").read()
    prog=ctx.program(vertex_shader=vert, fragment_shader=frag)
    simprog=ctx.program(vertex_shader=vert, fragment_shader=simfrag)
    buf_v = ctx.buffer(np.array([-1,-1, 3,-1, -1,3], dtype=np.float32).tobytes())
    vao=ctx.simple_vertex_array(prog, buf_v, 'in_pos')
    simvao=ctx.simple_vertex_array(simprog, buf_v, 'in_pos')
    prog['u_sim'].value=0
    simprog['u_prev'].value=0
    print("GLSL compile OK:",ctx.info["GL_RENDERER"],flush=True)
    if args.compile_only:
        ctx.release(); return

    W,H = 1280*args.scale, 544*args.scale
    tex = ctx.texture((W,H), 3)
    tex.filter=(moderngl.LINEAR, moderngl.LINEAR)
    fbo = ctx.framebuffer(color_attachments=[tex])

    # Gray-Scott ping-pong float textures (square-ish resolution covering scene)
    SW,SH = 960,408
    gs_t=[ctx.texture((SW,SH),4,dtype='f4') for _ in range(2)]
    for t in gs_t: t.filter=(moderngl.LINEAR,moderngl.LINEAR); t.repeat_x=False; t.repeat_y=False
    gs_f=[ctx.framebuffer(color_attachments=[gs_t[0]]),ctx.framebuffer(color_attachments=[gs_t[1]])]
    gs_src=None

    simprog["u_texel"].value=(1.0/SW,1.0/SH)
    # initialize and pre-evolve Gray-Scott for rich labyrinth structure
    simprog["u_reset"].value=1.0
    gs_f[0].use(); gs_t[1].use(0); simvao.render(moderngl.TRIANGLES,vertices=3)
    simprog["u_reset"].value=0.0
    cur=0
    for step in range(1800):
        if step%200==0:
            simprog["u_feed"].value=0.032 + 0.004*np.sin(step*0.002)
            simprog["u_kill"].value=0.061 + 0.0015*np.cos(step*0.0013)
        nxt=1-cur
        gs_f[nxt].use(); gs_t[cur].use(0)
        simvao.render(moderngl.TRIANGLES,vertices=3)
        cur=nxt

    fps=24
    nframes=int(args.seconds*fps)
    manifest_path=os.path.join(OUT,"manifest.json")
    manifest=json.load(open(manifest_path)) if os.path.exists(manifest_path) else []
    selected=[int(x) for x in args.worlds.split(",") if x.strip()]
    names=["thin_film","schlieren","ferrofluid","caustic_pool","crystal_birefringence","coherent_fringes","airy_diffraction","marangoni_cells","chladni_sand","reaction_diffusion","lensed_starfield","contour_glass"]

    for wid in selected:
        for variant in (0,1):
            vid=f"glsl_{wid:02d}_{variant}_{names[wid]}"
            outp=os.path.join(OUT,vid+".npy")
            if os.path.exists(outp):
                print("skip existing",vid,flush=True)
                continue
            t0=time.time()
            mm=np.lib.format.open_memmap(outp,mode="w+",dtype=np.uint8,shape=(nframes,H,W,3))
            prog["u_res"].value=(W,H)
            prog["u_world"].value=wid
            prog["u_seed"].value=float(wid*17+variant*53+7)
            if 'u_use_sim' in prog: prog["u_use_sim"].value=1 if wid==9 else 0
            for f in range(nframes):
                # reset reaction-diffusion parameters on second variant
                if wid==9:
                    if f%4==0:
                        simprog["u_feed"].value=0.033+0.007*((variant+1)*0.5)+0.003*np.sin(f*0.04)
                        simprog["u_kill"].value=0.059+0.004*variant+0.002*np.cos(f*0.03)
                    for _ in range(6):
                        nxt=1-cur
                        gs_f[nxt].use(); gs_t[cur].use(0)
                        simvao.render(moderngl.TRIANGLES,vertices=3)
                        cur=nxt
                    prog["u_sim"].value=0
                    gs_t[cur].use(0)
                t=f/fps + variant*11.3
                # ease motion phase smoothly so pre-render has no jarring speed changes
                prog["u_time"].value=float(t)
                fbo.use()
                vao.render(moderngl.TRIANGLES,vertices=3)
                data=np.frombuffer(fbo.read(components=3,alignment=1),dtype=np.uint8).reshape(H,W,3)
                # OpenGL bottom-up -> flip vertically
                mm[f]=data[::-1]
            mm.flush(); del mm
            dt=time.time()-t0
            rec={"id":vid,"world":wid,"variant":variant,"name":names[wid],"path":outp,"frames":nframes,"w":W,"h":H}
            manifest=[m for m in manifest if m.get("id")!=vid]+[rec]
            json.dump(manifest,open(manifest_path,"w"),indent=2)
            print(f"Rendered {vid}: {nframes}f in {dt:.1f}s",flush=True)

    ctx.release()

if __name__=="__main__":
    main()
