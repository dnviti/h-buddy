"""Scene Blender dell'insieme; si lancia con immagini.py. Colori dei disegni: grigio = gia' montato, arancione = pezzo del passo, rosso = viti e stoffa stretta, blu = verso del movimento."""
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
from scena_base import carica_insieme, copie, liscia  # noqa: E402

ARG = sys.argv[sys.argv.index("--") + 1:]
D = json.load(open(ARG[0]))
USCITA, SOLO = D["uscita"], D["solo"]
O = carica_insieme(D["obj"], set(D["nomi"]))
for o in O.values():
    liscia(o)
    o.hide_render = True
q = math.sqrt(.5)
I, GIU = Matrix.Identity(4), Matrix.Rotation(math.pi, 4, "Y")      # GIU: scatola capovolta, il davanti resta davanti


# ---------------------------------------------------------------- materiali
def lineare(c):
    return [(int(c[i:i + 2], 16) / 255) ** 2.2 for i in (1, 3, 5)] + [1]


def materiale(nome, colore, ruv=0.5, metallo=0.0, luce=0.0, maglia=False):
    m = bpy.data.materials.new(nome)
    m.use_nodes = True
    n, L = m.node_tree.nodes, m.node_tree.links
    b, c = n["Principled BSDF"], lineare(colore)
    b.inputs["Base Color"].default_value, b.inputs["Roughness"].default_value, b.inputs["Metallic"].default_value = c, ruv, metallo
    if luce:
        b.inputs["Emission Color"].default_value, b.inputs["Emission Strength"].default_value = c, luce
    if maglia:                                  # trama: prodotto di due seni sulle coordinate UV, piu' un po' di rumore
        sep, mu, ad, ru, rampa, bu = (n.new(k) for k in ("ShaderNodeSeparateXYZ", "ShaderNodeMath", "ShaderNodeMath", "ShaderNodeTexNoise", "ShaderNodeValToRGB", "ShaderNodeBump"))
        L.new(n.new("ShaderNodeUVMap").outputs[0], sep.inputs[0])
        mu.operation, ad.operation = "MULTIPLY", "MULTIPLY_ADD"
        for k, asse in enumerate("XY"):
            s = n.new("ShaderNodeMath")
            s.operation = "SINE"
            L.new(sep.outputs[asse], s.inputs[0])
            L.new(s.outputs[0], mu.inputs[k])
        ru.inputs["Scale"].default_value = 900
        L.new(mu.outputs[0], ad.inputs[0])
        ad.inputs[1].default_value = 0.35
        L.new(ru.outputs[0], ad.inputs[2])
        e = rampa.color_ramp.elements
        e[0].position, e[1].position = 0.25, 0.8
        e[0].color, e[1].color = [x * 0.5 for x in c[:3]] + [1], [min(1, x * 1.2) for x in c[:3]] + [1]
        L.new(ad.outputs[0], rampa.inputs[0])
        L.new(rampa.outputs[0], b.inputs["Base Color"])
        bu.inputs["Strength"].default_value, bu.inputs["Distance"].default_value = 0.35, 0.002
        L.new(ad.outputs[0], bu.inputs["Height"])
        L.new(bu.outputs[0], b.inputs["Normal"])
        b.inputs["Sheen Weight"].default_value = 0.3
    return m


MAT = dict(base=materiale("base", "#26292d", 0.45), disco=materiale("disco", "#ece9e2", 0.42), luce=materiale("luce", "#7fc8ff", 0.4, luce=2.2), stoffa=materiale("stoffa", "#8b9097", 0.95, maglia=True),
           cupola=materiale("cupola", "#747b84", 0.5), scuro=materiale("scuro", "#2c3035", 0.55), piede=materiale("piede", "#1c1e21", 0.8), tavolo=materiale("tavolo", "#d9d6d0", 0.6),
           grigio=materiale("grigio", "#a9b1ba", 0.55), grigio2=materiale("grigio2", "#7e8790", 0.55), arancio=materiale("arancio", "#ee8a2a", 0.55), arancio2=materiale("arancio2", "#f7b86a", 0.55),
           rosso=materiale("rosso", "#d01818", 0.45), schiuma=materiale("schiuma", "#3a3d42", 0.95), chiaro=materiale("chiaro", "#dcd8cf", 0.5), camera=materiale("camera", "#c2c9d1", 0.5),
           cassa=materiale("cassa", "#50565e", 0.5), membrana=materiale("membrana", "#dfe2e6", 0.7), metallo=materiale("metallo", "#a7adb4", 0.35, 0.6), blu=materiale("blu", "#1769d1", 0.4), cavo=materiale("cavo", "#b9bec4", 0.6),
           anello=materiale("anello", "#bfe2ff", 0.4), giallo=materiale("giallo", "#f2b705", 0.5))
VERO = {"Cupola": "cupola", "Stoffa cupola": "stoffa", "Stoffa microfono": "stoffa", "Anello alto": "scuro", "Anello basso": "scuro", "Disco": "disco", "Anello luce": "luce", "Tasto": "disco", "Cappuccio microfono": "cupola",
        "Condotto sinistro": "arancio2", "Condotto destro": "arancio2", "Cassa DMA45-8": "cassa", "Membrana cassa": "membrana", "Base": "base", "Fondo": "base", "Piedino adesivo": "piede", "Cavo USB-C": "piede", "Cavo piatto": "cavo"}
radice = lambda k: k.split(" (")[0]


def vero(k):
    r = radice(k)
    return VERO.get(r) or ("metallo" if r.startswith("Vite") else "camera" if r.startswith("Camera") else "schiuma")


# ---------------------------------------------------------------- stoffa: coordinate della trama e telo ancora da tirare
def trama(o, passo=1.25, centro=(0, 0), maglie=420):
    uv = o.data.uv_layers.new(name="trama") if not o.data.uv_layers else o.data.uv_layers[0]
    o.data.uv_layers.active = uv
    p = M.punti(o) - np.array([*centro, 0])
    prof = np.array(D["profilo"])
    s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(prof, axis=0).T))])
    r = np.hypot(p[:, 0], p[:, 1])
    lungo = s[((r[:, None] - prof[None, :, 0]) ** 2 + (p[:, 2][:, None] - prof[None, :, 1]) ** 2).argmin(1)] if centro == (0, 0) else r
    ang = np.arctan2(p[:, 0], p[:, 1])
    for f in o.data.polygons:
        a = ang[list(f.vertices)]
        if np.ptp(a) > math.pi:
            a = np.where(a < 0, a + 2 * math.pi, a)
        for l, aa, v in zip(f.loop_indices, a, f.vertices):
            uv.data[l].uv = (aa * maglie / 2, lungo[v] / passo * math.pi)


for k in copie(O, "Stoffa cupola", "Stoffa microfono"):
    lo, hi = M.scatola(O[k])
    c = (lo + hi) / 2
    trama(O[k], centro=(0, 0) if k == "Stoffa cupola" else (c[0], c[1]), maglie=420 if k == "Stoffa cupola" else 72)


def tornito(nome, prof, n=240):
    v = [(r * math.sin(2 * math.pi * k / n), r * math.cos(2 * math.pi * k / n), z) for r, z in prof for k in range(n)]
    f = [(i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k) for i in range(len(prof) - 1) for k in range(n)]
    me = bpy.data.meshes.new(nome)
    me.from_pydata(v, [], f)
    o = bpy.data.objects.new(nome, me)
    bpy.context.collection.objects.link(o)
    liscia(o, 60)
    o.hide_render = True
    return o


alto_ = [p for p in D["profilo"] if p[1] > 62]            # dalla cresta in giu'
a_, b_ = alto_[-4], alto_[-1]
u_ = np.array(b_) - np.array(a_)
u_ /= np.linalg.norm(u_)
telo, w_ = [tuple(p) for p in alto_], np.array(b_)
for k in range(30):                                       # da qui il telo cade largo
    a = math.atan2(u_[1], u_[0]) + math.radians(1.0)
    u_ = np.array([math.cos(a), math.sin(a)])
    w_ = w_ + 2 * u_
    telo.append(tuple(w_))
O["Telo"] = tornito("Telo", telo)
trama(O["Telo"])
VERO["Telo"] = "stoffa"

# ---------------------------------------------------------------- luci e camera
sc = bpy.context.scene
sc.render.engine = "CYCLES"
sc.cycles.samples = D["campioni"]
sc.cycles.use_denoising = True
mondo = sc.world = bpy.data.worlds.new("m")
mondo.use_nodes = True
FONDO = mondo.node_tree.nodes["Background"]


def area(pos, lato, forza, col):
    l = bpy.data.lights.new("l", "AREA")
    l.size, l.energy, l.color = lato, forza, col
    o = bpy.data.objects.new("l", l)
    o["pos"] = pos
    bpy.context.collection.objects.link(o)
    return o


STUDIO = [area((-380, 420, 520), 260, 6.2e6, (1, 0.97, 0.93)), area((480, 120, 260), 220, 1.7e6, (0.88, 0.94, 1)), area((0, -480, 420), 300, 2.6e6, (1, 1, 1))]
SOLI = []
for k in range(2):
    l = bpy.data.lights.new("s", "SUN")
    l.energy, l.angle = (1.75, 0.45)[k], 0.25
    o = bpy.data.objects.new("s", l)
    bpy.context.collection.objects.link(o)
    SOLI.append(o)
bpy.ops.mesh.primitive_plane_add(size=60000, location=(0, 0, -2.6))
TAVOLO = bpy.context.object
TAVOLO.data.materials.append(MAT["tavolo"])
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
cam.data.clip_end = 20000
bpy.context.collection.objects.link(cam)
sc.camera = cam
SCENA, VOCI, DATI = [], [], {}


DISEGNO = {"luce": "anello", "disco": "chiaro"}          # nei disegni niente luce accesa


def metti(nomi, mat=None, F=I, d=(0, 0, 0), giro=0.0):
    """Copia i pezzi in scena, spostati di d (nella posizione montata) e poi girati da F."""
    out = []
    for k in [nomi] if isinstance(nomi, str) else nomi:
        c = O[k].copy()
        c.data = O[k].data.copy()
        bpy.context.collection.objects.link(c)
        c.hide_render = False
        if mat or not radice(k).startswith("Scheda"):
            m = MAT[mat or vero(k)]
            c.data.materials.clear()
            c.data.materials.append(m)
            for p in c.data.polygons:
                p.material_index = 0
        c.matrix_world = F @ Matrix.Translation(d) @ Matrix.Rotation(math.radians(-giro), 4, "Z")
        SCENA.append(c)
        out.append(c)
    return out


def voce(testo, p, F=I):
    """Etichetta con lineetta verso il punto p."""
    VOCI.append((testo, F @ Vector(p)))


def freccia(p, v, F=I, r=1.6):
    """Freccia dritta blu da p, lunga v."""
    p, v = Vector(p), Vector(v)
    n = v.normalized()
    for o in (M.cilindro(p, n, r, v.length - 5 * r), cono(p + n * (v.length - 5 * r), n, 2.6 * r, 5 * r)):
        o.data.materials.append(MAT["blu"])
        o.matrix_world = F @ o.matrix_world
        SCENA.append(o)


def cono(p, n, r, h):
    bpy.ops.mesh.primitive_cone_add(radius1=r, depth=h, vertices=48, location=p + n * h / 2)
    o = bpy.context.object
    o.rotation_euler = n.to_track_quat("Z", "Y").to_euler()
    bpy.context.view_layer.update()
    return o


def freccia_tonda(r, z, da, a, F=I, s=1.8):
    """Freccia ad arco attorno all'asse, da un azimut all'altro."""
    P = lambda g: Vector((r * math.sin(math.radians(g)), r * math.cos(math.radians(g)), z))
    n = 24
    for i in range(n):
        p, w = P(da + (a - da) * i / n), P(da + (a - da) * (i + 1.05) / n)
        o = M.cilindro(p, w - p, s, (w - p).length)
        o.data.materials.append(MAT["blu"])
        o.matrix_world = F @ o.matrix_world
        SCENA.append(o)
    t = (P(a) - P(a - (a - da) * .02)).normalized()
    o = cono(P(a), t, 2.8 * s, 6 * s)
    o.data.materials.append(MAT["blu"])
    o.matrix_world = F @ o.matrix_world
    SCENA.append(o)


def pulisci():
    for o in SCENA:
        bpy.data.objects.remove(o)
    SCENA.clear()
    VOCI.clear()


def orienta(o, vd):
    o.rotation_euler = (-vd).to_track_quat("-Z", "Y").to_euler()


def verso(az, alt):
    a, e = math.radians(az), math.radians(alt)
    return Vector((math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)))


def rendi(nome):
    sc.render.filepath = os.path.join(USCITA, nome + ".png")
    bpy.ops.render.render(write_still=True)
    bpy.context.view_layer.update()
    W, H = sc.render.resolution_x, sc.render.resolution_y
    DATI[nome] = [[t, round(v[0] * W), round((1 - v[1]) * H)] for t, v in ((t, world_to_camera_view(sc, cam, p)) for t, p in VOCI)]
    print("|" + nome, flush=True)
    pulisci()


def foto(nome, az, alt, dist, mira, lente=82, dim=(1500, 1050), tavolo=True):
    """Vista realistica, con tavolo e luci da studio."""
    sc.render.film_transparent = False
    sc.view_settings.view_transform, sc.view_settings.look = "AgX", "AgX - Medium High Contrast"
    FONDO.inputs[0].default_value, FONDO.inputs[1].default_value = (0.9, 0.93, 1, 1), 0.55
    TAVOLO.hide_render = not tavolo
    v = verso(az, alt)
    for l in STUDIO:
        l.hide_render = False
        l.location = Vector(l["pos"]) * (1 if alt > 0 else -1) if alt <= 0 else l["pos"]
        if alt <= 0:
            l.location.x *= -1
            l.location.y *= -1
        orienta(l, Vector(l.location) - Vector((0, 0, 40 if alt > 0 else 0)))
    for s in SOLI:
        s.hide_render = True
    cam.location = Vector(mira) + v * dist
    orienta(cam, v)
    cam.data.type, cam.data.lens = "PERSP", lente
    sc.render.resolution_x, sc.render.resolution_y = dim
    rendi(nome)


def disegno(nome, az, alt, larga=1600, mira=None, orto=None, dim=None, margine=1.04, laterale=0.0, dim2=None):
    """Disegno su fondo bianco; senza mira inquadra da solo tutto quello che c'e'. laterale = spazio per le scritte, in parti della larghezza."""
    sc.render.film_transparent = True
    for o in SCENA:
        for i, m in enumerate(o.data.materials):
            if m and m.name in DISEGNO:
                o.data.materials[i] = MAT[DISEGNO[m.name]]
    sc.view_settings.view_transform, sc.view_settings.look = "Standard", "None"
    FONDO.inputs[0].default_value, FONDO.inputs[1].default_value = (1, 1, 1, 1), 0.42
    TAVOLO.hide_render = True
    for l in STUDIO:
        l.hide_render = True
    v = verso(az, alt)
    lato = v.cross(Vector((0, 0, 1))).normalized()
    su = lato.cross(v)
    for s, (a, b) in zip(SOLI, ((-.55, .75), (.8, .25))):
        s.hide_render = False
        orienta(s, (v + lato * a + su * b).normalized())
    bpy.context.view_layer.update()
    orienta(cam, v)
    cam.data.type = "ORTHO"
    if mira is None:
        R = np.array((-v).to_track_quat("-Z", "Y").to_matrix())
        p = np.concatenate([M.punti(o) for o in SCENA]) @ R
        lo, hi = p.min(0), p.max(0)
        mira = Vector(R @ ((lo + hi) / 2))
        dx, dy = (hi - lo)[:2] * margine
        dx *= 1 + laterale
        if dim2:                              # formato fisso: si allarga il lato corto
            dx, dy = max(dx, dy * dim2[0] / dim2[1]), max(dy, dx * dim2[1] / dim2[0])
        dim, orto = dim2 or (larga, round(larga * dy / dx)), max(dx, dy)
    cam.location = Vector(mira) + v * 1500
    cam.data.ortho_scale = orto
    sc.render.resolution_x, sc.render.resolution_y = dim
    rendi(nome)


def vuole(n):
    return not SOLO or any(n.startswith(s) or s.startswith(n) for s in SOLO)


# ---------------------------------------------------------------- tagli
def sezione(nomi, az, spost=0.0, colori=None):
    """Mette in scena la parte dei pezzi dietro al piano verticale di azimut az; le facce tagliate sono piu' chiare."""
    a = math.radians(az)
    n = Vector((math.cos(a), -math.sin(a), 0))
    bpy.ops.mesh.primitive_cube_add(size=1, location=n * (200 + spost) + Vector((0, 0, 50)))
    cubo = bpy.context.object
    cubo.scale, cubo.rotation_euler = (400, 400, 400), (0, 0, -a)
    bpy.context.view_layer.update()
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    for k in nomi:
        d = M.punti(O[k]) @ np.array(n) - spost
        if d.min() >= 0:
            continue
        if d.max() <= 0 or radice(k).startswith("Scheda"):       # le schede vere hanno tanti gusci: il taglio pieno non serve
            if radice(k).startswith("Scheda"):
                import bmesh
                c = metti(k)[0]
                b = bmesh.new()
                b.from_mesh(c.data)
                bmesh.ops.bisect_plane(b, geom=b.verts[:] + b.edges[:] + b.faces[:], plane_co=n * spost, plane_no=n, clear_outer=True)
                b.to_mesh(c.data)
                b.free()
            else:
                metti(k, (colori or {}).get(radice(k)))
            continue
        r = M.booleana(O[k], cubo, "DIFFERENCE", "t_" + k)
        m = MAT[(colori or {}).get(radice(k)) or vero(k)]
        chiaro = bpy.data.materials.new("taglio")
        chiaro.use_nodes = True
        b, col = chiaro.node_tree.nodes["Principled BSDF"], m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value
        b.inputs["Base Color"].default_value = [min(1, x * 1.15 + .035) for x in col[:3]] + [1]
        b.inputs["Roughness"].default_value = 0.8
        r.data.materials.clear()
        r.data.materials.append(m)
        r.data.materials.append(chiaro)
        r.hide_render = False
        for p in r.data.polygons:
            f = abs(p.normal.dot(n)) > 0.999 and abs(p.center.dot(n) - spost) < 0.02
            p.material_index, p.use_smooth = int(f), p.use_smooth and not f
        SCENA.append(r)
    bpy.data.objects.remove(cubo)


exec(compile(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "scene_elenco.py"), encoding="utf-8").read(), "scene_elenco.py", "exec"))
json.dump(DATI, open(os.path.join(USCITA, "voci.json"), "w"), ensure_ascii=False)
sys.stdout.flush()
os._exit(0)
