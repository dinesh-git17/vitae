"""Din's desk at dusk, with a desk-sized robot that gets inspected. One set, one move.

    BLENDER=/Applications/Blender.app/Contents/MacOS/Blender
    $BLENDER -b -P design/inspection/scene.py -- --out frames/              the whole move
    $BLENDER -b -P design/inspection/scene.py -- --out frames/ --at 0,20    only some frames
    Add --phone for the tall version.

Units are decimetres: the desk top is 7.4 high and the robot stands about 3.5 tall.
"""

import argparse
import math
import random
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

HERE = Path(__file__).parent
ap = argparse.ArgumentParser()
ap.add_argument("--at", default="", help="only these frames, such as 0,20,42")
ap.add_argument("--phone", action="store_true")
ap.add_argument("--flow", action="store_true", help="write how each pixel moves, instead of the picture")
ap.add_argument("--width", type=int, default=1920)
ap.add_argument("--samples", type=int, default=220)
ap.add_argument("--out", required=True)
ap.add_argument("--blend", default="")
ap.add_argument("--bare", action="store_true", help="leave out the name sign, to see what it changes")
A = ap.parse_args(sys.argv[sys.argv.index("--") + 1 :])
PHONE = A.phone
random.seed(11)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
world = scene.world = bpy.data.worlds.new("World")

DESK = 7.4
SPOT = Vector((4.0, -4.6, DESK + 0.08))  # where the robot stands
SCAN = 1.98  # where the scan stops, above the robot's feet
LINES = []  # shader values that hold the scan height


# Materials


def lin(h, a=1.0):
    h = h.lstrip("#")
    c = [int(h[i : i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c) + (a,)


MATS = {}


def mat(name, color="#ffffff", rough=0.5, metal=0.0, emit=0.0, sheen=0.0, coat=0.0, trans=0.0, sss=0.0, bump=0.0, bump_scale=60, ior=1.45):
    if name in MATS:
        return MATS[name]
    m = MATS[name] = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = lin(color)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    b.inputs["IOR"].default_value = ior
    b.inputs["Sheen Weight"].default_value = sheen
    b.inputs["Coat Weight"].default_value = coat
    b.inputs["Coat Roughness"].default_value = 0.15
    b.inputs["Transmission Weight"].default_value = trans
    b.inputs["Subsurface Weight"].default_value = sss
    if emit:
        b.inputs["Emission Color"].default_value = lin(color)
        b.inputs["Emission Strength"].default_value = emit
    if bump:
        n = nt.nodes.new("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value = bump_scale
        n.inputs["Detail"].default_value = 6
        co = nt.nodes.new("ShaderNodeTexCoord")
        bp = nt.nodes.new("ShaderNodeBump")
        bp.inputs["Strength"].default_value = bump
        bp.inputs["Distance"].default_value = 0.05
        nt.links.new(co.outputs["Object"], n.inputs["Vector"])
        nt.links.new(n.outputs["Fac"], bp.inputs["Height"])
        nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m


def wood(name, dark, light, scale=0.5, rough=0.42, axis=(0.12, 1.6, 1.6)):
    if name in MATS:
        return MATS[name]
    m = mat(name, light, rough, coat=0.12)
    nt = m.node_tree
    co = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = [a * scale for a in axis]
    n = nt.nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = 3.2
    n.inputs["Detail"].default_value = 9
    n.inputs["Distortion"].default_value = 1.1
    r = nt.nodes.new("ShaderNodeValToRGB")
    r.color_ramp.elements[0].position, r.color_ramp.elements[1].position = 0.32, 0.7
    r.color_ramp.elements[0].color, r.color_ramp.elements[1].color = lin(dark), lin(light)
    nt.links.new(co.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], n.inputs["Vector"])
    nt.links.new(n.outputs["Fac"], r.inputs["Fac"])
    nt.links.new(r.outputs["Color"], nt.nodes["Principled BSDF"].inputs["Base Color"])
    return m


def picture(name, file, emit=0.0, rough=0.6):
    m = mat(name, "#000000" if emit else "#ffffff", rough)
    nt = m.node_tree
    t = nt.nodes.new("ShaderNodeTexImage")
    t.image = bpy.data.images.load(str(HERE.parent / "design" / "inspection" / "textures" / file))
    b = nt.nodes["Principled BSDF"]
    if emit:
        nt.links.new(t.outputs["Color"], b.inputs["Emission Color"])
        b.inputs["Emission Strength"].default_value = emit
    else:
        nt.links.new(t.outputs["Color"], b.inputs["Base Color"])
    return m


def shell(name, color, rough=0.28):
    """Robot enamel. In the inspection it turns to clear glass below the scan line."""
    m = mat(name, color, rough, coat=0.6)
    nt = m.node_tree
    out = nt.nodes["Material Output"]
    solid = nt.nodes["Principled BSDF"]
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geo.outputs["Position"], sep.inputs[0])
    line = nt.nodes.new("ShaderNodeValue")
    LINES.append(line.outputs[0])
    below = nt.nodes.new("ShaderNodeMath")
    below.operation = "LESS_THAN"
    nt.links.new(line.outputs[0], below.inputs[1])
    nt.links.new(sep.outputs["Z"], below.inputs[0])
    # Clear below the line, with the silhouette kept by a grazing-angle sheen.
    clear = nt.nodes.new("ShaderNodeBsdfTransparent")
    rim = nt.nodes.new("ShaderNodeBsdfPrincipled")
    rim.inputs["Base Color"].default_value = lin(color)
    rim.inputs["Roughness"].default_value = 0.2
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.22
    pw = nt.nodes.new("ShaderNodeMath")
    pw.operation = "MULTIPLY_ADD"
    pw.inputs[1].default_value = 0.62
    pw.inputs[2].default_value = 0.03
    nt.links.new(lw.outputs["Facing"], pw.inputs[0])
    glass = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(pw.outputs[0], glass.inputs[0])
    nt.links.new(clear.outputs[0], glass.inputs[1])
    nt.links.new(rim.outputs[0], glass.inputs[2])
    cut = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(below.outputs[0], cut.inputs[0])
    nt.links.new(solid.outputs[0], cut.inputs[1])
    nt.links.new(glass.outputs[0], cut.inputs[2])
    # A thin warm line where the light touches the paint.
    d = nt.nodes.new("ShaderNodeMath")
    d.operation = "COMPARE"
    nt.links.new(line.outputs[0], d.inputs[1])
    d.inputs[2].default_value = 0.022
    nt.links.new(sep.outputs["Z"], d.inputs[0])
    glow = nt.nodes.new("ShaderNodeEmission")
    glow.inputs[0].default_value = lin("#ffd08a")
    glow.inputs[1].default_value = 9
    last = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(d.outputs[0], last.inputs[0])
    nt.links.new(cut.outputs[0], last.inputs[1])
    nt.links.new(glow.outputs[0], last.inputs[2])
    nt.links.new(last.outputs[0], out.inputs["Surface"])
    return m


WALNUT = wood("walnut", "#4a2a18", "#8a5531")
SHELFWOOD = wood("shelfwood", "#54321d", "#8f5c37")
BLACK = mat("black steel", "#17171a", 0.42, 0.4)
RUBBER = mat("rubber", "#1b1a1c", 0.8)
SILVER = mat("silver", "#b9bbc0", 0.32, 0.9)
BRASS = mat("brass", "#c8963e", 0.28, 1.0)
CREAM = "#f0e2c4"
RED = "#b3251c"


# Shapes


def add(obj, material=None, parent=None, smooth=True):
    scene.collection.objects.link(obj)
    if material:
        obj.data.materials.append(material)
    if smooth and obj.type == "MESH":
        for p in obj.data.polygons:
            p.use_smooth = True
    if parent:
        obj.parent = parent
    return obj


def from_bm(name, bm, material, loc=(0, 0, 0), rot=(0, 0, 0), parent=None, smooth=True):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = add(bpy.data.objects.new(name, me), material, parent, smooth)
    o.location, o.rotation_euler = loc, rot
    return o


def box(size, loc, material, bevel=0.06, rot=(0, 0, 0), parent=None, seg=5, name="box"):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    o = from_bm(name, bm, material, loc, rot, parent)
    if bevel:
        b = o.modifiers.new("b", "BEVEL")
        b.width, b.segments, b.limit_method = min(bevel, min(size) * 0.49), seg, "NONE"
        n = o.modifiers.new("n", "WEIGHTED_NORMAL")
        n.keep_sharp = False
    return o


def cyl(r, h, loc, material, r2=None, rot=(0, 0, 0), parent=None, bevel=0.03, name="cyl", n=64):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=n, radius1=r, radius2=r if r2 is None else r2, depth=h)
    o = from_bm(name, bm, material, loc, rot, parent)
    if bevel:
        b = o.modifiers.new("b", "BEVEL")
        b.width, b.segments, b.angle_limit = bevel, 3, math.radians(50)
        o.modifiers.new("n", "WEIGHTED_NORMAL")
    return o


def ball(r, loc, material, scale=(1, 1, 1), rot=(0, 0, 0), parent=None, name="ball"):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=48, v_segments=24, radius=r)
    o = from_bm(name, bm, material, loc, rot, parent)
    o.scale = scale
    return o


def tube(points, r, material, parent=None, closed=False, taper=None, name="tube", loc=(0, 0, 0), rot=(0, 0, 0)):
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions, cu.bevel_depth, cu.bevel_resolution, cu.use_fill_caps = "3D", r, 8, True
    sp = cu.splines.new("BEZIER")
    sp.bezier_points.add(len(points) - 1)
    for i, (bp, p) in enumerate(zip(sp.bezier_points, points)):
        bp.co = p
        bp.handle_left_type = bp.handle_right_type = "AUTO"
        if taper:
            bp.radius = taper[i]
    sp.use_cyclic_u, sp.resolution_u = closed, 24
    o = add(bpy.data.objects.new(name, cu), material, parent)
    o.location, o.rotation_euler = loc, rot
    return o


def ring(R, r, loc, material, rot=(0, 0, 0), parent=None, scale=(1, 1, 1), name="ring"):
    k = 8
    pts = [(R * math.cos(2 * math.pi * i / k), R * math.sin(2 * math.pi * i / k), 0) for i in range(k)]
    o = tube(pts, r, material, parent, True, name=name, loc=loc, rot=rot)
    o.scale = scale
    return o


def lathe(profile, loc, material, parent=None, rot=(0, 0, 0), thick=0.0, name="lathe"):
    bm = bmesh.new()
    vs = [bm.verts.new((r, 0, z)) for r, z in profile]
    es = [bm.edges.new(p) for p in zip(vs, vs[1:])]
    bmesh.ops.spin(bm, geom=vs + es, cent=(0, 0, 0), axis=(0, 0, 1), angle=2 * math.pi, steps=72, use_merge=True)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = from_bm(name, bm, material, loc, rot, parent)
    if thick:
        s = o.modifiers.new("s", "SOLIDIFY")
        s.thickness = thick
    return o


def blob(parts, material, voxel=0.05, smooth=10, loc=(0, 0, 0), rot=(0, 0, 0), scale=1.0, parent=None, name="blob"):
    """Melt ellipsoids into one soft body. A part is (centre, radii[, rotation])."""
    bm = bmesh.new()
    for part in parts:
        c, r = part[0], part[1]
        e = Euler(part[2]) if len(part) > 2 else Euler()
        m = Matrix.Translation(c) @ e.to_matrix().to_4x4() @ Matrix.Diagonal((*r, 1))
        bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=16, radius=1, matrix=m)
    o = from_bm(name, bm, material, loc, rot, parent)
    o.scale = (scale,) * 3
    rm = o.modifiers.new("r", "REMESH")
    rm.mode, rm.voxel_size, rm.use_smooth_shade = "VOXEL", voxel, True
    sm = o.modifiers.new("s", "SMOOTH")
    sm.factor, sm.iterations = 0.6, smooth
    return o


def panel(w, h, loc, material, rot=(math.pi / 2, 0, 0), parent=None):
    """A flat picture. Faces -y by default."""
    me = bpy.data.meshes.new("panel")
    me.from_pydata([(-w / 2, -h / 2, 0), (w / 2, -h / 2, 0), (w / 2, h / 2, 0), (-w / 2, h / 2, 0)], [], [(0, 1, 2, 3)])
    uv = me.uv_layers.new()
    for i, c in enumerate([(0, 0), (1, 0), (1, 1), (0, 1)]):
        uv.data[i].uv = c
    o = add(bpy.data.objects.new("panel", me), material, parent, False)
    o.location, o.rotation_euler = loc, rot
    return o


def group(loc=(0, 0, 0), rot=(0, 0, 0), scale=1.0, parent=None):
    e = bpy.data.objects.new("group", None)
    scene.collection.objects.link(e)
    e.location, e.rotation_euler, e.scale = loc, rot, (scale,) * 3
    e.parent = parent
    return e


def light(kind, loc, power, color, size=1.0, rot=None, aim=None, spot=None, size_y=None):
    ld = bpy.data.lights.new("light", kind)
    ld.energy, ld.color = power, lin(color)[:3]
    if kind == "AREA":
        ld.size = size
        if size_y:
            ld.shape, ld.size_y = "RECTANGLE", size_y
    else:
        ld.shadow_soft_size = size
    if spot:
        ld.spot_size, ld.spot_blend = spot
    o = bpy.data.objects.new("light", ld)
    scene.collection.objects.link(o)
    o.location = loc
    if rot:
        o.rotation_euler = rot
    if aim:
        o.rotation_euler = (Vector(aim) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return o


# Room shell. Back wall on y = 0, window wall on x = 12.

RIGHT = 12.0
wall = mat("plaster", "#c9a683", 0.92, bump=0.25, bump_scale=3)
box((60, 0.4, 34), (RIGHT - 30, 0.2, 15), wall, 0)
WY0, WY1, WZ0, WZ1 = -9.2, -0.9, 9.3, 19.0
for size, loc in (
    ((0.5, 40, WZ0), (RIGHT + 0.25, -20, WZ0 / 2)),
    ((0.5, 40, 12), (RIGHT + 0.25, -20, WZ1 + 6)),
    ((0.5, -WY1, WZ1 - WZ0), (RIGHT + 0.25, WY1 / 2, (WZ0 + WZ1) / 2)),
    ((0.5, 30, WZ1 - WZ0), (RIGHT + 0.25, WY0 - 15, (WZ0 + WZ1) / 2)),
):
    box(size, loc, wall, 0)
frame = mat("window frame", "#2a221d", 0.5)
cy, cz, hy, hz = (WY0 + WY1) / 2, (WZ0 + WZ1) / 2, WY1 - WY0, WZ1 - WZ0
for size, loc in (
    ((0.6, 0.35, hz), (RIGHT, WY1, cz)),
    ((0.6, 0.35, hz), (RIGHT, WY0, cz)),
    ((0.6, hy, 0.35), (RIGHT, cy, WZ1)),
    ((0.95, hy + 0.5, 0.3), (RIGHT - 0.12, cy, WZ0)),
    ((0.4, 0.22, hz), (RIGHT + 0.1, cy - 0.6, cz)),
):
    box(size, loc, frame, 0.04)
floor = wood("floor", "#6b4a30", "#9a7048", 0.3)
box((60, 44, 0.4), (RIGHT - 30, -21, -0.2), floor, 0)
rug = mat("rug", "#c9b79c", 0.98, sheen=0.4, bump=1.0, bump_scale=9)
box((17, 10, 0.25), (4.5, -11.5, 0.12), rug, 0.12)
box((60, 0.25, 1.1), (RIGHT - 30, -0.12, 0.55), mat("skirting", "#b8977a", 0.7), 0.05)


# Toronto, outside the window

sky = mat("sky", "#000000", 1)
nt = sky.node_tree
tc = nt.nodes.new("ShaderNodeTexCoord")
sx = nt.nodes.new("ShaderNodeSeparateXYZ")
rp = nt.nodes.new("ShaderNodeValToRGB")
nt.links.new(tc.outputs["Generated"], sx.inputs[0])
nt.links.new(sx.outputs["Y"], rp.inputs["Fac"])
nt.links.new(rp.outputs["Color"], nt.nodes["Principled BSDF"].inputs["Emission Color"])
nt.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 1.0
rp.color_ramp.elements[0].position, rp.color_ramp.elements[0].color = 0.3, lin("#a79fc0")
rp.color_ramp.elements[1].position, rp.color_ramp.elements[1].color = 0.62, lin("#2f5592")
el = rp.color_ramp.elements.new(0.42)
el.color = lin("#6d8fc4")
panel(700, 130, (190, 130, 30), sky, (math.pi / 2, 0, -math.pi / 2 + 0.6))

snow = mat("snow", "#a9bde0", 0.9, emit=0.45)
night = [mat(f"tower{i}", c, 0.8, emit=0.32) for i, c in enumerate(["#34456b", "#3f5280", "#4a5f8e"])]
brick = mat("brick", "#57423f", 0.9, emit=0.3)
lit = mat("lit window", "#ffc070", 0.5, emit=5)
pink = mat("tower light", "#ff5f8d", 0.5, emit=6)
box((160, 320, 0.4), (95, 90, 1.5), snow, 0)
out = group()
for i in range(64):
    d = random.uniform(84, 118)
    y = random.uniform(-10, 190)
    h = random.uniform(9, 20)
    w = random.uniform(3, 6)
    box((w, w, h), (d, y, h / 2 + 4), random.choice(night), 0, parent=out)
    for _ in range(9):
        box((0.1, 0.55, 0.4), (d - w / 2 - 0.06, y + random.uniform(-w, w) * 0.38, 4 + random.uniform(2, h - 0.8)), lit, 0, parent=out)
ct = group((82, 113, -4), scale=0.92)  # CN Tower
cyl(1.25, 26, (0, 0, 17), night[2], r2=0.55, parent=ct, bevel=0)
cyl(1.4, 1.0, (0, 0, 30.3), night[2], r2=2.1, parent=ct, bevel=0)
cyl(2.1, 0.8, (0, 0, 31.2), pink, parent=ct, bevel=0)
cyl(2.0, 0.9, (0, 0, 32.0), night[2], r2=0.9, parent=ct, bevel=0)
cyl(0.45, 5, (0, 0, 34.8), night[2], r2=0.35, parent=ct, bevel=0)
cyl(0.22, 9, (0, 0, 41), pink, r2=0.05, parent=ct, bevel=0)
for i in range(9):  # snowy roofs nearby
    x, y = 36 + (i % 3) * 8, 6 + i * 6.2
    h = 6.6 + (i * 37 % 5) * 0.5
    box((6, 5.4, h), (x, y, h / 2), brick, 0)
    for s in (-1, 1):
        box((6.6, 3.5, 0.35), (x, y + s * 1.42, h + 0.75), snow, 0.1, rot=(-s * 0.5, 0, 0))
    for k in (-1.3, 1.3):
        box((0.1, 0.9, 1.2), (x - 3.05, y + k, h - 1.7), lit, 0)
bark = mat("bark", "#241f26", 0.9)


def branch(p, d, length, r, depth):
    q = p + d * length
    mid = (p + q) / 2 + Vector((0, random.uniform(-0.2, 0.2), random.uniform(-0.2, 0.2))) * length * 0.4
    tube([p, mid, q], r, bark, taper=[1, 0.8, 0.6])
    if depth:
        for _ in range(3 if depth > 1 else 2):
            e = Vector((random.uniform(-0.3, 0.3), random.uniform(-0.9, 0.9), random.uniform(0.0, 0.9)))
            branch(p + (q - p) * random.uniform(0.45, 1), (d + e).normalized(), length * 0.66, r * 0.55, depth - 1)


branch(Vector((23, -1.5, 4)), Vector((0, 0.12, 1)).normalized(), 9, 0.3, 4)
flake = mat("flake", "#ffffff", 0.5, emit=0.9)
for _ in range(420):
    ball(random.uniform(0.03, 0.07), (random.uniform(14, 40), random.uniform(-10, 50), random.uniform(3, 26)), flake)


# Desk

box((17.4, 7.6, 0.55), (3.2, -4.0, DESK - 0.275), WALNUT, 0.08)
for x in (-4.6, 11.0):
    for y in (-0.9, -7.2):
        box((0.6, 0.45, DESK - 0.5), (x, y, (DESK - 0.5) / 2), BLACK, 0.05)
    box((0.6, 6.8, 0.4), (x, -4, DESK - 0.75), BLACK, 0.05)
felt = mat("felt", "#3a3836", 0.97, sheen=0.35, bump=0.7, bump_scale=40)
box((10.2, 4.3, 0.08), (1.0, -5.1, DESK + 0.04), felt, 0.04)

# Monitor
mon = group((0.6, -1.7, DESK), (0, 0, 0.03))
box((9.4, 0.28, 4.35), (0, 0, 3.55), BLACK, 0.12, parent=mon)
panel(9.1, 4.05, (0, -0.146, 3.55), picture("screen", "monitor.png", emit=1.35), parent=mon)
box((1.1, 0.25, 2.6), (0, 0.35, 1.3), SILVER, 0.08, parent=mon)
box((3.6, 2.1, 0.1), (0, 0.05, 0.05), SILVER, 0.05, parent=mon)

# Keyboard and trackpad
kb = group((-0.5, -5.0, DESK + 0.08), (0, 0, 0.05))
box((4.6, 1.75, 0.2), (0, 0, 0.12), BLACK, 0.08, parent=kb)
key = mat("keys", "#2c2b2e", 0.6)
accent = mat("enter key", RED, 0.45)
for r in range(5):
    if r == 4:
        spans = [(-2.0, 0.42), (-1.5, 0.42), (-1.0, 0.42), (0.2, 1.8), (1.4, 0.42), (1.9, 0.42)]
    else:
        spans = [(-2.02 + i * 0.336, 0.29) for i in range(13)]
    for i, (x, w) in enumerate(spans):
        box((w, 0.28, 0.17), (x, 0.64 - r * 0.325, 0.28), accent if (r, i) == (2, 12) else key, 0.05, parent=kb, seg=3)

# Laptop on its stand
lap = group((-4.1, -2.9, DESK), (0, 0, 0.5))
box((0.2, 3.3, 3.9), (0, 0, 2.25), SILVER, 0.09, rot=(0, 0.06, 0), parent=lap)
for x in (-0.2, 0.2):
    box((0.12, 1.9, 0.75), (x, 0, 0.42), SILVER, 0.05, parent=lap)
box((1.7, 2.0, 0.08), (0, 0, 0.05), SILVER, 0.04, parent=lap)

# Water glass on a cork coaster
glass = mat("glass", "#ffffff", 0.03)
gn = glass.node_tree
gm, gt, gf = gn.nodes.new("ShaderNodeMixShader"), gn.nodes.new("ShaderNodeBsdfTransparent"), gn.nodes.new("ShaderNodeLayerWeight")
gf.inputs["Blend"].default_value = 0.18
gn.links.new(gf.outputs["Facing"], gm.inputs[0])
gn.links.new(gt.outputs[0], gm.inputs[1])
gn.links.new(gn.nodes["Principled BSDF"].outputs[0], gm.inputs[2])
gn.links.new(gm.outputs[0], gn.nodes["Material Output"].inputs["Surface"])
cork = mat("cork", "#a4764a", 0.95, bump=0.7, bump_scale=25)
cyl(0.72, 0.1, (-3.3, -5.7, DESK + 0.05), cork)
lathe([(0.0, 0.05), (0.42, 0.05), (0.55, 1.5), (0.5, 1.5), (0.38, 0.16), (0, 0.16)], (-3.3, -5.7, DESK + 0.1), glass)
cyl(0.41, 0.72, (-3.3, -5.7, DESK + 0.1 + 0.53), glass, r2=0.47, bevel=0)

# Headphones
hp = group((6.3, -1.5, DESK), (0, 0, -0.35))
cyl(0.72, 0.14, (0, 0, 0.07), BLACK, parent=hp)
cyl(0.07, 2.6, (0, 0, 1.4), BLACK, parent=hp)
leather = mat("leather", "#201f22", 0.55)
tube([(-0.9, 0, 1.35), (-0.88, 0, 2.2), (0, 0, 2.95), (0.88, 0, 2.2), (0.9, 0, 1.35)], 0.13, leather, parent=hp)
for s in (-1, 1):
    ball(0.62, (s * 0.84, 0, 1.35), leather, (0.42, 0.85, 1), parent=hp)
    ball(0.5, (s * 0.62, 0, 1.35), RUBBER, (0.35, 0.85, 1), parent=hp)

# Dome lamp: the warm light on the desk
lamp = group((8.1, -2.2, DESK))
cyl(0.85, 0.16, (0, 0, 0.08), BLACK, parent=lamp)
cyl(0.08, 4.7, (0, 0, 2.4), BLACK, parent=lamp)
dome = [(1.62 * math.sin(a), 1.35 * math.cos(a)) for a in [i * math.pi / 2 / 16 for i in range(17)]]
lathe(dome, (0, 0, 4.3), BLACK, parent=lamp, thick=0.07)
ball(0.42, (0, 0, 4.55), mat("bulb", "#ffc27a", 0.5, emit=16), parent=lamp)
light("SPOT", (8.1, -2.2, DESK + 4.2), 2300, "#ffb469", 0.5, rot=(0, 0, 0), spot=(math.radians(150), 0.6))
light("POINT", (8.1, -2.2, DESK + 4.75), 260, "#ffb469", 0.4)


# Plants


def leaf_mesh():
    me = bpy.data.meshes.new("leaf")
    rows = [(0, 0.05), (0.1, 0.34), (0.3, 0.47), (0.55, 0.38), (0.8, 0.18), (1.0, 0.0)]
    vs, fs = [], []
    for t, w in rows:
        droop = -0.28 * t * t
        vs += [(-w, t - (0.1 if t == 0.1 else 0), droop + w * 0.22), (0, t, droop), (w, t - (0.1 if t == 0.1 else 0), droop + w * 0.22)]
    for i in range(len(rows) - 1):
        a = i * 3
        fs += [(a, a + 1, a + 4, a + 3), (a + 1, a + 2, a + 5, a + 4)]
    me.from_pydata(vs, [], fs)
    for p in me.polygons:
        p.use_smooth = True
    return me


LEAF = leaf_mesh()
leafs = [mat("leaf a", "#4e7a2c", 0.42, sss=0.15), mat("leaf b", "#6d9638", 0.42, sss=0.15), mat("leaf c", "#38611f", 0.42, sss=0.1)]
meshes = []
for lm in leafs:
    me = LEAF.copy()
    me.materials.append(lm)
    meshes.append(me)
stem = mat("stem", "#5d6f2f", 0.6)


def leaf(p, yaw, pitch, size):
    o = bpy.data.objects.new("leaf", random.choice(meshes))
    scene.collection.objects.link(o)
    o.location, o.rotation_euler, o.scale = p, (pitch, random.uniform(-0.4, 0.4), yaw), (size,) * 3
    s = o.modifiers.new("s", "SUBSURF")
    s.levels = s.render_levels = 2


def vine(points, n, size):
    tube(points, 0.035, stem)
    pts = [Vector(p) for p in points]
    for i in range(n):
        t = i / max(1, n - 1) * (len(pts) - 1.001)
        k = int(t)
        p = pts[k].lerp(pts[k + 1], t - k)
        leaf(p, random.uniform(-1.9, 1.9) + math.pi, random.uniform(-1.3, -0.2), size * random.uniform(0.75, 1.15))


pot = mat("clay pot", "#cdb79d", 0.85, bump=0.3, bump_scale=8)
lathe([(0, 0), (0.55, 0), (0.72, 1.15), (0.62, 1.15), (0.55, 1.0), (0, 1.0)], (7.0, -0.95, DESK), pot)
for i in range(16):
    a = i * 2.4
    r = random.uniform(0.1, 0.55)
    top = Vector((7.0 + math.cos(a) * r * 1.5, -0.95 + math.sin(a) * r * 1.1, DESK + random.uniform(1.6, 2.5)))
    tube([(7.0 + math.cos(a) * 0.2, -0.95 + math.sin(a) * 0.2, DESK + 0.95), top], 0.025, stem)
    leaf(top, a - math.pi / 2, random.uniform(-0.5, 0.3), random.uniform(0.6, 0.9))


# The cat, supervising

bed = group((9.5, -4.3, DESK))
fleece = mat("fleece", "#c7a27a", 0.98, sheen=0.7, bump=1.0, bump_scale=14)
ring(1.55, 0.5, (0, 0, 0.5), fleece, parent=bed, scale=(1, 1.12, 1))
cyl(1.6, 0.35, (0, 0, 0.3), fleece, parent=bed, bevel=0.1)
fur = mat("black fur", "#0b0a0c", 0.5, sheen=0.05, bump=0.45, bump_scale=30)
cat = group((0.0, 0.05, 0.62), (0, 0, 0.0), 1.0, bed)
blob(
    [
        ((0.35, 0.25, 0.55), (1.12, 1.05, 0.72)),
        ((0.75, -0.35, 0.5), (0.75, 0.8, 0.6)),
        ((-0.35, -0.5, 0.45), (0.62, 0.6, 0.52)),
        ((-0.72, -0.86, 0.62), (0.56, 0.52, 0.47)),
        ((-0.98, -1.12, 0.5), (0.26, 0.24, 0.2)),
        ((-0.6, -1.3, 0.2), (0.55, 0.2, 0.17), (0, 0, 0.5)),
        ((-1.05, -0.62, 0.2), (0.4, 0.2, 0.17), (0, 0, -0.5)),
    ],
    fur, 0.045, 8, parent=cat,
)
tube([(1.1, 0.9, 0.3), (0.2, 1.35, 0.4), (-0.75, 0.75, 0.4), (-1.05, 0.05, 0.36)], 0.17, fur, parent=cat, taper=[1, 1, 0.95, 0.7])
head = group((-0.72, -0.86, 0.62), (0, 0, -0.72), 1, cat)  # looks toward the robot
eye = mat("cat eye", "#c6d64a", 0.12, emit=0.55, coat=1)
pupil = mat("pupil", "#050505", 0.1, coat=1)
for s in (-1, 1):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=4, radius1=0.27, radius2=0.03, depth=0.5)
    ear = from_bm("ear", bm, fur, (s * 0.33, 0.02, 0.52), (0, s * 0.26, 0.785), head)
    ear.scale = (1, 0.62, 1)
    ear.modifiers.new("b", "BEVEL").width = 0.03
    ball(0.115, (s * 0.2, -0.43, 0.1), eye, (1, 0.5, 0.86), parent=head)
    ball(0.075, (s * 0.2, -0.478, 0.1), pupil, (0.42, 0.35, 1), parent=head)
ball(0.05, (0, -0.72, -0.05), mat("nose", "#2a2024", 0.4), (1.2, 0.8, 0.8), parent=head)


# Chair

ch = group((6.6, -11.6, -0.5), (0, 0, 2.05))
mesh_fabric = mat("chair mesh", "#2c2a2d", 0.85, sheen=0.5, bump=0.8, bump_scale=30)
box((4.6, 4.4, 0.75), (0, 0, 4.7), mesh_fabric, 0.35, parent=ch)


def chair_back(u, v):  # u from -1 to 1 across, v from 0 to 1 up
    return Vector((u * (2.15 - 0.3 * v * v), -2.3 - 0.4 * math.sin(v * 3) - 0.9 * v + 0.6 * u * u, 5.2 + v * 4.6))


netting = mat("netting", "#39363a", 0.8)  # see-through weave
nn = netting.node_tree
weave = nn.nodes.new("ShaderNodeTexChecker")
weave.inputs["Scale"].default_value = 150
uvs = nn.nodes.new("ShaderNodeTexCoord")
thin, holes = nn.nodes.new("ShaderNodeBsdfTransparent"), nn.nodes.new("ShaderNodeMixShader")
amount = nn.nodes.new("ShaderNodeMath")
amount.operation, amount.inputs[1].default_value, amount.inputs[2].default_value = "MULTIPLY_ADD", 0.3, 0.52
nn.links.new(uvs.outputs["UV"], weave.inputs["Vector"])
nn.links.new(weave.outputs["Fac"], amount.inputs[0])
nn.links.new(amount.outputs[0], holes.inputs[0])
nn.links.new(thin.outputs[0], holes.inputs[1])
nn.links.new(nn.nodes["Principled BSDF"].outputs[0], holes.inputs[2])
nn.links.new(holes.outputs[0], nn.nodes["Material Output"].inputs["Surface"])


def squircle(k, n, r=1.0):  # a rounded-square outline in (u, v)
    a = 2 * math.pi * k / n
    c, q = math.cos(a), math.sin(a)
    return r * math.copysign(abs(c) ** 0.45, c), 0.5 + 0.5 * r * math.copysign(abs(q) ** 0.45, q)


bm = bmesh.new()
uv = bm.loops.layers.uv.new()
grid = [[bm.verts.new(chair_back(*squircle(k, 48, j / 8))) for k in range(48)] for j in range(1, 9)]
spot = {v: squircle(k, 48, (j + 1) / 8) for j, row in enumerate(grid) for k, v in enumerate(row)}
mid = bm.verts.new(chair_back(0, 0.5))
spot[mid] = (0, 0.5)
for k in range(48):
    bm.faces.new((mid, grid[0][k], grid[0][(k + 1) % 48]))
    for j in range(7):
        bm.faces.new((grid[j][k], grid[j + 1][k], grid[j + 1][(k + 1) % 48], grid[j][(k + 1) % 48]))
for f in bm.faces:
    for loop in f.loops:
        loop[uv].uv = (spot[loop.vert][0] * 0.5, spot[loop.vert][1])
from_bm("chair back", bm, netting, parent=ch)
frame_black = mat("chair frame", "#1c1b1e", 0.35, coat=0.3)
tube([chair_back(*squircle(k, 24)) for k in range(24)], 0.17, frame_black, parent=ch, closed=True)
tube([chair_back(u, 0.3) + Vector((0, -0.28, 0)) for u in (-0.95, -0.5, 0, 0.5, 0.95)], 0.2, frame_black, parent=ch)
tube([(0, -0.8, 4.3), (0, -2.6, 4.6), chair_back(0, 0.3) + Vector((0, -0.4, 0)), chair_back(0, 0.62) + Vector((0, -0.35, 0))], 0.24, frame_black, parent=ch, taper=[1, 1, 0.9, 0.5])
for s in (-1, 1):
    box((0.75, 2.6, 0.35), (s * 2.6, 0.1, 6.8), RUBBER, 0.16, parent=ch)
    tube([(s * 2.6, 0, 6.7), (s * 2.65, -0.1, 5.4), (s * 1.9, -0.1, 4.6)], 0.16, BLACK, parent=ch)
cyl(0.28, 3.6, (0, 0, 2.7), BLACK, parent=ch)
for i in range(5):
    a = i * 2 * math.pi / 5
    tube([(0, 0, 1.15), (math.cos(a) * 1.2, math.sin(a) * 1.2, 1.0), (math.cos(a) * 2.3, math.sin(a) * 2.3, 0.65)], 0.16, BLACK, parent=ch)
    ball(0.33, (math.cos(a) * 2.3, math.sin(a) * 2.3, 0.52), RUBBER, parent=ch)


# Shelf, on the left

SX, SY = -8.6, -2.2
levels = [2.2, 6.2, 11.0, 15.6]
for x in (-2.3, 2.3):
    for y in (-1.6, 1.6):
        box((0.35, 0.35, 17.2), (SX + x, SY + y, 8.6), BLACK, 0.04)
for z in levels:
    box((5.0, 3.6, 0.32), (SX, SY, z), SHELFWOOD, 0.05)
top = [z + 0.16 for z in levels]
box((4.0, 2.9, 1.7), (SX, SY, 0.95), mat("storage", "#8d857b", 0.95, bump=0.6, bump_scale=30), 0.15)
box((3.5, 2.5, 0.2), (SX, SY - 0.2, top[0] + 0.1), SILVER, 0.08, rot=(0, 0, 0.06))
x = SX - 2.0
for color, w, h, sign in (("#e4d8c4", 0.42, 3.0, 0), ("#23314f", 0.55, 3.4, 1), ("#cdb593", 0.4, 2.9, 0), ("#2b2f3d", 0.5, 3.25, 2)):
    box((w, 2.2, h), (x + w / 2, SY - 0.3, top[1] + h / 2), mat("book" + color, color, 0.75), 0.05)
    gilt = mat("gilt", "#e6d2a0", 0.4, 0.5)
    if sign == 1:
        cu = bpy.data.curves.new("pi", "FONT")
        cu.body, cu.size, cu.align_x, cu.extrude = "\u03c0", 0.55, "CENTER", 0.004
        o = add(bpy.data.objects.new("pi", cu), gilt)
        o.location, o.rotation_euler = (x + w / 2, SY - 1.41, top[1] + 1.8), (math.pi / 2, 0, 0)
    if sign == 2:
        nodes = [(0, 2.3), (-0.12, 1.95), (0.13, 2.0), (0.02, 1.65)]
        for a, b in ((0, 1), (0, 2), (1, 3), (2, 3), (1, 2)):
            tube([(x + w / 2 + nodes[a][0], SY - 1.41, top[1] + nodes[a][1]), (x + w / 2 + nodes[b][0], SY - 1.41, top[1] + nodes[b][1])], 0.012, gilt)
        for a in nodes:
            ball(0.045, (x + w / 2 + a[0], SY - 1.41, top[1] + a[1]), gilt)
    x += w + 0.03
nb = group((SX + 1.15, SY - 1.0, top[1]), (-0.2, 0, 0.06))
box((2.05, 0.18, 2.75), (0, 0.12, 1.4), mat("cover", "#25221f", 0.7), 0.05, parent=nb)
panel(1.95, 2.62, (0.02, 0.02, 1.4), picture("notes", "notebook.png"), parent=nb)
for i in range(16):
    ring(0.09, 0.016, (-1.0, 0.05, 0.25 + i * 0.155), BLACK, rot=(0, 0, 0), parent=nb)
fr = group((SX - 0.75, SY - 0.4, top[2]), (-0.14, 0, 0.08))
box((2.45, 0.2, 2.85), (0, 0.1, 1.45), SHELFWOOD, 0.05, parent=fr)
panel(1.95, 2.33, (0, -0.012, 1.45), picture("otter print", "otters.png"), parent=fr)
globe = group((SX + 0.2, SY, top[3]))
cyl(0.75, 0.2, (0, 0, 0.1), BLACK, parent=globe)
ball(1.02, (0, 0, 1.15), mat("globe", "#ffce8c", 0.3, emit=5.5), parent=globe)
light("POINT", (SX + 0.2, SY - 1.3, top[3] + 1.6), 420, "#ffb870", 0.9)

ot = group((SX + 1.45, SY - 0.75, top[2]), (0, 0, 0.12), 0.95)  # otter with glasses and a laptop
ofur = mat("otter", "#7d4a2b", 0.75, sheen=0.4, bump=0.5, bump_scale=18)
oface = mat("otter face", "#c99a6b", 0.8, sheen=0.3)
blob([((0, 0, 0.62), (0.52, 0.46, 0.66)), ((0, -0.05, 1.36), (0.56, 0.45, 0.36)), ((-0.53, 0.02, 1.5), (0.09, 0.07, 0.09)), ((0.53, 0.02, 1.5), (0.09, 0.07, 0.09)), ((0.45, 0.2, 0.16), (0.6, 0.17, 0.13), (0, 0, 0.3)), ((-0.25, -0.35, 0.14), (0.2, 0.3, 0.14)), ((0.25, -0.35, 0.14), (0.2, 0.3, 0.14)), ((-0.42, -0.25, 0.72), (0.14, 0.28, 0.14)), ((0.42, -0.25, 0.72), (0.14, 0.28, 0.14))], ofur, 0.035, 5, parent=ot)
ball(0.25, (0, -0.4, 1.24), oface, (1.5, 0.6, 0.8), parent=ot)
ball(0.3, (0, -0.3, 0.8), oface, (1.0, 0.65, 1.2), parent=ot)
for s in (-1, 1):
    for k in (-1, 0, 1):
        tube([(s * 0.2, -0.53, 1.24), (s * 0.55, -0.58, 1.24 + k * 0.09)], 0.008, oface, parent=ot)
ball(0.065, (0, -0.57, 1.38), pupil, (1.3, 0.8, 0.9), parent=ot)
for s in (-1, 1):
    ball(0.05, (s * 0.2, -0.46, 1.5), pupil, parent=ot)
    ring(0.17, 0.02, (s * 0.2, -0.53, 1.5), BLACK, rot=(math.pi / 2, 0, 0), parent=ot)
tube([(-0.04, -0.54, 1.52), (0, -0.55, 1.54), (0.04, -0.54, 1.52)], 0.018, BLACK, parent=ot)
box((0.62, 0.42, 0.04), (0, -0.62, 0.52), SILVER, 0.02, parent=ot)
box((0.62, 0.04, 0.42), (0, -0.82, 0.73), SILVER, 0.02, rot=(0.2, 0, 0), parent=ot)

for pts, n in (
    ([(SX - 2.0, SY - 1.4, 17.6), (SX - 2.5, SY - 2.2, 16.4), (SX - 2.6, SY - 2.3, 13.5), (SX - 2.35, SY - 2.2, 10.4)], 15),
    ([(SX - 1.3, SY - 1.4, 17.7), (SX - 1.8, SY - 2.2, 16.6), (SX - 2.0, SY - 2.3, 14.8), (SX - 2.1, SY - 2.2, 13.9)], 9),
    ([(SX + 1.7, SY - 1.2, 17.6), (SX + 2.5, SY - 2.0, 16.9), (SX + 2.9, SY - 2.1, 15.2), (SX + 2.75, SY - 2.1, 13.4)], 11),
    ([(SX + 1.9, SY - 1.0, 17.6), (SX + 3.2, SY - 1.5, 17.1), (SX + 3.9, SY - 1.6, 15.9), (SX + 4.1, SY - 1.6, 14.9)], 9),
    ([(SX - 1.7, SY - 1.2, 17.4), (SX - 0.4, SY - 1.6, 18.0), (SX + 1.4, SY - 1.4, 17.7)], 9),
):
    vine(pts, n, 0.88)

# The robot. Its paint and split windscreen come from Toronto's old red and
# cream streetcars, and what it claims shows on its destination sign.


def sign_text(body, parent, y, z, size, color="#ffd9a0"):
    cu = bpy.data.curves.new("sign", "FONT")
    cu.body, cu.size, cu.align_x, cu.align_y, cu.extrude, cu.space_character = body, size, "CENTER", "CENTER", 0.004, 1.08
    cu.offset = 0.006
    o = add(bpy.data.objects.new("sign", cu), mat("sign light" + color, color, 0.5, emit=4), parent)
    o.location, o.rotation_euler = (0, y, z), (math.pi / 2, 0, 0)
    return o


def gear(R, teeth, loc, material, parent, turn=0.0):
    bm = bmesh.new()
    vs, n = [], teeth * 4
    for i in range(n):
        r = R if i % 4 < 2 else R * 0.82
        a = 2 * math.pi * i / n + turn
        vs.append(bm.verts.new((r * math.cos(a), r * math.sin(a), 0)))
    f = bm.faces.new(vs)
    ex = bmesh.ops.extrude_face_region(bm, geom=[f])
    bmesh.ops.translate(bm, vec=(0, 0, 0.13), verts=[v for v in ex["geom"] if isinstance(v, bmesh.types.BMVert)])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    from_bm("gear", bm, material, loc, (math.pi / 2, 0, 0), parent, smooth=False).modifiers.new("b", "BEVEL").width = 0.012
    cyl(R * 0.25, 0.3, (loc[0], loc[1] - 0.05, loc[2]), BLACK, rot=(math.pi / 2, 0, 0), parent=parent, bevel=0.01)


bot = group((SPOT.x, SPOT.y, SPOT.z + 0.2))
red, cream = shell("streetcar red", RED), shell("streetcar cream", CREAM)
dark = mat("windscreen", "#14161b", 0.12, coat=1)
joint = mat("joint", "#2a292c", 0.5, 0.5)
chrome = mat("chrome", "#d6d3cc", 0.16, 1)
for s in (-1, 1):
    box((0.62, 0.92, 0.3), (s * 0.43, -0.06, 0.16), joint, 0.13, parent=bot)
    cyl(0.17, 0.4, (s * 0.43, 0.02, 0.46), chrome, parent=bot)
box((1.84, 1.42, 1.42), (0, 0, 1.3), red, 0.38, parent=bot, seg=10)
box((1.875, 1.455, 0.2), (0, 0, 1.5), cream, 0.09, parent=bot, seg=6)
rim = cyl(0.3, 0.16, (0, -0.72, 1.06), chrome, rot=(math.pi / 2, 0, 0), parent=bot, bevel=0.05)
beam = ball(0.23, (0, -0.77, 1.06), mat("headlight", "#ffe2b0", 0.3, emit=4), (1, 0.4, 1), parent=bot)
cyl(0.34, 0.3, (0, 0, 2.08), joint, parent=bot)
hd = group((0, 0, 2.86), parent=bot)
box((2.2, 1.6, 1.32), (0, 0, 0), cream, 0.46, parent=hd, seg=10)
box((2.235, 1.635, 0.2), (0, 0, -0.42), red, 0.09, parent=hd, seg=6)
box((1.62, 1.1, 0.42), (0, -0.16, 0.74), red, 0.16, parent=hd, seg=8)
box((1.36, 0.1, 0.27), (0, -0.7, 0.755), dark, 0.05, parent=hd)
signs = [sign_text("DONE", hd, -0.76, 0.752, 0.25), sign_text("CHECKING", hd, -0.76, 0.752, 0.215), sign_text("NOT DONE", hd, -0.76, 0.752, 0.215, "#ff8a5c")]
pupils = []
eyes = mat("eyes", "#fff1d2", 0.4, emit=5)
for s in (-1, 1):
    box((0.86, 0.12, 0.66), (s * 0.47, -0.765, 0.08), dark, 0.055, rot=(0, 0, s * 0.1), parent=hd, seg=6)
    pupils.append((s, ball(0.13, (s * 0.43, -0.835, 0.08), eyes, parent=hd)))
    cyl(0.2, 0.14, (s * 1.12, 0, 0), chrome, rot=(0, math.pi / 2, 0), parent=hd)
tube([(0, 0.3, 0.9), (0.02, 0.62, 1.25), (0.04, 1.15, 1.72)], 0.035, joint, parent=hd)  # trolley pole
cyl(0.09, 0.07, (0.04, 1.17, 1.76), BRASS, rot=(0, math.pi / 2, 0), parent=hd, bevel=0.01)


class Arm:
    """A bendy arm through three points, relative to the shoulder on side s."""

    def __init__(self, s):
        self.s = s
        self.tube = tube([(0, 0, 0), (0, 0, -0.4), (0, 0, -0.8)], 0.115, joint, parent=bot)
        self.hand = ball(0.25, (0, 0, 0), mat("mitten", RED, 0.35, coat=0.5), (0.9, 0.9, 1.1), parent=bot)
        self.thumb = ball(0.1, (0, 0, 0), MATS["mitten"], parent=bot)
        ball(0.21, (s * 0.98, 0, 1.62), chrome, parent=bot)

    def pose(self, elbow, hand):
        pts = [Vector((self.s * x, y, z)) for x, y, z in ((0.98, 0, 1.62), elbow, hand)]
        for bp, q in zip(self.tube.data.splines[0].bezier_points, pts):
            bp.co = q
        self.hand.location = pts[-1]
        self.thumb.location = pts[-1] + Vector((-self.s * 0.18, -0.08, 0.1))


left, right = Arm(-1), Arm(1)

ins = group((0, 0, 0), parent=bot)
for x in (-0.68, 0.68):
    for y in (-0.42, 0.42):
        cyl(0.035, 1.2, (x, y, 1.27), BRASS, parent=ins, bevel=0.005)
for z in (0.7, 1.27, 1.84):
    box((1.44, 0.94, 0.045), (0, 0, z), BRASS, 0.02, parent=ins)
gear(0.27, 12, (-0.36, -0.38, 1.56), BRASS, ins)
gear(0.17, 9, (0.03, -0.38, 1.47), mat("steel gear", "#a9adb5", 0.3, 1), ins, 0.2)
pcb = mat("circuit board", "#2f6b4f", 0.45)
box((0.62, 0.05, 0.42), (0.38, -0.36, 1.57), pcb, 0.02, parent=ins)
for i in range(3):
    box((0.12, 0.06, 0.1), (0.2 + i * 0.18, -0.41, 1.65), BLACK, 0.01, parent=ins)
    cyl(0.03, 0.09, (0.2 + i * 0.18, -0.42, 1.47), BRASS, rot=(math.pi / 2, 0, 0), parent=ins, bevel=0)
cell = mat("cell", "#d98a12", 0.4, coat=0.4)
good, bad = mat("good lamp", "#4fc24a", 0.4, emit=1.8), mat("bad lamp", "#ff1c08", 0.4, emit=1)
warn = mat("empty bay", "#d8281a", 0.35, coat=0.5)
box((1.5, 0.05, 0.62), (0, -0.02, 0.97), mat("bay back", "#141316", 0.8), 0.02, parent=ins)
gap = []  # the two red rings of the empty bay
for i in range(4):
    x = -0.54 + i * 0.36
    if i == 2:  # the missing one
        for z in (0.745, 1.17):
            gap.append(ring(0.155, 0.032, (x, -0.3, z), warn, parent=ins))
    else:
        cyl(0.155, 0.4, (x, -0.3, 0.94), cell, parent=ins)
        cyl(0.06, 0.06, (x, -0.3, 1.17), chrome, parent=ins, bevel=0.01)
    ball(0.045, (x, -0.49, 1.29), bad if i == 2 else good, parent=ins)
loose = mat("loose wire", "#e23a26", 0.45, coat=0.4)
dangling = [
    tube([(0.18, -0.1, 1.22), (0.12, -0.36, 1.12), (0.25, -0.46, 1.0), (0.16, -0.5, 0.88)], 0.026, loose, parent=ins),
    cyl(0.035, 0.07, (0.155, -0.505, 0.85), BRASS, parent=ins, bevel=0.005),
]
spare = group((0.18, -0.3, 0.94), parent=ins)  # the missing cell, seen only in the ending
found = mat("found cell", "#e8920f", 0.35, coat=0.5, emit=1)
spare_parts = [cyl(0.155, 0.4, (0, 0, 0), found, parent=spare), cyl(0.06, 0.06, (0, 0, 0.23), chrome, parent=spare, bevel=0.01)]
tube([(-0.36, 0, 1.4), (-0.1, 0.1, 1.15), (0.3, 0, 1.3), (0.4, -0.2, 1.4)], 0.026, mat("wire", "#2f5f8f", 0.5), parent=ins)
# A paper tag on the empty bay
tag = mat("tag", "#f4e7c9", 0.9)
ties = tube([(0.32, -0.34, 0.75), (0.75, -0.86, 0.72), (1.2, -1.02, 0.86)], 0.012, mat("string", "#c9b48b", 0.9), parent=ins)
tg = group((1.32, -1.1, 0.55), (0.12, 0.1, 0.1), 1, ins)
box((0.66, 0.02, 0.46), (0, 0, 0), tag, 0.008, parent=tg)
cu = bpy.data.curves.new("tagtext", "FONT")
cu.body, cu.size, cu.align_x, cu.align_y, cu.space_line = "Missing\npart", 0.15, "CENTER", "CENTER", 0.85
t = add(bpy.data.objects.new("tagtext", cu), mat("tag ink", "#a5231b", 0.9), tg)
t.location, t.rotation_euler = (0, -0.014, 0.0), (math.pi / 2, 0, 0)

# Inspection stand: walnut base, two rails, and a ring that rides up them
st = group((SPOT.x, SPOT.y, SPOT.z), (0, 0, -0.6))
cyl(1.92, 0.2, (0, 0, 0.1), wood("stand wood", "#5a341d", "#9b6238"), parent=st, bevel=0.05)
cyl(1.5, 0.012, (0, 0, 0.206), felt, parent=st, bevel=0)
slide = group((0, 0, 0), parent=st)  # the ring, its two brass runners and its light
for s in (-1, 1):
    a = s * 1.0 + math.pi / 2
    px, py = 1.78 * math.cos(a), 1.78 * math.sin(a)
    cyl(0.055, 4.6, (px, py, 2.45), BLACK, parent=st)
    ball(0.1, (px, py, 4.78), BRASS, parent=st)
    cyl(0.12, 0.3, (px, py, 0), BRASS, parent=slide)
ring(1.78, 0.085, (0, 0, 0), BLACK, parent=slide)
ringlight = mat("ring light", "#ffcf8c", 0.5, emit=1)
ring(1.69, 0.03, (0, 0, 0), ringlight, parent=slide)


# Light

window_light = light("AREA", (RIGHT + 1.2, cy, cz), 1000, "#86a9ea", 9, aim=(-2, -9, 6), size_y=9)
light("AREA", (0.6, -0.7, DESK + 3.6), 620, "#ffa75a", 8.5, aim=(0.6, 5, DESK + 4.4), size_y=2.6)
light("AREA", (-9, -30, 27), 9000, "#ffcfa0", 14, aim=(1, -2, 9))
light("AREA", (5.5, -10, 24), 1500, "#ffc996", 7, aim=(4.5, 0, 16.5))  # washes the wall behind the name
light("AREA", (-15, -11, 21), 1500, "#ffc996", 8, aim=(-15, 0, 11))  # and beside the shelf
key_light = light("AREA", (SPOT.x - 6.5, SPOT.y - 4, DESK + 6), 0, "#ffe1bd", 3.5, aim=SPOT + Vector((0, 0, 1.6)))
inner = light("POINT", (SPOT.x, SPOT.y, SPOT.z + 1.7), 0, "#ffd9a4", 0.3)
world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = lin("#5a5f7d")
world.node_tree.nodes["Background"].inputs[1].default_value = 0.3


# His name on a streetcar destination sign, like the one on the robot's head.
def name_sign(at, width, height, lines):
    """lines: (text, width on the glass, height above the sign's middle)"""
    g = group(at)
    # The stripe is painted on the casing, so it follows the round corners exactly.
    casing = mat("sign casing", RED, 0.3, coat=0.6)
    nt = casing.node_tree
    where, axes = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ")
    near, paint = nt.nodes.new("ShaderNodeMath"), nt.nodes.new("ShaderNodeMix")
    near.operation, near.inputs[1].default_value, near.inputs[2].default_value = "COMPARE", 0.47 - height / 2, 0.085
    paint.data_type = "RGBA"
    paint.inputs["A"].default_value, paint.inputs["B"].default_value = lin(RED), lin(CREAM)
    nt.links.new(where.outputs["Object"], axes.inputs[0])
    nt.links.new(axes.outputs["Z"], near.inputs[0])
    nt.links.new(near.outputs[0], paint.inputs["Factor"])
    nt.links.new(paint.outputs["Result"], nt.nodes["Principled BSDF"].inputs["Base Color"])
    parts = [box((width, 0.9, height), (0, 0, 0), casing, 0.62, parent=g, seg=12)]
    parts.append(box((width - 0.95, 0.3, height - 1.32), (0, -0.4, 0.17), mat("sign rim", "#b9b2a6", 0.32, 1), 0.2, parent=g))
    parts.append(box((width - 1.1, 0.3, height - 1.47), (0, -0.42, 0.17), mat("sign glass", "#14161b", 0.45), 0.16, parent=g))
    for x in (1.6 - width / 2, width / 2 - 1.6):  # two brass arms hold it off the wall
        parts.append(cyl(0.13, 0.55, (x, 0.18, height / 2 + 0.12), BRASS, parent=g))
        parts.append(ball(0.19, (x, 0.18, height / 2 + 0.42), BRASS, parent=g))
    for text, wide, z in lines:
        cu = bpy.data.curves.new("name", "FONT")
        cu.font = bpy.data.fonts.load(str(HERE / "jost-600.ttf"), check_existing=True)
        cu.body, cu.align_x, cu.space_character, cu.extrude = text, "CENTER", 1.05, 0.01
        o = add(bpy.data.objects.new("name", cu), mat("name light", "#ffd9a0", 0.5, emit=3.0), g)
        o.location, o.rotation_euler = (0, -0.59, z), (math.pi / 2, 0, 0)
        bpy.context.view_layer.update()
        o.scale = (wide / o.dimensions.x,) * 3
        parts.append(o)
    # The window throws a hard-edged patch of light across one corner, so the sign skips it.
    skip = bpy.data.collections.new("sign")
    for o in parts:
        skip.objects.link(o)
    window_light.light_linking.receiver_collection = skip
    for c in skip.collection_objects:
        c.light_linking.link_state = "EXCLUDE"


if A.bare:
    pass
elif PHONE:
    name_sign((6.1, -0.5, 18.35), 9.9, 4.1, [("DINESH", 4.2, 0.42), ("DAWONAUTH", 7.4, -0.76)])
else:
    name_sign((3.75, -0.5, 17.0), 14.2, 2.85, [("DINESH DAWONAUTH", 11.9, -0.31)])

# The move: the room, the shelf, the monitor, the robot, then the verdict.
# Pauses live in the page, so no picture is rendered twice.

LAST = 95
STOPS = [0, 22, 50, 70, 95]
PATH = {  # position, target, lens, what to focus on, f-stop
    False: [
        ((-7.5, -37, 14.5), (1.7, -2, 13.0), 45, (1, -4, 9), 3.0),
        ((-9.8, -19, 12.0), (-11.4, -2, 10.5), 45, (-7.5, -3.4, 8), 0.8),
        ((-3.0, -15.5, 11.8), (0.35, -1.7, 10.8), 42, (0.6, -1.9, 11), 0.6),
        ((-6.2, -14.2, 10.7), (2.3, -4.3, 9.5), 46, (3.6, -5.1, 9.1), 0.22),
        ((-5.0, -13.2, 10.4), (2.3, -4.4, 9.38), 50, (3.6, -5.1, 9.1), 0.22),
    ],
    True: [
        ((-7.5, -37, 14.5), (5.7, -2, 12.6), 42, (1, -4, 9), 3.0),
        ((-9.0, -19, 11.5), (-8.5, -2, 8.3), 31, (-7.5, -3.4, 8), 0.8),
        ((-1.6, -16.5, 11.6), (3.3, -2, 8.6), 28, (0.6, -1.9, 11), 0.6),
        ((-6.2, -14.2, 11.2), (4.05, -4.55, 8.35), 38, (3.6, -5.1, 9.1), 0.22),
        ((-5.2, -13.3, 10.8), (4.3, -4.55, 8.2), 35.5, (3.6, -5.1, 9.1), 0.22),
    ],
}[PHONE]
RATIO = 1.95 if PHONE else 0.6
cd = bpy.data.cameras.new("cam")
cam = bpy.data.objects.new("cam", cd)
scene.collection.objects.link(cam)
scene.camera = cam
cd.sensor_fit, cd.clip_end = ("VERTICAL" if PHONE else "HORIZONTAL"), 600
cd.dof.use_dof = True


def ease(t, a, b):
    x = max(0.0, min(1.0, (t - a) / (b - a)))
    return x * x * (3 - 2 * x)


def mix(a, b, k):
    return a + (b - a) * k


UNLIT = {name: tuple(bad.node_tree.nodes["Principled BSDF"].inputs[name].default_value) for name in ("Base Color", "Emission Color")}


def glide(ys, n):
    """One smooth curve through the stops: it slows near each one, never overshoots, and only
    rests where the camera turns back."""
    xs = STOPS
    slope = [(d - c) / (b - a) for a, b, c, d in zip(xs, xs[1:], ys, ys[1:])]
    speed = [0.6 * slope[0]] + [1.2 * a * b / (a + b) if a * b > 0 else 0.0 for a, b in zip(slope, slope[1:])] + [0.0]
    i = max(0, sum(n > x for x in xs[:-1]) - 1)
    h = xs[i + 1] - xs[i]
    u = (n - xs[i]) / h
    return ((1 + 2 * u) * (1 - u) ** 2 * ys[i] + u * (1 - u) ** 2 * h * speed[i]
            + u * u * (3 - 2 * u) * ys[i + 1] + u * u * (u - 1) * h * speed[i + 1])


def pose(t):
    marks = [k / LAST for k in STOPS]
    leg = [ease(t, a, b) for a, b in zip(marks, marks[1:])]
    near, scan = ((t - a) / (b - a) for a, b in zip(marks[2:], marks[3:]))  # how far to the robot, and through the scan
    move, dim, lift, verdict = leg[2], leg[1], ease(scan, 0, 0.73), ease(scan, 0.78, 1.0)
    through = lambda pick: glide([pick(stop) for stop in PATH], t * LAST)
    point = lambda n: Vector([through(lambda stop: stop[n][axis]) for axis in range(3)])
    cam.location, aim = point(0), point(1)
    cam.rotation_euler = (aim - cam.location).to_track_quat("-Z", "Y").to_euler()
    cd.lens = through(lambda stop: stop[2])
    cd.dof.focus_distance = (cam.location - point(3)).length
    cd.dof.aperture_fstop = math.exp(through(lambda stop: math.log(stop[4])))

    bot.rotation_euler = (0, 0, mix(-0.3, -0.72, move))
    hd.rotation_euler = (mix(mix(0.0, 0.05, move), 0.13, lift), mix(0.05, -0.05, lift), mix(0.08, 0.05, move))
    down = ease(near, 0.45, 1.0)
    left.pose([mix(a, b, down) for a, b in zip((1.42, -0.1, 1.95), (1.24, -0.05, 1.3))], [mix(a, b, down) for a, b in zip((1.5, -0.2, 2.6), (1.17, -0.2, 0.92))])
    right.pose((1.28, -0.1, 1.3), (1.15, -0.3, 0.95))
    for side, p in pupils:
        p.location = (side * 0.43 + 0.05 * lift, -0.835, mix(0.08, -0.03, lift))
        p.scale = (0.85, 0.28, mix(1.3, 0.95, lift))

    # The screen dims, which leaves a quiet place for the words.
    MATS["screen"].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = mix(1.35, 0.1, dim)

    z = mix(0.2, SCAN, lift)
    for v in LINES:
        v.default_value = SPOT.z + 0.2 + z
    slide.location.z = 0.2 + z
    ringlight.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = mix(2, 30, ease(near, 0.55, 1.0))
    inner.data.energy, key_light.data.energy = 11 * lift, 330 * move
    # The headlight would sit in front of the cells, so it goes with the paint.
    for o in (rim, beam):
        o.hide_render = z > 1.0
    word = 0 if scan < 0.05 else (1 if scan < 0.83 else 2)
    for i, o in enumerate(signs):
        o.hide_render = i != word
    bad.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = mix(0.6, 5, verdict)
    tg.scale = (max(0.001, verdict),) * 3
    ties.hide_render = verdict < 0.5
    for o in spare_parts:
        o.hide_render = True
    for o in gap + dangling:
        o.hide_render = False
    for name, value in UNLIT.items():
        bad.node_tree.nodes["Principled BSDF"].inputs[name].default_value = value


BACK = ((-6.6, -18.6, 11.6), (5.55, -4.3, 8.0), 33) if PHONE else ((-7.0, -18.5, 11.6), (3.6, -4.0, 9.6), 46)


def ending(e):
    """The repair, from 0 to 1. It starts from the last picture of the scan and leaves the others alone.
    The robot holds up the missing cell, fits it, gets checked again, and passes."""
    pose(1.0)
    hold, fit, let_go = ease(e, 0, 0.22), ease(e, 0.27, 0.42), ease(e, 0.44, 0.56)
    again, passed = ease(e, 0.5, 0.78), ease(e, 0.78, 0.92)
    back = 0.1 * ease(e, 0, 0.7) + 0.9 * ease(e, 0.55, 1.0)  # drifts at first, so the camera never sits still

    def between(*stages):  # rest, holding, fitted, let go
        at = Vector(stages[0])
        for stage, k in zip(stages[1:], (hold, fit, let_go)):
            at = at.lerp(Vector(stage), k)
        return at

    rest_elbow, rest_hand = (1.28, -0.1, 1.3), (1.15, -0.3, 0.95)
    hand = between(rest_hand, (1.3, -1.12, 0.84), (0.42, -0.92, 0.86), rest_hand)
    right.pose(between(rest_elbow, (1.42, -0.45, 1.05), (1.3, -0.6, 1.1), rest_elbow), hand)
    spare.location = Vector((1.24, -1.2, 1.27)).lerp(Vector((0.18, -0.3, 0.94)), fit)
    grown = ease(hold, 0.05, 0.75)
    spare.scale = (max(0.001, grown),) * 3
    spare.location = hand.lerp(spare.location, grown)
    for o in spare_parts:
        o.hide_render = grown < 0.02
    fitted = fit > 0.9
    for o in gap + dangling:
        o.hide_render = fitted
    tg.scale = (max(0.001, 1 - hold),) * 3
    ties.hide_render = hold > 0.4
    found.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = mix(0.2, 0.0, let_go)
    lamp = bad.node_tree.nodes["Principled BSDF"].inputs
    green = good.node_tree.nodes["Principled BSDF"].inputs
    if fitted:
        for name in ("Base Color", "Emission Color", "Emission Strength"):
            lamp[name].default_value = green[name].default_value

    z = mix(SCAN, 0.2, again)
    for v in LINES:
        v.default_value = SPOT.z + 0.2 + z
    slide.location.z = 0.2 + z
    inner.data.energy = 11 * (1 - again)
    ringlight.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = mix(30, 4, passed)
    for o in (rim, beam):
        o.hide_render = z > 1.0
    for i, o in enumerate(signs):
        o.hide_render = i != (2 if not fitted else 1 if passed < 0.5 else 0)

    # It looks at the part, follows the ring down, then looks up at you.
    def gaze(*stages):
        v = Vector(stages[0])
        for stage, k in zip(stages[1:], (hold, let_go, passed)):
            v = v.lerp(Vector(stage), k)
        return v

    hd.rotation_euler = gaze((0.13, -0.05, 0.05), (0.2, 0.05, 0.22), (0.17, 0, 0.05), (0, 0, 0.05))
    x, drop, tall = gaze((0.05, -0.03, 0.95), (0.12, -0.06, 0.95), (0.02, mix(-0.03, -0.13, again), 0.9), (0, 0.1, 1.35))
    for side, p in pupils:
        p.location = (side * 0.43 + x, -0.835, drop)
        p.scale = (0.85, 0.28, tall)
    left.pose([mix(a, b, passed) for a, b in zip((1.24, -0.05, 1.3), (1.42, -0.1, 1.95))], [mix(a, b, passed) for a, b in zip((1.17, -0.2, 0.92), (1.5, -0.2, 2.6))])

    a, b = PATH[-1], BACK
    cam.location = Vector(a[0]).lerp(Vector(b[0]), back)
    aim = Vector(a[1]).lerp(Vector(b[1]), back)
    cam.rotation_euler = (aim - cam.location).to_track_quat("-Z", "Y").to_euler()
    cd.lens = mix(a[2], b[2], back)
    cd.dof.focus_distance = (cam.location - Vector(a[3])).length
    cd.dof.aperture_fstop = math.exp(mix(math.log(a[4]), math.log(0.5), back))


r = scene.render
r.engine = "CYCLES"
r.resolution_x, r.resolution_y = A.width, round(A.width * RATIO / 2) * 2
c = scene.cycles
c.samples, c.use_adaptive_sampling, c.adaptive_threshold = A.samples, True, 0.02
c.use_denoising, c.denoiser, c.denoising_use_gpu = True, "OPENIMAGEDENOISE", True
c.transparent_max_bounces, c.max_bounces, c.sample_clamp_indirect = 24, 9, 6
try:
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "METAL"
    prefs.get_devices()
    for dev in prefs.devices:
        dev.use = dev.type == "METAL"
    c.device = "GPU"
except Exception as err:  # noqa: BLE001
    print("GPU unavailable, using CPU:", err)
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"
scene.view_settings.exposure = 0.0
r.image_settings.file_format = "PNG"


REPAIR = 40
FINE = 104  # from here things move faster, so there are two pictures for every step
COUNT = FINE + (LAST + REPAIR - FINE) * 2 + 1


def show(n):
    """Steps 0 to 95 tell the story. The rest are the repair."""
    n = min(n, FINE) + max(0, n - FINE) / 2
    if n <= LAST:
        pose(n / LAST)
    else:
        ending((n - LAST) / REPAIR)


frames = [float(n) for n in A.at.split(",")] if A.at else range(COUNT)
if A.flow:
    # Blender works out pixel movement from keyframes, so write the move down as keys.
    moving = [(cam, "location"), (cam, "rotation_euler"), (cd, "lens"), (bot, "rotation_euler"), (hd, "rotation_euler"), (slide, "location"), (tg, "scale"), (spare, "location"), (spare, "scale")]
    moving += [(p, path) for _, p in pupils for path in ("location", "scale")]
    for a in (left, right):
        moving += [(a.hand, "location"), (a.thumb, "location")] + [(bp, "co") for bp in a.tube.data.splines[0].bezier_points]
    for i in range(COUNT):
        show(i)
        for thing, path in moving:
            thing.keyframe_insert(path, frame=i)
    cd.dof.use_dof = False
    # Light bends through the water glass, which scatters its movement. Treat it as solid.
    solid = gn.nodes.new("ShaderNodeBsdfDiffuse")
    gn.links.new(solid.outputs[0], next(n for n in gn.nodes if n.type == "OUTPUT_MATERIAL").inputs[0])
    c.samples, c.use_denoising, c.use_adaptive_sampling = 1, False, False
    r.filter_size = 0.01
    scene.view_layers[0].use_pass_vector = True
    r.image_settings.media_type = "MULTI_LAYER_IMAGE"
    r.image_settings.file_format = "OPEN_EXR_MULTILAYER"
else:
    r.use_persistent_data = True
for i in frames:
    if A.flow:
        scene.frame_set(int(i))
    show(i)
    name = f"{int(i):03d}" if i == int(i) else f"{i:05.1f}"
    r.filepath = str(Path(A.out).resolve() / f"{name}.{'exr' if A.flow else 'png'}")
    bpy.ops.render.render(write_still=True)
if A.blend:
    bpy.ops.wm.save_as_mainfile(filepath=A.blend)
