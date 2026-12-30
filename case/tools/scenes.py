"""Blender scenes of the assembly; run through images.py. Colors of the drawings: gray = already fitted, orange = part of this step, red = screws and clamped fabric, blue = direction of movement."""
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True
import bpy  # noqa: E402
import numpy as np  # noqa: E402
from bpy_extras.object_utils import world_to_camera_view  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

import mesh as M  # noqa: E402
from scene_base import load_assembly, copies, smooth  # noqa: E402

ARG = sys.argv[sys.argv.index("--") + 1:]
D = json.load(open(ARG[0]))
OUTPUT, ONLY = D["output"], D["only"]
O = load_assembly(D["obj"], set(D["names"]))
for o in O.values():
    smooth(o)
    o.hide_render = True
q = math.sqrt(.5)
I, FLIP = Matrix.Identity(4), Matrix.Rotation(math.pi, 4, "Y")      # FLIP: case upside down, the front stays in front


# ---------------------------------------------------------------- materials
def linear(c):
    return [(int(c[i:i + 2], 16) / 255) ** 2.2 for i in (1, 3, 5)] + [1]


def material(name, color, rough=0.5, metallic=0.0, glow=0.0, knit=False):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    n, L = m.node_tree.nodes, m.node_tree.links
    b, c = n["Principled BSDF"], linear(color)
    b.inputs["Base Color"].default_value, b.inputs["Roughness"].default_value, b.inputs["Metallic"].default_value = c, rough, metallic
    if glow:
        b.inputs["Emission Color"].default_value, b.inputs["Emission Strength"].default_value = c, glow
    if knit:                                  # weave: product of two sines on the UV coordinates, plus some noise
        sep, mu, ad, noise, ramp, bump = (n.new(k) for k in ("ShaderNodeSeparateXYZ", "ShaderNodeMath", "ShaderNodeMath", "ShaderNodeTexNoise", "ShaderNodeValToRGB", "ShaderNodeBump"))
        L.new(n.new("ShaderNodeUVMap").outputs[0], sep.inputs[0])
        mu.operation, ad.operation = "MULTIPLY", "MULTIPLY_ADD"
        for k, axis in enumerate("XY"):
            s = n.new("ShaderNodeMath")
            s.operation = "SINE"
            L.new(sep.outputs[axis], s.inputs[0])
            L.new(s.outputs[0], mu.inputs[k])
        noise.inputs["Scale"].default_value = 900
        L.new(mu.outputs[0], ad.inputs[0])
        ad.inputs[1].default_value = 0.35
        L.new(noise.outputs[0], ad.inputs[2])
        e = ramp.color_ramp.elements
        e[0].position, e[1].position = 0.25, 0.8
        e[0].color, e[1].color = [x * 0.5 for x in c[:3]] + [1], [min(1, x * 1.2) for x in c[:3]] + [1]
        L.new(ad.outputs[0], ramp.inputs[0])
        L.new(ramp.outputs[0], b.inputs["Base Color"])
        bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = 0.35, 0.002
        L.new(ad.outputs[0], bump.inputs["Height"])
        L.new(bump.outputs[0], b.inputs["Normal"])
        b.inputs["Sheen Weight"].default_value = 0.3
    return m


MAT = dict(base=material("base", "#26292d", 0.45), disc=material("disc", "#ece9e2", 0.42), light=material("light", "#7fc8ff", 0.4, glow=2.2), fabric=material("fabric", "#8b9097", 0.95, knit=True),
           dome=material("dome", "#747b84", 0.5), dark=material("dark", "#2c3035", 0.55), foot=material("foot", "#1c1e21", 0.8), table=material("table", "#d9d6d0", 0.6),
           gray=material("gray", "#a9b1ba", 0.55), gray2=material("gray2", "#7e8790", 0.55), orange=material("orange", "#ee8a2a", 0.55), orange2=material("orange2", "#f7b86a", 0.55),
           red=material("red", "#d01818", 0.45), foam=material("foam", "#3a3d42", 0.95), pale=material("pale", "#dcd8cf", 0.5), chamber=material("chamber", "#c2c9d1", 0.5),
           speaker=material("speaker", "#50565e", 0.5), cone=material("cone", "#dfe2e6", 0.7), metal=material("metal", "#a7adb4", 0.35, 0.6), blue=material("blue", "#1769d1", 0.4), cable=material("cable", "#b9bec4", 0.6),
           ring=material("ring", "#bfe2ff", 0.4), yellow=material("yellow", "#f2b705", 0.5))
REAL = {"Dome": "dome", "Dome fabric": "fabric", "Mic fabric": "fabric", "Upper ring": "dark", "Lower ring": "dark", "Top disc": "disc", "Light ring": "light", "Button": "disc", "Mic cap": "dome",
        "Left duct": "orange2", "Right duct": "orange2", "DMA45-8 speaker": "speaker", "Speaker cone": "cone", "Base": "base", "Bottom": "base", "Adhesive foot": "foot", "USB-C cable": "foot", "Ribbon cable": "cable"}
root = lambda k: k.split(" (")[0]


def real(k):
    r = root(k)
    return REAL.get(r) or ("metal" if r.startswith("Thread-forming") else "chamber" if " chamber," in r else "foam")


# ---------------------------------------------------------------- fabric: weave coordinates and the sheet still to be pulled
def weave(o, pitch=1.25, center=(0, 0), stitches=420):
    uv = o.data.uv_layers.new(name="weave") if not o.data.uv_layers else o.data.uv_layers[0]
    o.data.uv_layers.active = uv
    p = M.points(o) - np.array([*center, 0])
    prof = np.array(D["profile"])
    s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(prof, axis=0).T))])
    r = np.hypot(p[:, 0], p[:, 1])
    along = s[((r[:, None] - prof[None, :, 0]) ** 2 + (p[:, 2][:, None] - prof[None, :, 1]) ** 2).argmin(1)] if center == (0, 0) else r
    ang = np.arctan2(p[:, 0], p[:, 1])
    for f in o.data.polygons:
        a = ang[list(f.vertices)]
        if np.ptp(a) > math.pi:
            a = np.where(a < 0, a + 2 * math.pi, a)
        for l, aa, v in zip(f.loop_indices, a, f.vertices):
            uv.data[l].uv = (aa * stitches / 2, along[v] / pitch * math.pi)


for k in copies(O, "Dome fabric", "Mic fabric"):
    lo, hi = M.bbox(O[k])
    c = (lo + hi) / 2
    weave(O[k], center=(0, 0) if k == "Dome fabric" else (c[0], c[1]), stitches=420 if k == "Dome fabric" else 72)


def lathe(name, prof, n=240):
    v = [(r * math.sin(2 * math.pi * k / n), r * math.cos(2 * math.pi * k / n), z) for r, z in prof for k in range(n)]
    f = [(i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k) for i in range(len(prof) - 1) for k in range(n)]
    me = bpy.data.meshes.new(name)
    me.from_pydata(v, [], f)
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    smooth(o, 60)
    o.hide_render = True
    return o


upper_ = [p for p in D["profile"] if p[1] > 62]           # from the crest down
a_, b_ = upper_[-4], upper_[-1]
u_ = np.array(b_) - np.array(a_)
u_ /= np.linalg.norm(u_)
sheet, w_ = [tuple(p) for p in upper_], np.array(b_)
for k in range(30):                                       # from here the sheet hangs wide
    a = math.atan2(u_[1], u_[0]) + math.radians(1.0)
    u_ = np.array([math.cos(a), math.sin(a)])
    w_ = w_ + 2 * u_
    sheet.append(tuple(w_))
O["Sheet"] = lathe("Sheet", sheet)
weave(O["Sheet"])
REAL["Sheet"] = "fabric"

# ---------------------------------------------------------------- lights and camera
sc = bpy.context.scene
sc.render.engine = "CYCLES"
sc.cycles.samples = D["samples"]
sc.cycles.use_denoising = True
world = sc.world = bpy.data.worlds.new("m")
world.use_nodes = True
BACKGROUND = world.node_tree.nodes["Background"]


def area(pos, side, power, col):
    l = bpy.data.lights.new("l", "AREA")
    l.size, l.energy, l.color = side, power, col
    o = bpy.data.objects.new("l", l)
    o["pos"] = pos
    bpy.context.collection.objects.link(o)
    return o


STUDIO = [area((-380, 420, 520), 260, 6.2e6, (1, 0.97, 0.93)), area((480, 120, 260), 220, 1.7e6, (0.88, 0.94, 1)), area((0, -480, 420), 300, 2.6e6, (1, 1, 1))]
SUNS = []
for k in range(2):
    l = bpy.data.lights.new("s", "SUN")
    l.energy, l.angle = (1.75, 0.45)[k], 0.25
    o = bpy.data.objects.new("s", l)
    bpy.context.collection.objects.link(o)
    SUNS.append(o)
bpy.ops.mesh.primitive_plane_add(size=60000, location=(0, 0, -2.6))
TABLE = bpy.context.object
TABLE.data.materials.append(MAT["table"])
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
cam.data.clip_end = 20000
bpy.context.collection.objects.link(cam)
sc.camera = cam
SCENE, LABELS, DATA = [], [], {}


DRAWING = {"light": "ring", "disc": "pale"}          # no lit light in the drawings


def put(names, mat=None, F=I, d=(0, 0, 0), turn=0.0):
    """Copies the parts into the scene, moved by d (in the assembled position) and then turned by F."""
    out = []
    for k in [names] if isinstance(names, str) else names:
        c = O[k].copy()
        c.data = O[k].data.copy()
        bpy.context.collection.objects.link(c)
        c.hide_render = False
        if mat or not root(k).endswith(" board"):
            m = MAT[mat or real(k)]
            c.data.materials.clear()
            c.data.materials.append(m)
            for p in c.data.polygons:
                p.material_index = 0
        c.matrix_world = F @ Matrix.Translation(d) @ Matrix.Rotation(math.radians(-turn), 4, "Z")
        SCENE.append(c)
        out.append(c)
    return out


def label(text, p, F=I):
    """Label with a leader line to point p."""
    LABELS.append((text, F @ Vector(p)))


def arrow(p, v, F=I, r=1.6):
    """Straight blue arrow from p, of length v."""
    p, v = Vector(p), Vector(v)
    n = v.normalized()
    for o in (M.cylinder(p, n, r, v.length - 5 * r), cone(p + n * (v.length - 5 * r), n, 2.6 * r, 5 * r)):
        o.data.materials.append(MAT["blue"])
        o.matrix_world = F @ o.matrix_world
        SCENE.append(o)


def cone(p, n, r, h):
    bpy.ops.mesh.primitive_cone_add(radius1=r, depth=h, vertices=48, location=p + n * h / 2)
    o = bpy.context.object
    o.rotation_euler = n.to_track_quat("Z", "Y").to_euler()
    bpy.context.view_layer.update()
    return o


def round_arrow(r, z, start, a, F=I, s=1.8):
    """Arc arrow around the axis, from one azimuth to the other."""
    P = lambda g: Vector((r * math.sin(math.radians(g)), r * math.cos(math.radians(g)), z))
    n = 24
    for i in range(n):
        p, w = P(start + (a - start) * i / n), P(start + (a - start) * (i + 1.05) / n)
        o = M.cylinder(p, w - p, s, (w - p).length)
        o.data.materials.append(MAT["blue"])
        o.matrix_world = F @ o.matrix_world
        SCENE.append(o)
    t = (P(a) - P(a - (a - start) * .02)).normalized()
    o = cone(P(a), t, 2.8 * s, 6 * s)
    o.data.materials.append(MAT["blue"])
    o.matrix_world = F @ o.matrix_world
    SCENE.append(o)


def clear():
    for o in SCENE:
        bpy.data.objects.remove(o)
    SCENE.clear()
    LABELS.clear()


def orient(o, vd):
    o.rotation_euler = (-vd).to_track_quat("-Z", "Y").to_euler()


def heading(az, alt):
    a, e = math.radians(az), math.radians(alt)
    return Vector((math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)))


def render(name):
    sc.render.filepath = os.path.join(OUTPUT, name + ".png")
    bpy.ops.render.render(write_still=True)
    bpy.context.view_layer.update()
    W, H = sc.render.resolution_x, sc.render.resolution_y
    DATA[name] = [[t, round(v[0] * W), round((1 - v[1]) * H)] for t, v in ((t, world_to_camera_view(sc, cam, p)) for t, p in LABELS)]
    print("|" + name, flush=True)
    clear()


def photo(name, az, alt, dist, target, lens=82, dim=(1500, 1050), table=True):
    """Realistic view, with table and studio lights."""
    sc.render.film_transparent = False
    sc.view_settings.view_transform, sc.view_settings.look = "AgX", "AgX - Medium High Contrast"
    BACKGROUND.inputs[0].default_value, BACKGROUND.inputs[1].default_value = (0.9, 0.93, 1, 1), 0.55
    TABLE.hide_render = not table
    v = heading(az, alt)
    for l in STUDIO:
        l.hide_render = False
        l.location = Vector(l["pos"]) * (1 if alt > 0 else -1) if alt <= 0 else l["pos"]
        if alt <= 0:
            l.location.x *= -1
            l.location.y *= -1
        orient(l, Vector(l.location) - Vector((0, 0, 40 if alt > 0 else 0)))
    for s in SUNS:
        s.hide_render = True
    cam.location = Vector(target) + v * dist
    orient(cam, v)
    cam.data.type, cam.data.lens = "PERSP", lens
    sc.render.resolution_x, sc.render.resolution_y = dim
    render(name)


def drawing(name, az, alt, wide=1600, target=None, ortho=None, dim=None, margin=1.04, sideways=0.0, dim2=None):
    """Drawing on a white background; without target it frames everything there is by itself. sideways = room for the texts, in parts of the width."""
    sc.render.film_transparent = True
    for o in SCENE:
        for i, m in enumerate(o.data.materials):
            if m and m.name in DRAWING:
                o.data.materials[i] = MAT[DRAWING[m.name]]
    sc.view_settings.view_transform, sc.view_settings.look = "Standard", "None"
    BACKGROUND.inputs[0].default_value, BACKGROUND.inputs[1].default_value = (1, 1, 1, 1), 0.42
    TABLE.hide_render = True
    for l in STUDIO:
        l.hide_render = True
    v = heading(az, alt)
    side = v.cross(Vector((0, 0, 1))).normalized()
    up = side.cross(v)
    for s, (a, b) in zip(SUNS, ((-.55, .75), (.8, .25))):
        s.hide_render = False
        orient(s, (v + side * a + up * b).normalized())
    bpy.context.view_layer.update()
    orient(cam, v)
    cam.data.type = "ORTHO"
    if target is None:
        R = np.array((-v).to_track_quat("-Z", "Y").to_matrix())
        p = np.concatenate([M.points(o) for o in SCENE]) @ R
        lo, hi = p.min(0), p.max(0)
        target = Vector(R @ ((lo + hi) / 2))
        dx, dy = (hi - lo)[:2] * margin
        dx *= 1 + sideways
        if dim2:                              # fixed format: the short side is widened
            dx, dy = max(dx, dy * dim2[0] / dim2[1]), max(dy, dx * dim2[1] / dim2[0])
        dim, ortho = dim2 or (wide, round(wide * dy / dx)), max(dx, dy)
    cam.location = Vector(target) + v * 1500
    cam.data.ortho_scale = ortho
    sc.render.resolution_x, sc.render.resolution_y = dim
    render(name)


def wanted(n):
    return not ONLY or any(n.startswith(s) or s.startswith(n) for s in ONLY)


# ---------------------------------------------------------------- cuts
def cutaway(names, az, shift=0.0, colors=None):
    """Puts in the scene the portion of the parts behind the vertical plane at azimuth az; the cut faces are lighter."""
    a = math.radians(az)
    n = Vector((math.cos(a), -math.sin(a), 0))
    bpy.ops.mesh.primitive_cube_add(size=1, location=n * (200 + shift) + Vector((0, 0, 50)))
    cube = bpy.context.object
    cube.scale, cube.rotation_euler = (400, 400, 400), (0, 0, -a)
    bpy.context.view_layer.update()
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    for k in names:
        d = M.points(O[k]) @ np.array(n) - shift
        if d.min() >= 0:
            continue
        if d.max() <= 0 or root(k).endswith(" board"):       # the real boards have many shells: the full cut is not needed
            if root(k).endswith(" board"):
                import bmesh
                c = put(k)[0]
                b = bmesh.new()
                b.from_mesh(c.data)
                bmesh.ops.bisect_plane(b, geom=b.verts[:] + b.edges[:] + b.faces[:], plane_co=n * shift, plane_no=n, clear_outer=True)
                b.to_mesh(c.data)
                b.free()
            else:
                put(k, (colors or {}).get(root(k)))
            continue
        r = M.boolean(O[k], cube, "DIFFERENCE", "t_" + k)
        m = MAT[(colors or {}).get(root(k)) or real(k)]
        light = bpy.data.materials.new("cut")
        light.use_nodes = True
        b, col = light.node_tree.nodes["Principled BSDF"], m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value
        b.inputs["Base Color"].default_value = [min(1, x * 1.15 + .035) for x in col[:3]] + [1]
        b.inputs["Roughness"].default_value = 0.8
        r.data.materials.clear()
        r.data.materials.append(m)
        r.data.materials.append(light)
        r.hide_render = False
        for p in r.data.polygons:
            f = abs(p.normal.dot(n)) > 0.999 and abs(p.center.dot(n) - shift) < 0.02
            p.material_index, p.use_smooth = int(f), p.use_smooth and not f
        SCENE.append(r)
    bpy.data.objects.remove(cube)


exec(compile(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "scene_list.py"), encoding="utf-8").read(), "scene_list.py", "exec"))
json.dump(DATA, open(os.path.join(OUTPUT, "labels.json"), "w"), ensure_ascii=False)
sys.stdout.flush()
os._exit(0)
