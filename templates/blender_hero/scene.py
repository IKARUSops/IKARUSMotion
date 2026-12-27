#!/usr/bin/env python3
"""Procedural Blender 4.5 Cycles OptiX 3D product hero reveal (nano-code2video style)."""
import json, math, pathlib, sys
import bpy
from mathutils import Vector

# Read JSON config after "--" when invoked via blender -b --python-exit-code 1 -P scene.py -a -- product.json
argv = sys.argv
user_args = argv[argv.index("--") + 1:] if "--" in argv else []
cfg_path = pathlib.Path(user_args[0]) if user_args else pathlib.Path(__file__).with_name("product.json")
cfg = json.loads(cfg_path.read_text())

W, H = int(cfg.get("width", 1280)), int(cfg.get("height", 720))
FPS = int(cfg.get("fps", 30))
DUR = float(cfg.get("duration", 12))
N_FRAMES = int(round(DUR * FPS))
SAMPLES = int(cfg.get("samples", 48))
BRAND = cfg.get("brand", "IKARUS")
TAGLINE = cfg.get("tagline", "CODE-FIRST 3D STUDIO")
MODEL_PATH = cfg.get("model_path", "").strip()

def hex_rgb(h):
    h = h.lstrip("#")
    # Convert sRGB hex to linear-ish RGB for Blender shader nodes
    def ch(i):
        s = int(h[i:i + 2], 16) / 255.0
        return s / 12.92 if s <= 0.04045 else ((s + 0.055) / 1.055) ** 2.4
    return (ch(0), ch(2), ch(4), 1.0)

ACCENT = hex_rgb(cfg.get("accent_hex", "#38BDF8"))
BG = hex_rgb(cfg.get("bg_hex", "#06080E"))

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = "CYCLES"
sc.cycles.samples = SAMPLES
sc.cycles.use_adaptive_sampling = True
sc.cycles.use_denoising = True
try:
    sc.cycles.denoiser = "OPENIMAGEDENOISE"
except Exception:
    pass

# Prefer OptiX on RTX 3060 12GB, fallback cleanly to CUDA then CPU
prefs = bpy.context.preferences.addons["cycles"].preferences
sc.cycles.device = "CPU"
for backend in ("OPTIX", "CUDA"):
    try:
        prefs.compute_device_type = backend
        prefs.get_devices()
        gpu_devs = [d for d in prefs.devices if d.type == backend]
        if gpu_devs:
            for d in prefs.devices:
                d.use = (d.type == backend)
            sc.cycles.device = "GPU"
            print(f"cycles: using {backend} ({[d.name for d in gpu_devs]})")
            break
    except Exception:
        continue

sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = W, H, 100
sc.render.fps = FPS
sc.frame_start, sc.frame_end = 1, N_FRAMES
sc.render.image_settings.file_format = "PNG"
out_dir = pathlib.Path(cfg_path).resolve().parent / "build"
out_dir.mkdir(parents=True, exist_ok=True)
sc.render.filepath = str(out_dir / "f")

sc.view_settings.view_transform = "AgX"
try:
    sc.view_settings.look = "AgX - Medium High Contrast"
except Exception:
    pass
sc.view_settings.exposure = 0.25

world = bpy.data.worlds.new("Studio")
sc.world = world
world.use_nodes = True
bg_node = world.node_tree.nodes.get("Background")
bg_node.inputs[0].default_value = BG
bg_node.inputs[1].default_value = 0.35

def make_mat(name, color, metallic=0.0, roughness=0.25, transmission=0.0, emission=0.0, ior=1.5):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = color
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["IOR"].default_value = ior
    if "Transmission Weight" in bsdf.inputs:
        bsdf.inputs["Transmission Weight"].default_value = transmission
    if emission > 0.0 and "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = color
        bsdf.inputs["Emission Strength"].default_value = emission
    return m

m_metal = make_mat("Anodized", (0.04, 0.05, 0.075, 1.0), metallic=0.95, roughness=0.22)
m_glass = make_mat("FrostedGlass", (0.85, 0.92, 1.0, 1.0), metallic=0.0, roughness=0.08, transmission=0.92, ior=1.48)
m_ring = make_mat("AccentEmit", ACCENT, metallic=0.1, roughness=0.15, emission=6.5)
m_floor = make_mat("Cyclorama", (0.018, 0.022, 0.032, 1.0), metallic=0.15, roughness=0.38)
m_type = make_mat("TypeMetal", (0.94, 0.96, 0.99, 1.0), metallic=0.85, roughness=0.18)

# Studio floor plane
bpy.ops.mesh.primitive_plane_add(size=40.0, location=(0, 0, 0))
bpy.context.object.data.materials.append(m_floor)

# Hero asset: import external GLB/OBJ when provided, else build beveled studio totem
hero_root = bpy.data.objects.new("HeroRoot", None)
sc.collection.objects.link(hero_root)

if MODEL_PATH:
    p = pathlib.Path(MODEL_PATH)
    if p.suffix.lower() in (".glb", ".gltf"):
        bpy.ops.import_scene.gltf(filepath=str(p))
    elif p.suffix.lower() == ".obj":
        bpy.ops.wm.obj_import(filepath=str(p))
    else:
        raise ValueError(f"Unsupported model format: {p.suffix}")
    for o in bpy.context.selected_objects:
        o.parent = hero_root
else:
    # Procedural studio monolith + frosted glass core + glowing torus halo
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, 1.15))
    body = bpy.context.object
    body.scale = (0.72, 0.42, 1.15)
    bpy.ops.object.transform_apply(scale=True)
    bev = body.modifiers.new("Bevel", "BEVEL")
    bev.width, bev.segments = 0.09, 5
    body.data.materials.append(m_metal)
    body.parent = hero_root

    bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=32, radius=0.46, location=(0, -0.18, 1.25))
    orb = bpy.context.object
    bpy.ops.object.shade_smooth()
    orb.data.materials.append(m_glass)
    orb.parent = hero_root

    bpy.ops.mesh.primitive_torus_add(major_segments=96, minor_segments=24, major_radius=0.88, minor_radius=0.018, location=(0, 0, 1.18))
    ring = bpy.context.object
    ring.rotation_euler = (math.radians(74), math.radians(18), 0)
    bpy.ops.object.shade_smooth()
    ring.data.materials.append(m_ring)
    ring.parent = hero_root

# Subtle turntable rotation over full clip
hero_root.rotation_euler = (0, 0, math.radians(-18))
hero_root.keyframe_insert("rotation_euler", frame=1)
hero_root.rotation_euler = (0, 0, math.radians(24))
hero_root.keyframe_insert("rotation_euler", frame=N_FRAMES)

# 3D extruded brand lockup resting in front of hero
def add_text(txt, size, extrude, loc, mat):
    bpy.ops.object.text_add(location=loc, rotation=(math.radians(90), 0, 0))
    t = bpy.context.object
    t.data.body = txt
    t.data.align_x = "CENTER"
    t.data.size = size
    t.data.extrude = extrude
    t.data.bevel_depth = extrude * 0.18
    t.data.space_character = 1.08
    t.data.materials.append(mat)
    return t

add_text(BRAND, 0.44, 0.03, (0, -1.65, 0.24), m_type)
add_text(TAGLINE, 0.115, 0.008, (0, -1.65, 0.04), m_ring)

# 3-point softbox studio rig
LIGHTS = [
    ("Key", (-4.2, -3.4, 4.6), 240.0, 2.6, (1.0, 0.96, 0.92)),
    ("Rim", (3.8, 3.2, 3.4), 320.0, 1.8, (ACCENT[0] * 0.9 + 0.1, ACCENT[1] * 0.9 + 0.1, ACCENT[2] * 0.9 + 0.1)),
    ("Fill", (4.5, -2.5, 1.8), 95.0, 3.2, (0.75, 0.85, 1.0)),
]
def aim(obj, target):
    d = Vector(target) - obj.location
    obj.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()

for name, loc, energy, size, col in LIGHTS:
    bpy.ops.object.light_add(type="AREA", location=loc)
    l = bpy.context.object
    l.name = name
    l.data.energy, l.data.size, l.data.color = energy, size, col
    aim(l, (0, 0, 1.1))

# Camera rig: eased orbit -> hero push-in -> lockup hold
bpy.ops.object.camera_add(location=(3.8, -5.8, 2.4))
cam = bpy.context.object
cam.data.lens = 50.0
cam.data.dof.use_dof = True
cam.data.dof.focus_distance = 6.2
cam.data.dof.aperture_fstop = 4.0
sc.camera = cam

SHOTS = [
    (1, (3.6, -5.6, 2.3), (0.0, 0.0, 1.2)),
    (int(round(N_FRAMES * 0.42)), (1.1, -4.9, 1.55), (0.0, -0.2, 1.1)),
    (int(round(N_FRAMES * 0.78)), (-0.8, -4.5, 1.15), (0.0, -0.55, 0.82)),
    (N_FRAMES, (0.0, -4.7, 1.08), (0.0, -0.6, 0.76)),
]
for f, loc, tgt in SHOTS:
    cam.location = loc
    aim(cam, tgt)
    cam.keyframe_insert("location", frame=f)
    cam.keyframe_insert("rotation_euler", frame=f)
