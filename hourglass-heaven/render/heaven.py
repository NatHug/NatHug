"""A heavenly, futuristic winged hourglass: white porcelain and gold, floating in wheels of light.
Pass A: the art, the chambers' insides see-through (the widget draws live sand bars behind them).
        Anything seen through the glass is see-through too, so nothing hides the live sand.
Pass B: the glass reflections alone. Also writes holes.json: the live bars' places.
Usage: python heaven.py -- OUTDIR SAMPLES WIDTH HEIGHT
"""
import bpy, bmesh, math, sys, os, json, random
from mathutils import Vector, Euler
from bpy_extras.object_utils import world_to_camera_view

args = sys.argv[sys.argv.index("--") + 1:]
OUT, SAMPLES, RW, RH = args[0], int(args[1]), int(args[2]), int(args[3])
os.makedirs(OUT, exist_ok=True)
E = os.environ.get

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = "CYCLES"
cy = scene.cycles
cy.device = "CPU"
cy.samples = SAMPLES
cy.use_denoising = True
cy.max_bounces = 16
cy.glossy_bounces = 8
cy.transmission_bounces = 8
cy.transparent_max_bounces = 32
cy.caustics_reflective = cy.caustics_refractive = False
cy.blur_glossy = 0.5
scene.render.film_transparent = True
scene.render.resolution_x, scene.render.resolution_y = RW, RH
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGBA"
scene.view_settings.view_transform = "AgX"
try:
    scene.view_settings.look = E("LOOK", "AgX - Base Contrast")
except Exception:
    pass
scene.view_settings.exposure = float(E("EXPO", "0"))
coll = scene.collection
GLASS_OBS, ALL, MATS = [], [], []


def link(ob):
    if ob.name not in coll.objects:
        coll.objects.link(ob)
    ALL.append(ob)
    return ob


def smooth(ob):
    for p in ob.data.polygons:
        p.use_smooth = True
    return ob


def bevel(ob, w=0.006, seg=3):
    m = ob.modifiers.new("Bevel", "BEVEL")
    m.width, m.segments, m.limit_method = w, seg, "ANGLE"
    return ob


# ---------------- materials ----------------
def mat(name, keep=True):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    if keep:
        MATS.append(m)
    return m, m.node_tree.nodes, m.node_tree.links, m.node_tree.nodes["Principled BSDF"]


def surface(name, color, rough, metallic=0.0, coat=0.0, sss=0.0, glow=0.0, glow_color=(1, 0.95, 0.85)):
    m, n, l, b = mat(name)
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Metallic"].default_value = metallic
    b.inputs["Roughness"].default_value = rough
    b.inputs["Coat Weight"].default_value = coat
    b.inputs["Coat Roughness"].default_value = 0.04
    b.inputs["Subsurface Weight"].default_value = sss
    if glow:
        b.inputs["Emission Color"].default_value = (*glow_color, 1)
        b.inputs["Emission Strength"].default_value = glow
    noise = n.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 300.0
    bump = n.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.02
    l.new(noise.outputs["Fac"], bump.inputs["Height"])
    l.new(bump.outputs["Normal"], b.inputs["Normal"])
    return m


def emit(name, color, strength):
    m, n, l, b = mat(name)
    n.remove(b)
    e = n.new("ShaderNodeEmission")
    e.inputs["Color"].default_value = (*color, 1)
    e.inputs["Strength"].default_value = strength
    l.new(e.outputs[0], n["Material Output"].inputs["Surface"])
    return m


PORCELAIN = surface("Porcelain", (0.9, 0.9, 0.885), 0.24, coat=1.0, sss=0.1)
GOLD = surface("Gold", (1.0, 0.76, 0.38), 0.16, metallic=1.0)
CHAMPAGNE = surface("Champagne", (0.98, 0.86, 0.66), 0.22, metallic=1.0)
FEATHER = surface("Feather", (0.92, 0.92, 0.93), 0.5, sss=0.3, glow=float(E("FGLOW", "0.35")), glow_color=(1.0, 0.95, 0.88))
_n, _l = FEATHER.node_tree.nodes, FEATHER.node_tree.links
_b = _n["Principled BSDF"]
_b.inputs["Sheen Weight"].default_value = 0.6
_tc = _n.new("ShaderNodeTexCoord"); _sep = _n.new("ShaderNodeSeparateXYZ")
_l.new(_tc.outputs["Generated"], _sep.inputs[0])
_ramp = _n.new("ShaderNodeValToRGB")
_ramp.color_ramp.elements[0].color = (1.0, 0.8, 0.5, 1)
_ramp.color_ramp.elements[1].position = 0.55
_ramp.color_ramp.elements[1].color = (0.95, 0.95, 0.97, 1)
_l.new(_sep.outputs["X"], _ramp.inputs["Fac"])
_l.new(_ramp.outputs["Color"], _b.inputs["Base Color"])
LIGHT = emit("Light", (1.0, 0.9, 0.72), float(E("LIGHTS", "9")))
ORB = emit("Orb", (1.0, 0.94, 0.82), float(E("ORBS", "16")))
STREAM = emit("Stream", (1.0, 0.6, 0.16), float(E("STREAMI", "1.1")))
MATS.remove(STREAM)


def seethrough(m):
    """What is seen through a chamber's glass becomes see-through, so the live sand behind the art stays in view."""
    n, l = m.node_tree.nodes, m.node_tree.links
    out = n["Material Output"]
    src = out.inputs["Surface"].links[0].from_socket
    lp = n.new("ShaderNodeLightPath")
    gt = n.new("ShaderNodeMath"); gt.operation = "GREATER_THAN"; gt.inputs[1].default_value = 0.5
    l.new(lp.outputs["Transparent Depth"], gt.inputs[0])
    tr = n.new("ShaderNodeBsdfTransparent")
    mx = n.new("ShaderNodeMixShader")
    l.new(gt.outputs[0], mx.inputs["Fac"])
    l.new(src, mx.inputs[1])
    l.new(tr.outputs[0], mx.inputs[2])
    l.new(mx.outputs[0], out.inputs["Surface"])


for m in MATS:
    seethrough(m)

# glass, pass A: clear, with a soft white rim (bright glass on a dark sky)
GLASS_A, n, l, b = mat("GlassA", keep=False)
n.remove(b)
lw = n.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.3
pw = n.new("ShaderNodeMath"); pw.operation = "POWER"; pw.inputs[1].default_value = 2.5
l.new(lw.outputs["Facing"], pw.inputs[0])
sc = n.new("ShaderNodeMath"); sc.operation = "MULTIPLY"; sc.inputs[1].default_value = float(E("RIM", "0.55"))
l.new(pw.outputs[0], sc.inputs[0])
tr = n.new("ShaderNodeBsdfTransparent"); tr.inputs["Color"].default_value = (0.97, 0.97, 0.98, 1)
em = n.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (0.92, 0.95, 1.0, 1); em.inputs["Strength"].default_value = 0.9
mx = n.new("ShaderNodeMixShader")
l.new(sc.outputs[0], mx.inputs["Fac"]); l.new(tr.outputs[0], mx.inputs[1]); l.new(em.outputs[0], mx.inputs[2])
l.new(mx.outputs[0], n["Material Output"].inputs["Surface"])
# glass, pass B: reflections only
GLASS_B, n, l, b = mat("GlassB", keep=False)
b.inputs["Base Color"].default_value = (0, 0, 0, 1)
b.inputs["Roughness"].default_value = 0.012
b.inputs["IOR"].default_value = 1.52


# ---------------- geometry helpers ----------------
def cyl(r, z0, z1, m, verts=96, x=0.0, y=0.0, bev=0.006):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=z1 - z0, location=(x, y, (z0 + z1) / 2), vertices=verts)
    ob = bpy.context.object
    ob.data.materials.append(m)
    smooth(ob)
    if bev:
        bevel(ob, bev)
    return link(ob)


def torus(R, r, m, loc=(0, 0, 0), rot=(0, 0, 0), seg=160):
    bpy.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=r, major_segments=seg, minor_segments=16, location=loc, rotation=rot)
    ob = bpy.context.object
    ob.data.materials.append(m)
    smooth(ob)
    return link(ob)


def sphere(r, loc, m):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=loc, segments=24, ring_count=12)
    ob = bpy.context.object
    ob.data.materials.append(m)
    smooth(ob)
    return link(ob)


def cone(r, z0, z1, m):
    bpy.ops.mesh.primitive_cone_add(radius1=r, radius2=0.0, depth=abs(z1 - z0), location=(0, 0, (z0 + z1) / 2), rotation=(0 if z1 > z0 else math.pi, 0, 0), vertices=64)
    ob = bpy.context.object
    ob.data.materials.append(m)
    smooth(ob)
    return link(ob)


def lathe(name, prof, m, seg=96):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    rings = []
    for r, z in prof:
        rings.append([bm.verts.new((0, 0, z))] if r < 1e-6 else [bm.verts.new((r * math.cos(2 * math.pi * i / seg), r * math.sin(2 * math.pi * i / seg), z)) for i in range(seg)])
    for a, c in zip(rings, rings[1:]):
        for i in range(seg if max(len(a), len(c)) > 1 else 0):
            j = (i + 1) % seg
            if len(a) == 1:
                bm.faces.new((a[0], c[i], c[j]))
            elif len(c) == 1:
                bm.faces.new((a[i], a[j], c[0]))
            else:
                bm.faces.new((a[i], a[j], c[j], c[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    ob.data.materials.append(m)
    smooth(ob)
    return link(ob)


# ---------------- the chambers (same shape as the live bars: shallow domes of the bars' radius) ----------------
R_OUT, WALL, R_CAP = 0.19, 0.024, 0.25
R_IN = R_OUT - WALL
CH = {"top": (0.14, 0.98), "bottom": (-0.98, -0.14)}


def chamber_profile(r, R, z0, z1, n=20):
    pe = math.asin(min(r / R, 1.0))
    pts = [(0, z0)]
    for k in range(1, n + 1):
        f = pe * k / n
        pts.append((R * math.sin(f), z0 + R - R * math.cos(f)))
    for k in range(n, 0, -1):
        f = pe * k / n
        pts.append((R * math.sin(f), z1 - R + R * math.cos(f)))
    pts.append((0, z1))
    return pts


for name, (z0, z1) in CH.items():
    GLASS_OBS += [lathe("Glass_" + name + "_in", chamber_profile(R_IN, R_CAP, z0, z1), GLASS_A),
                  lathe("Glass_" + name + "_out", chamber_profile(R_OUT, R_CAP + WALL, z0 - WALL, z1 + WALL), GLASS_A)]


def notched_socket(r0, r1, za, zb, gap_deg, m, seg=96):
    me = bpy.data.meshes.new("Socket")
    bm = bmesh.new()
    a0, a1 = math.radians(gap_deg), math.radians(360 - gap_deg)
    ring = []
    for k in range(seg + 1):
        a = a0 + (a1 - a0) * k / seg
        c, s_ = math.sin(a), -math.cos(a)
        ring.append([bm.verts.new((r * c, r * s_, z)) for r, z in ((r0, za), (r1, za), (r1, zb), (r0, zb))])
    for k in range(seg):
        for q in range(4):
            bm.faces.new((ring[k][q], ring[k][(q + 1) % 4], ring[k + 1][(q + 1) % 4], ring[k + 1][q]))
    bm.faces.new(ring[0][::-1])
    bm.faces.new(ring[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new("Socket", me)
    ob.data.materials.append(m)
    bevel(ob, 0.004, 2)
    smooth(ob)
    return link(ob)


for name, (z0, z1) in CH.items():
    for apex, s in ((z0, 1), (z1, -1)):
        za, zb = sorted((apex - s * 0.045, apex + s * 0.062))
        notched_socket(0.193, 0.214, za, zb, 28, PORCELAIN)
        torus(0.2045, 0.005, GOLD, (0, 0, apex + s * 0.062))
        torus(0.2045, 0.0035, LIGHT, (0, 0, apex + s * 0.05))

# ---------------- the neck: a gold collar with a heart of light ----------------
cyl(0.1, -0.08, 0.08, GOLD, verts=64)
for z in (-0.1, 0.1):
    cyl(0.235, z - 0.018, z + 0.018, PORCELAIN, bev=0.008)
    torus(0.236, 0.006, GOLD, (0, 0, z))
torus(0.108, 0.02, LIGHT, (0, 0, 0))
cyl(0.0055, -1.0, -0.06, STREAM, verts=16, bev=0)          # the falling stream

# ---------------- pillars that hug the chambers ----------------
for x in (-0.226, 0.226):
    cyl(0.036, -1.0, 1.0, PORCELAIN, verts=32, x=x, bev=0.004)
    for z in (-0.82, -0.5, -0.2, 0.2, 0.5, 0.82):
        torus(0.0385, 0.005, GOLD, (x, 0, z), seg=48)

# ---------------- caps, mirrored: porcelain tiers with gold rims and a spire of gold ----------------
for s in (-1, 1):
    z = s * 1.0
    cyl(0.24, *sorted((z, z + s * 0.04)), PORCELAIN, bev=0.008)
    cyl(0.48, *sorted((z + s * 0.04, z + s * 0.11)), PORCELAIN, verts=128, bev=0.02)
    torus(0.48, 0.012, GOLD, (0, 0, z + s * 0.075))
    torus(0.462, 0.004, LIGHT, (0, 0, z + s * 0.112))
    cyl(0.34, *sorted((z + s * 0.11, z + s * 0.16)), PORCELAIN, verts=96, bev=0.015)
    torus(0.34, 0.008, GOLD, (0, 0, z + s * 0.135))
    cone(0.09, z + s * 0.16, z + s * 0.36, GOLD)
    sphere(0.028, (0, 0, z + s * 0.38), ORB)

# ---------------- wheels within wheels: rings of gold with lines of light, studded with points of light ----------------
RINGS = [(0.98, (68, 0, 25), GOLD, 12), (0.86, (72, 12, -42), CHAMPAGNE, 10), (0.7, (9, -6, 0), GOLD, 9)]
for R, (rx, ry, rz), m, n_orbs in RINGS:
    rot = Euler((math.radians(rx), math.radians(ry), math.radians(rz)))
    torus(R, 0.016, m, rot=rot)
    torus(R - 0.024, 0.0055, LIGHT, rot=rot)
    for k in range(n_orbs):
        t = 2 * math.pi * (k + 0.25) / n_orbs
        p = Vector((R * math.cos(t), R * math.sin(t), 0))
        p.rotate(rot)
        sphere(0.026, p, ORB)
        torus(0.036, 0.006, GOLD, p, rot=rot, seg=32)


# ---------------- wings: time flies ----------------
def feather(L, W, loc, ang, side, m=FEATHER, bend=0.06, yaw=0.0, twist=0.0):
    """A flat feather along its own x: a narrow quill end, a broad vane, a rounded tip; curved upward a little."""
    n = 32
    top, bot = [], []
    for k in range(n + 1):
        t = k / n
        w = W * (math.sin(math.pi * min(0.12 + t * 0.86, 1.0)) ** 0.5) * (0.55 + 0.45 * math.sin(math.pi * t * 0.9))
        lift = bend * L * t * t
        top.append((t * L, lift + w))
        bot.append((t * L, lift - 0.62 * w))
    pts = top + bot[::-1][1:-1]
    me = bpy.data.meshes.new("Feather")
    bm = bmesh.new()
    vs = [bm.verts.new((x, 0, z)) for x, z in pts]
    bm.faces.new(vs)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new("Feather", me)
    ob.data.materials.append(m)
    so = ob.modifiers.new("Solid", "SOLIDIFY")
    so.thickness = 0.005
    ob.location = loc
    ob.rotation_euler = (twist, -ang if side > 0 else math.pi + ang, side * yaw)
    return link(ob)


rw = random.Random(5)
for side in (-1, 1):
    sx = side * 0.25
    SW = math.radians(float(E("SWEEP", "18")))
    rows = [  # (count, angle from, angle to, length from, length to, width, depth, bend)
        (14, -10, 74, 0.42, 0.84, 0.1, 0.32, 0.07),     # flight feathers
        (11, -6, 70, 0.3, 0.56, 0.09, 0.25, 0.05),      # secondaries
        (8, -2, 64, 0.17, 0.32, 0.08, 0.19, 0.03),      # coverts
    ]
    for count, a0, a1, l0, l1, wd, y0, bd in rows:
        for i in range(count):
            f = i / (count - 1)
            a = math.radians(a0 + (a1 - a0) * f + rw.uniform(-2, 2))
            L = (l0 + (l1 - l0) * f ** 0.85) * rw.uniform(0.95, 1.04)
            feather(L, wd * (0.9 + 0.2 * f), (sx, y0 - i * 0.006, 0.02), a, side, bend=bd,
                    yaw=SW, twist=math.radians(rw.uniform(-12, 12)))

# a ring of light under the hourglass: it floats
torus(0.42, 0.006, LIGHT, (0, 0, -1.39), rot=(math.radians(4), 0, 0))
torus(0.30, 0.004, LIGHT, (0, 0, -1.43), rot=(math.radians(4), 0, 0))

# ---------------- world, lights, camera ----------------
world = bpy.data.worlds.new("W")
scene.world = world
world.use_nodes = True
wn, wl = world.node_tree.nodes, world.node_tree.links
wn.clear()
tc = wn.new("ShaderNodeTexCoord"); sp = wn.new("ShaderNodeSeparateXYZ"); mr = wn.new("ShaderNodeMapRange")
mr.inputs["From Min"].default_value = -1.0
wr = wn.new("ShaderNodeValToRGB")
wr.color_ramp.elements[0].color = (0.05, 0.05, 0.09, 1)
wr.color_ramp.elements[1].color = (0.9, 0.88, 0.85, 1)
bg = wn.new("ShaderNodeBackground"); bg.inputs["Strength"].default_value = float(E("WORLD", "0.6"))
wo = wn.new("ShaderNodeOutputWorld")
wl.new(tc.outputs["Generated"], sp.inputs[0]); wl.new(sp.outputs["Z"], mr.inputs["Value"])
wl.new(mr.outputs["Result"], wr.inputs["Fac"]); wl.new(wr.outputs["Color"], bg.inputs["Color"]); wl.new(bg.outputs[0], wo.inputs["Surface"])

LIGHT_K = float(E("LIGHTK", "0.3"))


def area(name, loc, size, energy, color=(1, 1, 1), target=(0, 0, 0)):
    lt = bpy.data.lights.new(name, "AREA")
    lt.shape = "RECTANGLE"
    lt.size, lt.size_y = size
    lt.energy, lt.color = energy * LIGHT_K, color
    ob = bpy.data.objects.new(name, lt)
    coll.objects.link(ob)
    ob.location = loc
    ob.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return ob


area("Key", (-2.5, -5.0, 4.0), (3.0, 3.0), 1600, (1.0, 0.97, 0.92))
area("Fill", (3.5, -5.0, 0.0), (4.0, 4.0), 600, (0.92, 0.95, 1.0))
area("Top", (0.0, -0.5, 6.0), (3.0, 3.0), 900, (1.0, 0.94, 0.84))
area("RimL", (-3.0, 2.5, 0.8), (0.6, 5.0), 900, (1.0, 0.9, 0.75))
area("RimR", (3.0, 2.5, 0.8), (0.6, 5.0), 900, (0.85, 0.9, 1.0))
area("FrontStrip", (-1.6, -6.0, 0.3), (0.22, 3.2), 900)
area("Under", (0.0, -1.0, -4.0), (2.0, 2.0), 500, (1.0, 0.85, 0.6))

camd = bpy.data.cameras.new("Cam")
camd.type = "ORTHO"
camd.ortho_scale = float(E("OSCALE", "2.95"))
cam = bpy.data.objects.new("Cam", camd)
coll.objects.link(cam)
TILT = math.radians(5)
cam.location = (0, -20 * math.cos(TILT), 20 * math.sin(TILT) - 0.02)
cam.rotation_euler = (math.pi / 2 - TILT, 0, 0)
scene.camera = cam
bpy.context.view_layer.update()


def px(p):
    v = world_to_camera_view(scene, cam, Vector(p))
    return v.x, 1 - v.y


holes = {}
for name, (z0, z1) in CH.items():
    (xb, yb), (xt, yt), (xr, _) = px((0, 0, z0 + R_CAP)), px((0, 0, z1 - R_CAP)), px((R_CAP, 0, z0 + R_CAP))
    rx = xr - xb
    ry = rx * RW / RH
    holes[name] = {"cx": (xb + xt) / 2, "cy": (yb + yt) / 2, "w": 2 * rx, "h": abs(yb - yt) + 2 * ry}
json.dump(holes, open(os.path.join(OUT, "holes.json"), "w"), indent=1)
print("HOLES", json.dumps(holes))

scene.render.filepath = os.path.join(OUT, "passA.png")
bpy.ops.render.render(write_still=True)

if E("NOB") != "1":
    for ob in GLASS_OBS:
        ob.data.materials[0] = GLASS_B
    for ob in ALL:
        if ob not in GLASS_OBS:
            ob.is_holdout = True
    cy.samples = max(32, SAMPLES // 2)
    scene.render.filepath = os.path.join(OUT, "passB.png")
    bpy.ops.render.render(write_still=True)
print("DONE")
