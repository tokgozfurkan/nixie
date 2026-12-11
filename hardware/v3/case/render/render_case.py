"""Photo-style renders of the v3 case (Blender 4.2+ / 5.x, Cycles).

Needs the meshes and scene.json that build_case.py writes into render/ when it exports.
    blender -b --python render_case.py -- [views...] [--samples N] [--size WxH]
Views: hero (front three-quarter, default), front, side, back. PNGs go to ../renders/, and the scene is
saved as render/nixie-v3-case.blend.
"""
import json
import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
MESHES = os.path.join(HERE, "meshes")
OUT = os.path.join(HERE, "..", "renders")
MM = 0.001

args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
samples, size, views = 160, (1600, 1100), []
i = 0
while i < len(args):
    if args[i] == "--samples":
        samples = int(args[i + 1]); i += 2
    elif args[i] == "--size":
        size = tuple(int(v) for v in args[i + 1].split("x")); i += 2
    else:
        views.append(args[i]); i += 1
views = views or ["hero"]

scene_data = json.load(open(os.path.join(HERE, "scene.json")))
BLOCK = Matrix(scene_data["block_matrix"])          # block frame (mm) -> desk (mm)
BLOCK_M = Matrix.Translation(BLOCK.translation * MM) @ BLOCK.to_3x3().to_4x4()   # same, in metres


def block_to_world(p):
    """Block-frame point in mm -> world in metres."""
    return (BLOCK @ Vector((p[0], p[1], p[2], 1.0))).to_3d() * MM


# ---------------------------------------------------------------- scene reset
bpy.ops.wm.read_factory_settings(use_empty=True)
scn = bpy.context.scene
scn.render.engine = "CYCLES"
scn.cycles.samples = samples
scn.cycles.use_denoising = True
scn.render.resolution_x, scn.render.resolution_y = size
scn.render.film_transparent = False
scn.view_settings.view_transform = "AgX"
try:
    scn.view_settings.look = "AgX - Medium High Contrast"
except TypeError:
    pass
try:                                                # use a GPU if there is one
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for dev_type in ("OPTIX", "CUDA", "HIP", "ONEAPI", "METAL"):
        try:
            prefs.compute_device_type = dev_type
            prefs.get_devices()
            if any(d.type == dev_type for d in prefs.devices):
                for d in prefs.devices:
                    d.use = d.type == dev_type
                scn.cycles.device = "GPU"
                break
        except TypeError:
            continue
except Exception:
    pass
print("cycles device:", scn.cycles.device)


# ---------------------------------------------------------------- materials
def principled(name, **inputs):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    for k, v in inputs.items():
        bsdf.inputs[k].default_value = v
    return mat, bsdf


def walnut():
    mat, bsdf = principled("Walnut", **{"Roughness": 0.42, "Coat Weight": 0.35, "Coat Roughness": 0.18})
    nt, n = mat.node_tree, mat.node_tree.nodes
    tc = n.new("ShaderNodeTexCoord")
    mp = n.new("ShaderNodeMapping")
    mp.inputs["Location"].default_value = (0.0, 0.31, -0.23)   # ring centre well outside the block
    mp.inputs["Scale"].default_value = (0.06, 1.0, 1.0)      # grain runs along X
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    noise = n.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 18.0
    noise.inputs["Detail"].default_value = 6.0
    wave = n.new("ShaderNodeTexWave")
    wave.wave_type, wave.rings_direction = "RINGS", "X"
    wave.inputs["Scale"].default_value = 90.0
    wave.inputs["Distortion"].default_value = 4.0
    wave.inputs["Detail"].default_value = 6.0
    wave.inputs["Detail Scale"].default_value = 2.5
    nt.links.new(mp.outputs["Vector"], wave.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], noise.inputs["Vector"])
    w = n.new("ShaderNodeMath")                              # 0.75 * rings + 0.25 * noise
    w.operation = "MULTIPLY"
    nt.links.new(wave.outputs["Fac"], w.inputs[0])
    w.inputs[1].default_value = 0.75
    mix = n.new("ShaderNodeMath")
    mix.operation = "MULTIPLY_ADD"
    nt.links.new(noise.outputs["Fac"], mix.inputs[0])
    mix.inputs[1].default_value = 0.25
    nt.links.new(w.outputs[0], mix.inputs[2])
    ramp = n.new("ShaderNodeValToRGB")
    els = ramp.color_ramp.elements
    els[0].position, els[0].color = 0.1, (0.034, 0.016, 0.008, 1)
    els[1].position, els[1].color = 0.9, (0.120, 0.060, 0.030, 1)
    mid = els.new(0.55)
    mid.color = (0.068, 0.033, 0.016, 1)
    nt.links.new(mix.outputs[0], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    bump = n.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.04
    bump.inputs["Distance"].default_value = 0.0003
    nt.links.new(wave.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def fabric():
    mat, bsdf = principled("Linen", **{"Roughness": 0.9})
    nt, n = mat.node_tree, mat.node_tree.nodes
    noise = n.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 900.0
    noise.inputs["Detail"].default_value = 2.0
    ramp = n.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (0.50, 0.44, 0.36, 1)
    ramp.color_ramp.elements[1].color = (0.66, 0.60, 0.51, 1)
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    bump = n.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.25
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


MAT = {
    "wood": walnut(),
    "brass": principled("Brass", **{"Base Color": (0.80, 0.55, 0.25, 1), "Metallic": 1.0, "Roughness": 0.22})[0],
    "glass": principled("Glass", **{"Base Color": (0.95, 0.97, 1.0, 1), "Transmission Weight": 1.0,
                                    "Roughness": 0.0, "IOR": 1.12})[0],
    "pcb": principled("PCB", **{"Base Color": (0.02, 0.05, 0.03, 1), "Roughness": 0.5})[0],
    "rubber": principled("Rubber", **{"Base Color": (0.015, 0.015, 0.015, 1), "Roughness": 0.6})[0],
    "glow": principled("Neon", **{"Base Color": (1.0, 0.25, 0.02, 1), "Emission Color": (1.0, 0.22, 0.02, 1),
                                  "Emission Strength": 5.0})[0],
    "mesh": None,
    "back": principled("Back", **{"Base Color": (0.03, 0.03, 0.03, 1), "Metallic": 0.6, "Roughness": 0.5})[0],
    "floor": fabric(),
}
def anode_mesh():
    """Fine square wire mesh: metal where the grid lines are, transparent between them."""
    mat = bpy.data.materials.new("Anode mesh")
    mat.use_nodes = True
    nt, n = mat.node_tree, mat.node_tree.nodes
    bsdf = n["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (0.55, 0.55, 0.55, 1)
    bsdf.inputs["Metallic"].default_value = 1.0
    bsdf.inputs["Roughness"].default_value = 0.35
    out = n["Material Output"]
    tc = n.new("ShaderNodeTexCoord")
    grid = []
    for axis in (0, 1):
        sep = n.new("ShaderNodeSeparateXYZ")
        nt.links.new(tc.outputs["UV"], sep.inputs[0])
        m = n.new("ShaderNodeMath"); m.operation = "PINGPONG"; m.inputs[1].default_value = 0.5 / 28
        nt.links.new(sep.outputs[axis], m.inputs[0])
        t = n.new("ShaderNodeMath"); t.operation = "LESS_THAN"; t.inputs[1].default_value = 0.0035
        nt.links.new(m.outputs[0], t.inputs[0])
        grid.append(t)
    mx = n.new("ShaderNodeMath"); mx.operation = "MAXIMUM"
    nt.links.new(grid[0].outputs[0], mx.inputs[0]); nt.links.new(grid[1].outputs[0], mx.inputs[1])
    tr = n.new("ShaderNodeBsdfTransparent")
    mix = n.new("ShaderNodeMixShader")
    nt.links.new(mx.outputs[0], mix.inputs["Fac"])
    nt.links.new(tr.outputs[0], mix.inputs[1])
    nt.links.new(bsdf.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    return mat


MAT["mesh"] = anode_mesh()
PARTS = {"Body": "wood", "Back_cover": "wood", "Feet": "brass", "Colon_pins": "brass", "Cover_screws": "brass",
         "Tubes": "glass", "PCB": "pcb", "USB_plug": "rubber"}


# ---------------------------------------------------------------- geometry
def import_stl(name):
    path = os.path.join(MESHES, name + ".stl")
    bpy.ops.wm.stl_import(filepath=path, global_scale=MM)
    obj = bpy.context.selected_objects[0]
    obj.name = name
    me = obj.data
    if any(abs(v - 1.0) > 1e-9 for v in obj.scale):    # bake the import scale so textures work in metres
        me.transform(Matrix.Diagonal((*obj.scale, 1.0)))
        obj.scale = (1.0, 1.0, 1.0)
    print(name, "dims", tuple(round(v, 4) for v in obj.dimensions))
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-7)
    bm.to_mesh(me)
    bm.free()
    me.shade_smooth()
    try:
        me.set_sharp_from_angle(angle=math.radians(40))
    except AttributeError:
        pass
    obj.data.materials.append(MAT[PARTS[name]])
    return obj


for part in PARTS:
    import_stl(part)

# glowing digits inside the tubes, wire-like outlines like the real cathodes
DIGITS = "2147"
tw, tl, th = scene_data["tube_size"]
font = None
for f in ("C:/Windows/Fonts/bahnschrift.ttf", "C:/Windows/Fonts/arialn.ttf"):
    if os.path.exists(f):
        font = bpy.data.fonts.load(f)
        break
for (x, y, z), d in zip(scene_data["tubes"], DIGITS):
    cu = bpy.data.curves.new("digit_" + d, "FONT")
    cu.body = d
    if font:
        cu.font = font
    cu.align_x, cu.align_y = "CENTER", "CENTER"
    cu.size = 24 * MM
    ob = bpy.data.objects.new("digit_" + d, cu)
    bpy.context.collection.objects.link(ob)
    with bpy.context.temp_override(active_object=ob, selected_objects=[ob], selected_editable_objects=[ob],
                                   object=ob):
        bpy.ops.object.convert(target="CURVE")
    cu = ob.data
    cu.dimensions = "2D"
    cu.fill_mode = "NONE"
    cu.bevel_depth = 0.32 * MM
    cu.materials.append(MAT["glow"])
    bb = [Vector(c) for c in ob.bound_box]
    hgt = max(v.y for v in bb) - min(v.y for v in bb)
    s = 17.5 * MM / hgt
    ob.matrix_world = BLOCK_M @ Matrix.Translation(Vector((x, y + 7.0, z)) * MM) \
        @ Matrix.Rotation(math.radians(90), 4, "X") @ Matrix.Diagonal((s * 0.78, s, s, 1))
    # warm glow spilling onto the glass and the panel
    light = bpy.data.lights.new("glow_" + d, "POINT")
    light.color, light.energy, light.shadow_soft_size = (1.0, 0.38, 0.08), 0.015, 0.004
    lo = bpy.data.objects.new("glow_" + d, light)
    lo.visible_camera = lo.visible_glossy = lo.visible_transmission = False
    lo.location = block_to_world((x, y + 9.0, z))
    bpy.context.collection.objects.link(lo)
    # fine anode mesh in front of the digits, dark back plate behind them
    for dy, mat in ((4.0, MAT["mesh"]), (12.0, MAT["back"])):
        bpy.ops.mesh.primitive_plane_add(size=1)
        pl = bpy.context.active_object
        pl.matrix_world = BLOCK_M @ Matrix.Translation(Vector((x, y + dy, z)) * MM) \
            @ Matrix.Rotation(math.radians(90), 4, "X") @ Matrix.Diagonal((tw * 0.85 * MM, tl * 0.85 * MM, 1, 1))
        pl.data.materials.append(mat)

# floor
bpy.ops.mesh.primitive_plane_add(size=3, location=(0, 0, 0))
bpy.context.active_object.data.materials.append(MAT["floor"])

# ---------------------------------------------------------------- lights, world, camera
W, D, H = scene_data["block"]
target = block_to_world((0, D * 0.45, H * 0.5))
tgt = bpy.data.objects.new("target", None)
tgt.location = target
bpy.context.collection.objects.link(tgt)


def area(name, offset, power, size_m, color=(1, 0.97, 0.92)):
    li = bpy.data.lights.new(name, "AREA")
    li.energy, li.size, li.color = power, size_m, color
    ob = bpy.data.objects.new(name, li)
    ob.location = target + Vector(offset)
    c = ob.constraints.new("TRACK_TO")
    c.target, c.track_axis, c.up_axis = tgt, "TRACK_NEGATIVE_Z", "UP_Y"
    bpy.context.collection.objects.link(ob)


area("key", (-0.35, -0.40, 0.45), 9, 0.6)
area("fill", (0.45, -0.25, 0.15), 2.5, 0.8, (0.92, 0.95, 1.0))
area("rim", (0.15, 0.45, 0.35), 6, 0.4)
world = bpy.data.worlds.new("World")
scn.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.85, 0.82, 0.78, 1)
world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.12

cam_data = bpy.data.cameras.new("cam")
cam_data.lens = 85
cam_data.dof.use_dof = True
cam_data.dof.aperture_fstop = 8.0
cam_data.dof.focus_object = tgt
cam = bpy.data.objects.new("cam", cam_data)
bpy.context.collection.objects.link(cam)
c = cam.constraints.new("TRACK_TO")
c.target, c.track_axis, c.up_axis = tgt, "TRACK_NEGATIVE_Z", "UP_Y"
scn.camera = cam

VIEWS = {
    "hero": (-0.17, -0.40, 0.13),
    "front": (0.0, -0.46, 0.06),
    "side": (-0.46, -0.02, 0.05),
    "back": (0.22, 0.38, 0.14),
}
os.makedirs(OUT, exist_ok=True)
for v in views:
    cam.location = target + Vector(VIEWS[v])
    scn.render.filepath = os.path.join(OUT, f"{v}.png")
    bpy.ops.render.render(write_still=True)
    print("rendered", scn.render.filepath)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "nixie-v3-case.blend"))
