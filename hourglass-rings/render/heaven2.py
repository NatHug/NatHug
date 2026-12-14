"""A heavenly hourglass inside interlocking rings of pale crystal and rose gold, studded with pearls and gems.
Pass A: the art, the chambers' insides see-through (the widget draws live sand bars behind them);
        anything seen through a chamber's glass is see-through too.
Pass B: the chambers' glass reflections alone. Also writes holes.json: the live bars' places.
Usage: python heaven2.py -- OUTDIR SAMPLES WIDTH HEIGHT
"""
import bpy, bmesh, math, sys, os, json, random
from mathutils import Vector, Euler, Matrix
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
cy.max_bounces = 24
cy.glossy_bounces = 8
cy.transmission_bounces = 16
cy.transparent_max_bounces = 32
cy.caustics_reflective = cy.caustics_refractive = False
cy.blur_glossy = 0.5
scene.render.film_transparent = True
cy.film_transparent_glass = True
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


def surface(name, color, rough, metallic=0.0, coat=0.0, sss=0.0, sheen=0.0, trans=0.0, ior=1.45, bump=0.02, bump_scale=300.0):
    m, n, l, b = mat(name)
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Metallic"].default_value = metallic
    b.inputs["Roughness"].default_value = rough
    b.inputs["Coat Weight"].default_value = coat
    b.inputs["Coat Roughness"].default_value = 0.04
    b.inputs["Subsurface Weight"].default_value = sss
    b.inputs["Sheen Weight"].default_value = sheen
    b.inputs["Transmission Weight"].default_value = trans
    b.inputs["IOR"].default_value = ior
    if bump:
        noise = n.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = bump_scale
        bp = n.new("ShaderNodeBump")
        bp.inputs["Strength"].default_value = bump
        l.new(noise.outputs["Fac"], bp.inputs["Height"])
        l.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m


def rose_gold_filigree():
    """Rose gold with an embossed, ornate pattern (cells and scrolls), brighter on the raised parts."""
    m, n, l, b = mat("RoseGold")
    b.inputs["Metallic"].default_value = 1.0
    b.inputs["Roughness"].default_value = 0.22
    tc = n.new("ShaderNodeTexCoord")
    vor = n.new("ShaderNodeTexVoronoi"); vor.inputs["Scale"].default_value = float(E("FILI", "38"))
    vor.feature = "DISTANCE_TO_EDGE"
    wav = n.new("ShaderNodeTexWave"); wav.inputs["Scale"].default_value = 22.0; wav.inputs["Distortion"].default_value = 6.0
    l.new(tc.outputs["Object"], vor.inputs["Vector"]); l.new(tc.outputs["Object"], wav.inputs["Vector"])
    mix = n.new("ShaderNodeMath"); mix.operation = "MULTIPLY"
    l.new(vor.outputs["Distance"], mix.inputs[0]); l.new(wav.outputs["Fac"], mix.inputs[1])
    ramp = n.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (0.55, 0.28, 0.2, 1)
    ramp.color_ramp.elements[1].position = 0.12
    ramp.color_ramp.elements[1].color = (1.0, 0.7, 0.58, 1)
    l.new(mix.outputs[0], ramp.inputs["Fac"])
    l.new(ramp.outputs["Color"], b.inputs["Base Color"])
    bp = n.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.6; bp.inputs["Distance"].default_value = 0.01
    l.new(mix.outputs[0], bp.inputs["Height"])
    l.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m


def emit(name, color, strength):
    m, n, l, b = mat(name)
    n.remove(b)
    e = n.new("ShaderNodeEmission")
    e.inputs["Color"].default_value = (*color, 1)
    e.inputs["Strength"].default_value = strength
    l.new(e.outputs[0], n["Material Output"].inputs["Surface"])
    return m


PEARL = surface("Pearl", (0.93, 0.91, 0.9), 0.2, coat=1.0, sss=0.12, sheen=0.4)
PORCELAIN = surface("Porcelain", (0.92, 0.9, 0.9), 0.24, coat=1.0, sss=0.1)
ROSE = rose_gold_filigree()
ROSE_PLAIN = surface("RosePlain", (1.0, 0.72, 0.6), 0.18, metallic=1.0)
CRYSTAL = surface("Crystal", (1.0, 0.9, 0.9), 0.03, trans=1.0, ior=1.5, bump=0.0)
GEM = surface("Gem", (1.0, 0.62, 0.68), 0.02, trans=1.0, ior=1.7, bump=0.0)
LIGHT = emit("Light", (1.0, 0.86, 0.78), float(E("LIGHTS", "4")))
STREAM = emit("Stream", (1.0, 0.6, 0.38), float(E("STREAMI", "1.4")))
MATS.remove(STREAM)


def seethrough(m):
    n, l = m.node_tree.nodes, m.node_tree.links
    out = n["Material Output"]
    src = out.inputs["Surface"].links[0].from_socket
    lp = n.new("ShaderNodeLightPath")
    gt = n.new("ShaderNodeMath"); gt.operation = "GREATER_THAN"; gt.inputs[1].default_value = 0.5
    l.new(lp.outputs["Transparent Depth"], gt.inputs[0])
    tr = n.new("ShaderNodeBsdfTransparent")
    mx = n.new("ShaderNodeMixShader")
    l.new(gt.outputs[0], mx.inputs["Fac"]); l.new(src, mx.inputs[1]); l.new(tr.outputs[0], mx.inputs[2])
    l.new(mx.outputs[0], out.inputs["Surface"])


for m in MATS:
    seethrough(m)

# chamber glass, pass A: clear, a soft grey edge (reads on a light sky and on a dark one)
GLASS_A, n, l, b = mat("GlassA", keep=False)
n.remove(b)
lw = n.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.35
ramp = n.new("ShaderNodeValToRGB")
ramp.color_ramp.elements[0].color = (0.995, 0.995, 0.995, 1)
ramp.color_ramp.elements[1].position = 0.9
ramp.color_ramp.elements[1].color = (0.8, 0.79, 0.83, 1)
l.new(lw.outputs["Facing"], ramp.inputs["Fac"])
tr = n.new("ShaderNodeBsdfTransparent")
l.new(ramp.outputs["Color"], tr.inputs["Color"])
l.new(tr.outputs[0], n["Material Output"].inputs["Surface"])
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
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=loc, segments=32, ring_count=16)
    ob = bpy.context.object
    ob.data.materials.append(m)
    smooth(ob)
    return link(ob)


def cone(r, z0, z1, m, verts=8):
    bpy.ops.mesh.primitive_cone_add(radius1=r, radius2=0.0, depth=abs(z1 - z0), location=(0, 0, (z0 + z1) / 2), rotation=(0 if z1 > z0 else math.pi, 0, 0), vertices=verts)
    ob = bpy.context.object
    ob.data.materials.append(m)
    return link(ob)


def revolve(name, prof, m, seg=192, loop=False):
    """Turn a profile of (r, z) points around Z. loop: the profile is a closed ring (no points on the axis)."""
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    rings = []
    for r, z in prof:
        rings.append([bm.verts.new((0, 0, z))] if r < 1e-6 else [bm.verts.new((r * math.cos(2 * math.pi * i / seg), r * math.sin(2 * math.pi * i / seg), z)) for i in range(seg)])
    pairs = list(zip(rings, rings[1:])) + ([(rings[-1], rings[0])] if loop else [])
    for a, c in pairs:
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


def rounded_rect(r0, r1, z0, z1, c, n=6):
    """A closed profile: a rounded rectangle in (r, z)."""
    pts = []
    for (cr, cz, a0) in ((r1 - c, z0 + c, -90), (r1 - c, z1 - c, 0), (r0 + c, z1 - c, 90), (r0 + c, z0 + c, 180)):
        for k in range(n + 1):
            a = math.radians(a0 + 90 * k / n)
            pts.append((cr + c * math.cos(a), cz + c * math.sin(a)))
    return pts


def beads(name, points, r, m, subdiv=2, rot=None):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    for p in points:
        bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=r, matrix=Matrix.Translation(p), calc_uvs=False)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    ob.data.materials.append(m)
    if subdiv > 1:
        smooth(ob)
    if rot is not None:
        ob.rotation_euler = rot
    return link(ob)


# ---------------- the chambers (the live bars' shape) ----------------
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
    GLASS_OBS += [revolve("Glass_" + name + "_in", chamber_profile(R_IN, R_CAP, z0, z1), GLASS_A, seg=96),
                  revolve("Glass_" + name + "_out", chamber_profile(R_OUT, R_CAP + WALL, z0 - WALL, z1 + WALL), GLASS_A, seg=96)]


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
        notched_socket(0.193, 0.214, za, zb, 28, PEARL)
        torus(0.2045, 0.006, ROSE_PLAIN, (0, 0, apex + s * 0.062))

# ---------------- the neck: rose gold, a pearl of light ----------------
cyl(0.1, -0.08, 0.08, ROSE, verts=64)
for z in (-0.1, 0.1):
    cyl(0.235, z - 0.018, z + 0.018, PEARL, bev=0.008)
    torus(0.236, 0.007, ROSE_PLAIN, (0, 0, z))
torus(0.106, 0.018, LIGHT, (0, 0, 0))
cyl(0.0055, -1.0, -0.06, STREAM, verts=16, bev=0)

# ---------------- pillars: pearl with rose gold bands ----------------
for x in (-0.226, 0.226):
    cyl(0.036, -1.0, 1.0, PEARL, verts=32, x=x, bev=0.004)
    for z in (-0.82, -0.5, -0.2, 0.2, 0.5, 0.82):
        torus(0.0385, 0.006, ROSE_PLAIN, (x, 0, z), seg=48)

# ---------------- caps: pearl tiers, rose gold filigree bands, bead rows, a crystal point ----------------
for s in (-1, 1):
    z = s * 1.0
    cyl(0.24, *sorted((z, z + s * 0.04)), PEARL, bev=0.008)
    revolve("CapBand", rounded_rect(0.44, 0.5, *sorted((z + s * 0.04, z + s * 0.12)), 0.012), ROSE, seg=192, loop=True)
    cyl(0.44, *sorted((z + s * 0.04, z + s * 0.12)), PEARL, verts=128, bev=0.0)
    n_b = 96
    beads("CapBeads", [Vector((0.505 * math.cos(2 * math.pi * k / n_b), 0.505 * math.sin(2 * math.pi * k / n_b), z + s * 0.08)) for k in range(n_b)], 0.013, PEARL)
    cyl(0.34, *sorted((z + s * 0.12, z + s * 0.17)), PEARL, verts=96, bev=0.015)
    torus(0.34, 0.009, ROSE_PLAIN, (0, 0, z + s * 0.145))
    cone(0.075, z + s * 0.17, z + s * 0.36, CRYSTAL, verts=8)
    sphere(0.026, (0, 0, z + s * 0.375), PEARL)

# ---------------- the rings: bands of pale crystal over rose gold filigree, rows of pearls and gems ----------------
RINGS = [  # radius, rotation (deg), band width, band thickness
    (1.0, (20, -8, 0), 0.13, 0.045),
    (0.9, (90, 22, 38), 0.11, 0.04),
    (0.8, (64, -34, -52), 0.1, 0.038),
]
for R, (rx, ry, rz), wd, th in RINGS:
    rot = Euler((math.radians(rx), math.radians(ry), math.radians(rz)))
    core = revolve("RingCore", rounded_rect(R - th + 0.01, R - 0.01, -wd / 2 + 0.012, wd / 2 - 0.012, 0.008), ROSE, loop=True)
    shell = revolve("RingCrystal", rounded_rect(R - th, R, -wd / 2, wd / 2, 0.016), CRYSTAL, loop=True)
    for ob in (core, shell):
        ob.rotation_euler = rot
    n_p = int(2 * math.pi * R / 0.034)
    for zr in (-wd / 2 + 0.014, wd / 2 - 0.014):
        beads("Pearls", [Vector(((R + 0.006) * math.cos(2 * math.pi * k / n_p), (R + 0.006) * math.sin(2 * math.pi * k / n_p), zr)) for k in range(n_p)], 0.0125, PEARL, rot=rot)
    n_g = int(2 * math.pi * R / 0.075)
    beads("Gems", [Vector(((R + 0.012) * math.cos(2 * math.pi * (k + 0.5) / n_g), (R + 0.012) * math.sin(2 * math.pi * (k + 0.5) / n_g), 0)) for k in range(n_g)], 0.021, GEM, subdiv=1, rot=rot)

# ---------------- world, lights, camera: soft, bright, heavenly ----------------
world = bpy.data.worlds.new("W")
scene.world = world
world.use_nodes = True
wn, wl = world.node_tree.nodes, world.node_tree.links
wn.clear()
tc = wn.new("ShaderNodeTexCoord"); sp = wn.new("ShaderNodeSeparateXYZ"); mr = wn.new("ShaderNodeMapRange")
mr.inputs["From Min"].default_value = -1.0
wr = wn.new("ShaderNodeValToRGB")
wr.color_ramp.elements[0].color = (0.75, 0.72, 0.74, 1)
wr.color_ramp.elements[1].color = (1.0, 0.98, 0.97, 1)
bg = wn.new("ShaderNodeBackground"); bg.inputs["Strength"].default_value = float(E("WORLD", "0.9"))
wo = wn.new("ShaderNodeOutputWorld")
wl.new(tc.outputs["Generated"], sp.inputs[0]); wl.new(sp.outputs["Z"], mr.inputs["Value"])
wl.new(mr.outputs["Result"], wr.inputs["Fac"]); wl.new(wr.outputs["Color"], bg.inputs["Color"]); wl.new(bg.outputs[0], wo.inputs["Surface"])

LK = float(E("LIGHTK", "0.12"))


def area(name, loc, size, energy, color=(1, 1, 1), target=(0, 0, 0)):
    lt = bpy.data.lights.new(name, "AREA")
    lt.shape = "RECTANGLE"
    lt.size, lt.size_y = size
    lt.energy, lt.color = energy * LK, color
    ob = bpy.data.objects.new(name, lt)
    coll.objects.link(ob)
    ob.location = loc
    ob.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return ob


area("Key", (-3.0, -5.0, 4.5), (5.0, 5.0), 1800, (1.0, 0.97, 0.95))
area("Fill", (4.0, -5.0, 0.5), (5.0, 5.0), 700, (0.97, 0.96, 1.0))
area("Top", (0.0, -0.5, 6.0), (4.0, 4.0), 900, (1.0, 0.96, 0.93))
area("Rim", (0.0, 4.0, 1.5), (5.0, 2.0), 900, (1.0, 0.92, 0.9))
area("FrontStrip", (-1.6, -6.0, 0.3), (0.22, 3.2), 700)

camd = bpy.data.cameras.new("Cam")
camd.type = "ORTHO"
camd.ortho_scale = 2.95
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
    holes[name] = {"cx": (xb + xt) / 2, "cy": (yb + yt) / 2, "w": 2 * rx, "h": abs(yb - yt) + 2 * rx * RW / RH}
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


def cloud_material(density):
    m = bpy.data.materials.new("Cloud")
    m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    n.remove(n["Principled BSDF"])
    vol = n.new("ShaderNodeVolumePrincipled")
    vol.inputs["Color"].default_value = (1, 0.985, 0.985, 1)
    vol.inputs["Anisotropy"].default_value = 0.3
    tc = n.new("ShaderNodeTexCoord")
    noise = n.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 1.9
    noise.inputs["Detail"].default_value = 12.0
    noise.inputs["Roughness"].default_value = 0.6
    l.new(tc.outputs["Object"], noise.inputs["Vector"])
    vlen = n.new("ShaderNodeVectorMath"); vlen.operation = "LENGTH"
    l.new(tc.outputs["Object"], vlen.inputs[0])
    fall = n.new("ShaderNodeMapRange")
    fall.inputs["From Min"].default_value, fall.inputs["From Max"].default_value = 0.35, 1.0
    fall.inputs["To Min"].default_value, fall.inputs["To Max"].default_value = 1.0, 0.0
    l.new(vlen.outputs["Value"], fall.inputs["Value"])
    mul = n.new("ShaderNodeMath"); mul.operation = "MULTIPLY"
    l.new(noise.outputs["Fac"], mul.inputs[0]); l.new(fall.outputs["Result"], mul.inputs[1])
    dens = n.new("ShaderNodeMapRange")
    dens.inputs["From Min"].default_value, dens.inputs["From Max"].default_value = 0.22, 0.42
    dens.inputs["To Min"].default_value, dens.inputs["To Max"].default_value = 0.0, density
    l.new(mul.outputs[0], dens.inputs["Value"])
    l.new(dens.outputs["Result"], vol.inputs["Density"])
    l.new(vol.outputs[0], n["Material Output"].inputs["Volume"])
    return m


if E("NOC") != "1":
    for ob in ALL:
        ob.hide_render = True
        ob.is_holdout = False
    CLOUD = cloud_material(float(E("CDENS", "14")))
    rc = random.Random(4)
    puffs = []
    for k in range(11):                                    # a wide bank under the hourglass
        x = -1.2 + 2.4 * k / 10 + rc.uniform(-0.06, 0.06)
        puffs.append(((x, rc.uniform(0.4, 1.4), -1.32 + rc.uniform(-0.04, 0.12)), (rc.uniform(0.42, 0.58), 0.55, rc.uniform(0.34, 0.46))))
    for sx in (-1, 1):                                     # billows rising at the sides, behind the rings
        puffs.append(((sx * 0.9, 1.2, -0.82), (0.46, 0.5, 0.42)))
        puffs.append(((sx * 0.86, 1.4, -0.2), (0.34, 0.4, 0.32)))
    for ob in bpy.data.objects:                            # clouds are white: give them the light they need
        if ob.type == "LIGHT":
            ob.data.energy *= float(E("CLIGHT", "4.0"))
    bg.inputs["Strength"].default_value = float(E("CWORLD", "1.6"))
    for loc, sc in puffs:
        bpy.ops.mesh.primitive_uv_sphere_add(radius=1, location=loc, segments=24, ring_count=12)
        ob = bpy.context.object
        ob.scale = sc
        ob.rotation_euler = (0, 0, rc.uniform(0, 6.28))
        ob.data.materials.append(CLOUD)
    cy.volume_step_rate = float(E("VSTEP", "2"))
    cy.volume_bounces = 1
    cy.samples = int(E("CSAMPLES", "64"))
    scene.render.resolution_percentage = int(E("CPCT", "75"))
    scene.render.filepath = os.path.join(OUT, "passC.png")
    bpy.ops.render.render(write_still=True)
print("DONE")
