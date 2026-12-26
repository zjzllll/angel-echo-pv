# -*- coding: utf-8 -*-
"""Blender 5.3 Eevee procedural hero scenes for ANGEL ECHO MV. Run inside Blender -b."""
import bpy, math, random, os, sys
from mathutils import Vector, Matrix

from pathlib import Path
OUT_ROOT = str(Path(__file__).resolve().parents[1] / 'render/blender_jpg')
os.makedirs(OUT_ROOT, exist_ok=True)
W, H, FPS, NFR = 1280, 544, 24, 108

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.engine = 'BLENDER_EEVEE'
    s.render.resolution_x = W; s.render.resolution_y = H; s.render.resolution_percentage = 100
    s.render.fps = FPS
    s.frame_start = 1; s.frame_end = NFR
    s.render.image_settings.file_format = 'JPEG'
    s.render.image_settings.quality = 93
    s.render.film_transparent = False
    # Eevee quality props (version tolerant)
    for pname, val in [('taa_render_samples',20),('taa_samples',20),('use_raytracing',True),('use_raytrace_refraction',True),('volumetric_tile_size','8'),('volumetric_samples',32)]:
        if hasattr(s.eevee, pname):
            try: setattr(s.eevee, pname, val)
            except Exception: pass
    # Color management
    try:
        s.view_settings.view_transform = 'AgX'
        s.view_settings.look = 'AgX - Medium High Contrast'
    except Exception:
        pass
    s.view_settings.exposure = -0.3
    # dark world with slight blue-slate environment
    w = bpy.data.worlds.new("DarkWorld"); s.world = w; w.use_nodes = True
    bg = w.node_tree.nodes.get("Background")
    bg.inputs[0].default_value = (0.008,0.011,0.013,1)
    bg.inputs[1].default_value = 0.5
    init_lib()
    return s

def mat(name, color, metallic=0.0, rough=0.5, trans=0.0, emission=None, estr=0.0, coat=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    def setin(keys, val):
        for k in keys:
            if k in b.inputs:
                b.inputs[k].default_value = val; return
    setin(['Base Color'], (*color,1.0))
    setin(['Metallic'], metallic)
    setin(['Roughness'], rough)
    setin(['Transmission Weight','Transmission'], trans)
    setin(['IOR'], 1.46)
    setin(['Coat Weight','Clearcoat'], coat)
    setin(['Coat Roughness','Clearcoat Roughness'], 0.12)
    if emission is not None:
        setin(['Emission Color','Emission'], (*emission,1.0))
        setin(['Emission Strength'], estr)
    return m

def add_area(loc, energy, color, size=6, target=(0,0,0)):
    ld = bpy.data.lights.new("AreaKey",'AREA'); ld.energy=energy; ld.color=color; ld.size=size
    o = bpy.data.objects.new("AreaKey",ld); bpy.context.collection.objects.link(o)
    o.location = loc
    direction = Vector(target) - Vector(loc)
    o.rotation_euler = direction.to_track_quat('-Z','Y').to_euler()
    return o

def add_spot(loc, energy, color, target=(0,0,0), size=0.7, blend=0.5):
    ld = bpy.data.lights.new("Spot",'SPOT'); ld.energy=energy; ld.color=color; ld.spot_size=size; ld.spot_blend=blend
    o = bpy.data.objects.new("Spot",ld); bpy.context.collection.objects.link(o)
    o.location = loc
    o.rotation_euler = (Vector(target)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
    return o

def add_cam(lens=40):
    cd = bpy.data.cameras.new("Cam"); cd.lens=lens; cd.sensor_width=36
    co = bpy.data.objects.new("Cam",cd); bpy.context.collection.objects.link(co)
    bpy.context.scene.camera = co
    cd.dof.use_dof = True; cd.dof.aperture_fstop = 4.5
    return co

def look_at(obj, target):
    obj.rotation_euler = (Vector(target)-obj.location).to_track_quat('-Z','Y').to_euler()

def smooth_obj(o):
    if o and o.type=='MESH':
        for p in o.data.polygons: p.use_smooth = True

def box(name, loc, scale, m, bevel=0.04):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.object; o.name=name; o.scale=scale
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    if bevel:
        be = o.modifiers.new("Bevel",'BEVEL'); be.width=bevel; be.segments=2
    if m: o.data.materials.append(m)
    return o

def torus(name, loc, R, r, m, rot=(0,0,0)):
    bpy.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=r, major_segments=96, minor_segments=16, location=loc, rotation=rot)
    o=bpy.context.object; o.name=name; smooth_obj(o)
    if m: o.data.materials.append(m)
    return o

def ease_out(u): return 1-(1-u)**3

def save_anim(name, per_frame_fn):
    d = os.path.join(OUT_ROOT, name)
    os.makedirs(d, exist_ok=True)
    s = bpy.context.scene
    for f in range(1, NFR+1):
        u = (f-1)/(NFR-1)
        per_frame_fn(f, u)
        s.frame_set(f)
        s.render.filepath = os.path.join(d, f"f_{f:04d}.jpg")
        bpy.ops.render.render(write_still=True)
    print("SCENE_DONE", name, flush=True)

# Material library (rebuilt after every factory reset so datablock references never go stale)
BRASS = VERD = IRON = BONE = SLATE = OBSID = GOLDGLOW = BONEGLOW = GLASS = None
def init_lib():
    global BRASS, VERD, IRON, BONE, SLATE, OBSID, GOLDGLOW, BONEGLOW, GLASS
    BRASS = mat("AgedBrass",(0.46,0.31,0.14),0.88,0.34)
    VERD = mat("Verdigris",(0.16,0.32,0.29),0.55,0.48)
    IRON = mat("OxidizedIron",(0.09,0.10,0.11),0.85,0.36)
    BONE = mat("BonePorcelain",(0.78,0.74,0.65),0.05,0.24,coat=0.5)
    SLATE = mat("DarkSlate",(0.035,0.042,0.048),0.2,0.62)
    OBSID = mat("Obsidian",(0.012,0.015,0.018),0.5,0.08,coat=1.0)
    GOLDGLOW = mat("WarmAperture",(0.8,0.65,0.4),0.0,0.3,emission=(1.0,0.78,0.45),estr=5.0)
    BONEGLOW = mat("BoneFilament",(0.8,0.78,0.72),0.0,0.3,emission=(0.92,0.88,0.78),estr=3.2)
    GLASS = mat("OpticalGlass",(0.86,0.93,0.92),0.0,0.05,trans=1.0,coat=0.3)

# ---------- 0 Glass Bell Jar Wing Reliquary ----------
def scene0():
    reset(); s=bpy.context.scene; s.view_settings.exposure=-0.2
    cam=add_cam(42)
    # Wing material with Voronoi venation
    wing=mat("WingMembrane",(0.35,0.28,0.18),0.25,0.3,trans=0.28)
    nt=wing.node_tree; b=nt.nodes.get("Principled BSDF")
    uv=nt.nodes.new("ShaderNodeTexCoord")
    mp=nt.nodes.new("ShaderNodeMapping"); mp.inputs['Scale'].default_value=(1.0,2.4,1.0)
    vor=nt.nodes.new("ShaderNodeTexVoronoi"); vor.feature='DISTANCE_TO_EDGE'; vor.inputs['Scale'].default_value=18.0
    cr=nt.nodes.new("ShaderNodeValToRGB")
    cr.color_ramp.elements[0].position=0.025; cr.color_ramp.elements[0].color=(0.85,0.72,0.45,1)
    cr.color_ramp.elements[1].position=0.065; cr.color_ramp.elements[1].color=(0.22,0.19,0.14,1)
    nt.links.new(uv.outputs['UV'],mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'],vor.inputs['Vector'])
    nt.links.new(vor.outputs['Distance'],cr.inputs['Fac']); nt.links.new(cr.outputs['Color'],b.inputs['Base Color'])
    # Wing mesh parametric
    verts=[]; faces=[]; uvs=[]
    NU,NV=48,24
    for i in range(NU+1):
        u=i/NU
        hw=math.sin(math.pi*(u**0.72))*2.15*(1-0.22*u)+0.04
        for j in range(NV+1):
            v=(j/NV)*2-1
            x=(u-0.45)*5.2
            y=v*hw*0.62
            z=0.18*math.sin(math.pi*u)-0.16*v*v
            verts.append((x,y,z)); uvs.append((u,(v+1)*0.5))
    for i in range(NU):
        for j in range(NV):
            a=i*(NV+1)+j; faces.append((a,a+1,a+NV+2,a+NV+1))
    me=bpy.data.meshes.new("WingMesh"); me.from_pydata(verts,[],faces); me.update()
    # UV layer
    uvl=me.uv_layers.new(name="UVMap")
    for poly in me.polygons:
        for li in poly.loop_indices:
            vi=me.loops[li].vertex_index; uvl.data[li].uv=uvs[vi]
    wo=bpy.data.objects.new("Wing",me); bpy.context.collection.objects.link(wo)
    wo.data.materials.append(wing); smooth_obj(wo)
    sol=wo.modifiers.new("Thickness",'SOLIDIFY'); sol.thickness=0.015

    # Open brass reliquary cage around the wing (no glass shell refraction occlusion)
    for rz, rr in [(0.0,2.35),(2.8,2.35),(5.2,1.55)]:
        torus(f"CageRing_{rz}",(0,0,rz),rr,0.032,BRASS)
    for k in range(8):
        ang=k/8*2*math.pi
        # curved brass rib from base to top dome approximated by 3 segment cylinders
        pts=[(math.cos(ang)*2.35,math.sin(ang)*2.35,0.0),(math.cos(ang)*2.35,math.sin(ang)*2.35,2.8),(math.cos(ang)*1.55,math.sin(ang)*1.55,5.2),(math.cos(ang)*0.25,math.sin(ang)*0.25,5.9)]
        for i0,i1 in zip(pts[:-1],pts[1:]):
            v0,v1=Vector(i0),Vector(i1); mid=(v0+v1)*0.5; L=(v1-v0).length
            bpy.ops.mesh.primitive_cylinder_add(radius=0.022,depth=L,location=mid)
            rib=bpy.context.object; rib.rotation_euler=(v1-v0).to_track_quat('Z','Y').to_euler()
            rib.data.materials.append(BRASS); smooth_obj(rib)
    # Brass collar base and dark slate pedestal
    bpy.ops.mesh.primitive_cylinder_add(radius=2.45,depth=0.45,location=(0,0,-0.62)); ped=bpy.context.object; ped.data.materials.append(SLATE); smooth_obj(ped)
    torus("BrassCollar",(0,0,-0.38),2.24,0.065,BRASS)
    # Pins holding wing
    for x in [-1.6,0.2,1.7]:
        bpy.ops.mesh.primitive_cylinder_add(radius=0.016,depth=1.6,location=(x,0,0.3)); p=bpy.context.object; p.data.materials.append(BRASS)

    key=add_area((-6, -5, 6), 950, (1.0,0.84,0.62), 5, (0,0,1.5))
    rim=add_area((6, 4, 5), 1100, (0.35,0.75,0.72), 4, (0,0,1.5))
    back=add_area((0, 5, 2.5), 700, (1.0,0.62,0.3), 3, (0,0,1.5))
    def tick(f,u):
        e=ease_out(u)
        wo.rotation_euler=(0.18*math.sin(u*3),0.08*math.cos(u*2),0.14*math.sin(u*2.5))
        wo.location.z=1.9+0.05*math.sin(u*6)
        a=-0.55+0.42*u
        r=11.8-2.0*u
        cam.location=(math.sin(a)*r, -math.cos(a)*r, 2.8+0.4*e)
        look_at(cam,(0,0,2.6)); cam.data.dof.focus_distance=(Vector((0,0,2.6))-cam.location).length
        cam.data.dof.aperture_fstop=5.6
        key.location.x=-6+10*u
    save_anim("hero00_belljar_wing",tick)

# ---------- 1 Obsidian Halo over Black Water ----------
def scene1():
    reset(); cam=add_cam(38)
    rings=[torus(f"Ring{i}",(0,0,1.2+i*0.55),2.4+i*0.65,0.12-i*0.02,OBSID,rot=(0.3*i,0.2*i,0)) for i in range(3)]
    glow=torus("InnerGlow",(0,0,1.5),1.85,0.025,BONEGLOW)
    # displace rings slightly with clouds texture for organic stone feel
    tex=bpy.data.textures.new("CloudDisplace",type='CLOUDS'); tex.noise_scale=0.55
    for r in rings:
        mod=r.modifiers.new("StoneErode",'DISPLACE'); mod.texture=tex; mod.strength=0.08; mod.texture_coords='GLOBAL'
    # water plane with wave texture bump
    wmat=mat("BlackWater",(0.01,0.016,0.02),0.45,0.05)
    nt=wmat.node_tree; b=nt.nodes.get("Principled BSDF")
    wav=nt.nodes.new("ShaderNodeTexWave"); wav.wave_type='RINGS'; wav.rings_direction='SPHERICAL'; wav.inputs['Scale'].default_value=4.0; wav.inputs['Distortion'].default_value=6.0
    bmp=nt.nodes.new("ShaderNodeBump"); bmp.inputs['Strength'].default_value=0.22; bmp.inputs['Distance'].default_value=0.1
    nt.links.new(wav.outputs['Fac'],bmp.inputs['Height']); nt.links.new(bmp.outputs['Normal'],b.inputs['Normal'])
    bpy.ops.mesh.primitive_plane_add(size=80,location=(0,0,-0.6)); water=bpy.context.object; water.data.materials.append(wmat)
    # floating droplets above water
    for i in range(50):
        a=i*2.399; rr=1.2+(i%11)*0.5
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.03+(i%4)*0.012,segments=12,location=(math.cos(a)*rr,math.sin(a)*rr,0.2+(i%7)*0.5))
        d=bpy.context.object; d.data.materials.append(GLASS)
    add_area((-7,-4,8),1300,(0.85,0.82,0.75),6,(0,0,1.2))
    add_area((7,5,4),1000,(0.3,0.65,0.65),5,(0,0,1.2))
    add_spot((0,0,7),900,(0.95,0.65,0.35),(0,0,0),0.6,0.5)
    def tick(f,u):
        e=0.5-0.5*math.cos(math.pi*u)
        for i,r in enumerate(rings):
            r.rotation_euler=(0.3+i*0.5+u*1.2*(1 if i%2==0 else -1),0.2+i*0.3+u*0.8, u*(i+1)*0.5)
            r.location.z=1.2+i*0.55+0.15*math.sin(u*5+i)
        glow.rotation_euler=(u*0.5,0,u*0.4)
        a=-0.8+e*1.8
        cam.location=(math.sin(a)*10.5,-math.cos(a)*10.5,2.8+2.4*e)
        look_at(cam,(0,0,1.3)); cam.data.dof.focus_distance=(cam.location).length; cam.data.dof.aperture_fstop=5.6
    save_anim("hero01_obsidian_halo_water",tick)

# ---------- 2 Microscope Slide Curtain ----------
def scene2():
    reset(); cam=add_cam(36)
    slides=[]
    rnd=random.Random(44)
    for i in range(64):
        col=i%16; row=i//16
        x=(col-7.5)*0.95
        z=(row-1.5)*2.5 + math.sin(col*0.6)*0.25
        y=math.sin(col*0.35)*1.4
        g=bpy.data.objects.new(f"SlideG{i}",None); bpy.context.collection.objects.link(g)
        g.location=(x,y,z)
        body=box(f"Slide{i}",(0,0,0),(1.15,0.055,2.1),GLASS,0.015); body.parent=g
        strip=box(f"Label{i}",(0,0,0.75),(1.12,0.062,0.45),BONE,0.008); strip.parent=g
        # tiny specimen cluster on each slide
        for k in range(3):
            bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1,radius=0.08+rnd.random()*0.1,location=((rnd.random()-0.5)*0.5,(rnd.random()-0.5)*0.05,-0.2+(rnd.random()-0.5)*0.6))
            sp=bpy.context.object; sp.data.materials.append(BRASS if (i+k)%3 else VERD); sp.parent=g
        slides.append((g,x,y,z))
    key=add_area((-4,-8,6),1200,(1.0,0.85,0.65),7,(0,0,0))
    rim=add_area((5,4,-4),1000,(0.35,0.75,0.72),5,(0,0,0))
    def tick(f,u):
        e=ease_out(u)
        for g,x,y,z in slides:
            g.rotation_euler=(0.08*math.sin(u*4+x),0.25*math.sin(u*5+x*0.3),0.08*math.cos(u*3+y))
            g.location.y=y+0.45*math.sin(u*5+x*0.2)
        cam.location=(-10+20*e, -12+2.2*math.sin(u*math.pi), 1.2*math.cos(u*math.pi))
        look_at(cam,(-7+14*e,0,0)); cam.data.dof.focus_distance=12; cam.data.dof.aperture_fstop=2.8
    save_anim("hero02_slide_curtain",tick)

# ---------- 3 Fractured Porcelain Aperture Assembling ----------
def scene3():
    reset(); cam=add_cam(40)
    glow=bpy.ops.mesh.primitive_circle_add(vertices=64,radius=3.0,fill_type='NGON',location=(0,1.5,0),rotation=(math.pi/2,0,0))
    gp=bpy.context.object; gp.data.materials.append(GOLDGLOW)
    shards=[]; rnd=random.Random(71)
    rings=[(0.9,1.9,10),(1.9,3.0,18),(3.0,4.3,28)]
    for ri,(r0,r1,n) in enumerate(rings):
        for k in range(n):
            a0=k/n*2*math.pi+0.01; a1=(k+1)/n*2*math.pi-0.01
            # elliptical radial scaling for oval oculus
            pts=[]
            for rr,a in [(r0,a0),(r1,a0),(r1,a1),(r0,a1)]: pts.append((math.cos(a)*rr*1.25,0,math.sin(a)*rr*0.78))
            # thickness extrusion
            v=[(x,y0,z) for x,y0,z in pts]+[(x,y0+0.16,z) for x,y0,z in pts]
            f=[(0,1,2,3),(4,7,6,5),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)]
            me=bpy.data.meshes.new(f"Sh{ri}_{k}"); me.from_pydata(v,[],f); me.update()
            o=bpy.data.objects.new(f"Shard{ri}_{k}",me); bpy.context.collection.objects.link(o)
            o.data.materials.append(BONE if (k%4) else VERD)
            be=o.modifiers.new("Bevel",'BEVEL'); be.width=0.03; be.segments=2
            off=Vector(((rnd.random()-0.5)*9,(rnd.random()-0.5)*4,(rnd.random()-0.5)*7))
            shards.append((o,off,rnd.random()))
    add_area((-5,-6,6),1100,(0.95,0.88,0.78),5,(0,0,0))
    add_area((6,2,4),900,(0.3,0.65,0.7),4,(0,0,0))
    backl=bpy.data.lights.new("ApertureLight",'POINT'); backl.energy=900; backl.color=(1.0,0.72,0.4)
    blo=bpy.data.objects.new("ApertureLight",backl); bpy.context.collection.objects.link(blo); blo.location=(0,0.4,0)
    def tick(f,u):
        e=ease_out(min(1.0,u*1.25))
        for o,off,r in shards:
            o.location=off*(1-e)+Vector((0,0,0))*e
            o.rotation_euler=((r*6)*(1-e),((1-r)*5)*(1-e),(r*8)*(1-e))
        gp.location.y=1.5
        rr=10.5-3.8*e
        cam.location=(math.sin(u*1.2)*0.8,-rr,0.4*math.cos(u*math.pi))
        look_at(cam,(0,0,0)); cam.data.dof.focus_distance=rr; cam.data.dof.aperture_fstop=5.6
    save_anim("hero03_porcelain_aperture",tick)

# ---------- 4 Pendulum Sanctuary ----------
def scene4():
    reset(); cam=add_cam(35)
    pends=[]; rnd=random.Random(99)
    for i in range(18):
        x=(i-8.5)*1.05; L=3.0+(i%6)*0.48
        piv=bpy.data.objects.new(f"Piv{i}",None); bpy.context.collection.objects.link(piv); piv.location=(x,0,5.5)
        bpy.ops.mesh.primitive_cylinder_add(radius=0.018,depth=L,location=(0,0,-L/2))
        rod=bpy.context.object; rod.data.materials.append(BRASS); rod.parent=piv
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.36,segments=32,location=(0,0,-L))
        bob=bpy.context.object; bob.data.materials.append(BRASS if i%4 else VERD); smooth_obj(bob); bob.parent=piv
        pends.append((piv,L,i))
    box("Beam",(0,0,5.7),(22,0.4,0.35),SLATE)
    # dark columns
    for i in range(-5,6):
        for sy in [-7,5]: box("Col",(i*3.8,sy,0),(0.8,0.8,14),SLATE,0.05)
    floor=box("Floor",(0,0,-2.2),(40,30,0.3),SLATE)
    add_area((-8,-7,9),1300,(1.0,0.78,0.52),6,(0,0,2))
    add_area((8,3,6),1100,(0.28,0.6,0.62),5,(0,0,2))
    def tick(f,u):
        for piv,L,i in pends:
            piv.rotation_euler=(0.0,0.55*math.sin(math.sqrt(9.8/L)*u*12.0+i*0.42),0)
        e=u
        cam.location=(-11+22*e,-15,1.8+0.8*math.sin(u*math.pi))
        look_at(cam,(-4+9*e,0,2.6)); cam.data.dof.focus_distance=15; cam.data.dof.aperture_fstop=4.0
    save_anim("hero04_pendulum_sanctuary",tick)

# ---------- 5 Meteorite Orrery Rings ----------
def scene5():
    reset(); cam=add_cam(42)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2,radius=1.35,location=(0,0,1.0))
    core=bpy.context.object; core.data.materials.append(BRASS)
    rings=[]
    for i in range(4):
        r=torus(f"MR{i}",(0,0,1.0),2.2+i*0.75,0.13-i*0.018,IRON if i%2 else BRASS)
        rings.append(r)
        # tick marks instanced blocks as children
        for k in range(36):
            a=k/36*2*math.pi
            t=box(f"tk{i}_{k}",(math.cos(a)*(2.2+i*0.75),math.sin(a)*(2.2+i*0.75),0),(0.03,0.12,0.03),BONE,0.005)
            t.parent=r; t.location=(math.cos(a)*(2.2+i*0.75),math.sin(a)*(2.2+i*0.75),0)
            t.rotation_euler=(0,0,a)
    add_area((-6,-5,7),1200,(1.0,0.75,0.45),5,(0,0,1))
    add_area((6,4,4),1200,(0.25,0.65,0.68),4,(0,0,1))
    def tick(f,u):
        core.rotation_euler=(u*1.4,u*0.8,u*2.0)
        for i,r in enumerate(rings):
            r.rotation_euler=(0.4+i*0.6+u*(0.8+i*0.2),0.2*i+u*0.5,u*0.4)
        a=-0.9+u*2.1
        cam.location=(math.sin(a)*10.5,-math.cos(a)*10.5,2.0+3.5*math.sin(u*math.pi))
        look_at(cam,(0,0,1.0)); cam.data.dof.focus_distance=(cam.location-Vector((0,0,1))).length
    save_anim("hero05_meteorite_orrery",tick)

# ---------- 6 Viscous Ferrofluid Spire ----------
def scene6():
    reset(); cam=add_cam(45)
    tex=bpy.data.textures.new("FerroNoise",type='CLOUDS'); tex.noise_scale=0.42; tex.noise_depth=3
    bpy.ops.mesh.primitive_uv_sphere_add(segments=96,ring_count=64,radius=1.6,location=(0,0,0.8))
    o=bpy.context.object; o.scale=(1.0,1.0,1.6); bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    o.data.materials.append(mat("FerroGloss",(0.015,0.02,0.022),0.75,0.08,coat=1.0)); smooth_obj(o)
    dis=o.modifiers.new("Spikes",'DISPLACE'); dis.texture=tex; dis.strength=0.55; dis.texture_coords='GLOBAL'
    bpy.ops.mesh.primitive_plane_add(size=40,location=(0,0,-0.4)); pl=bpy.context.object; pl.data.materials.append(OBSID)
    add_area((-5,-4,5),1100,(1.0,0.9,0.75),3,(0,0,1))
    add_area((4,3,4),1400,(0.3,0.8,0.75),3,(0,0,1))
    def tick(f,u):
        o.rotation_euler=(0,0,u*1.4)
        o.location.z=0.6+0.5*math.sin(u*math.pi)
        dis.strength=0.3+0.7*math.sin(u*math.pi)
        rr=7.5-2.5*(u**2.0)
        cam.location=(math.sin(u*1.6)*1.4,-rr,1.5+1.2*u)
        look_at(cam,(0,0,1.2)); cam.data.dof.focus_distance=rr
    save_anim("hero06_ferro_spire",tick)

# ---------- 7 Chambered Spiral Reliquary ----------
def scene7():
    reset(); cam=add_cam(38)
    nacre=mat("Nacre",(0.68,0.64,0.56),0.25,0.22,coat=0.8)
    chambers=[]
    for i in range(44):
        t=i/44*math.pi*3.6
        r=0.42*math.exp(0.19*t)
        cx=math.cos(t)*r; cz=math.sin(t)*r
        bpy.ops.mesh.primitive_uv_sphere_add(segments=32,ring_count=16,radius=1.0,location=(cx,0,cz))
        c=bpy.context.object; smooth_obj(c)
        s=r*0.22+0.12
        c.scale=(s*0.85,s*0.55,s*1.05)
        c.rotation_euler=(0,-t,0)
        c.data.materials.append(nacre if i%5 else BRASS)
        chambers.append((c,t))
    add_area((-4,-5,5),900,(1.0,0.88,0.7),4,(0,0,0))
    add_area((4,-2,3),800,(0.3,0.65,0.65),3,(0,0,0))
    def tick(f,u):
        e=0.5-0.5*math.cos(math.pi*u)
        a=u*1.4
        cam.location=(math.sin(a)*7.5*math.cos(e*0.5),-7.5*math.cos(e*0.3),math.cos(a)*5.0)
        look_at(cam,(0,0,0)); cam.data.dof.focus_distance=7.5; cam.data.dof.aperture_fstop=5.6
        for i,(c,t) in enumerate(chambers):
            c.rotation_euler.z=0.12*math.sin(u*4+i*0.2)
    save_anim("hero07_chambered_spiral",tick)

ALL = [scene0,scene1,scene2,scene3,scene4,scene5,scene6,scene7]
if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
    want = [int(x) for x in argv[0].split(",")] if argv else list(range(len(ALL)))
    for i in want:
        try:
            ALL[i]()
        except Exception as e:
            import traceback
            print("SCENE_FAIL", i, repr(e), flush=True)
            traceback.print_exc()
