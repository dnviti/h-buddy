"""Disegni e file per chi guarda o monta: schema PDF, viste 3D, Gerber resi, STEP, quote per la scatola."""
import json
import os

import pcbnew

import comuni as c

DIS = os.path.join(c.QUI, "disegni")


def _resa(pcb, nome, *extra):
    c.esegui("kicad-cli", "pcb", "render", "--output", os.path.join(DIS, nome), "--width", "1800", "--height", "1500", "--quality", "high",
             "--background", "opaque", *extra, pcb)


def _svg_in_png(svg, png, lato):
    import cairo
    import gi
    gi.require_version("Rsvg", "2.0")
    from gi.repository import Rsvg
    h = Rsvg.Handle.new_from_file(svg)
    _, w, a = h.get_intrinsic_size_in_pixels()
    k = lato / max(w, a)
    f = cairo.ImageSurface(cairo.FORMAT_RGB24, round(w * k), round(a * k))
    x = cairo.Context(f)
    x.set_source_rgb(1, 1, 1); x.paint()
    v = Rsvg.Rectangle()
    v.x, v.y, v.width, v.height = 0, 0, w * k, a * k
    h.render_document(x, v)
    f.write_to_png(png)


def gerber_resi(m):
    """Disegna i Gerber già esportati, non la scheda: è quello che vedrà il produttore. Serve la libreria gerbonara (GERBONARA=python che la ha)."""
    g = os.path.join(c.QUI, "produzione", m.NOME, "gerber.zip")
    py = os.environ.get("GERBONARA")
    if not py:
        print("  Gerber resi non rifatti: manca GERBONARA")
        return
    prog = """
import math, sys
from gerbonara import LayerStack
from gerbonara.utils import MM
s = LayerStack.open(sys.argv[1])

def tratto(e):
    e = e.as_primitive(MM)
    if not hasattr(e, "cx"):
        return [(e.x1, e.y1), (e.x2, e.y2)]
    a, b, r = math.atan2(e.y1 - e.cy, e.x1 - e.cx), math.atan2(e.y2 - e.cy, e.x2 - e.cx), math.hypot(e.x1 - e.cx, e.y1 - e.cy)
    g = (b - a + math.pi) % (2 * math.pi) - math.pi
    return [(e.x1, e.y1)] + [(e.cx + r * math.cos(a + g * k / 40), e.cy + r * math.sin(a + g * k / 40)) for k in range(1, 40)] + [(e.x2, e.y2)]

def contorno(tol=0.01, unit=None):      # quella della libreria perde l'ultimo arco di un cerchio
    resto, d = [tratto(o) for o in s.outline.instance.objects], []
    while resto:
        p = resto.pop()
        while math.dist(p[0], p[-1]) > tol:
            k = min(range(len(resto)), key=lambda k: min(math.dist(p[-1], resto[k][0]), math.dist(p[-1], resto[k][-1])))
            q = resto.pop(k)
            q = q if math.dist(p[-1], q[0]) < math.dist(p[-1], q[-1]) else q[::-1]
            if math.dist(p[-1], q[0]) > tol:
                raise SystemExit("contorno aperto nei Gerber")
            p += q[1:]
        d.append("M " + " L ".join(f"{x:.4f} {y:.4f}" for x, y in p) + " Z")
    return " ".join(d)

s.outline_svg_d = contorno
for f, n in (("top", "sopra"), ("bottom", "sotto")):
    open(f"{sys.argv[2]}_gerber_{n}.svg", "w").write(str(s.to_pretty_svg(side=f)))
"""
    r = os.path.join(DIS, m.NOME)
    c.esegui(py, "-c", prog, g, r)
    for n in ("sopra", "sotto"):
        _svg_in_png(f"{r}_gerber_{n}.svg", f"{r}_gerber_{n}.png", 1800)
        os.remove(f"{r}_gerber_{n}.svg")


def quote(m, pcb):
    """Posizioni e altezze di tutto, per chi disegna la scatola. Coordinate del progettista."""
    b = pcbnew.LoadBoard(pcb)
    s = {"scheda": m.NOME, "spessore": 1.6, "nota": m.__doc__.strip().splitlines()[0]}
    if m.NOME == "principale":
        ox, oy = 100, 120
        s |= {"contorno": [m.W, m.H], "raggio_angoli": 3.5, "fori": {"diametro": 2.7, "centri": m.FORI}, "usb_c": {"x": m.USB_X, "sporgenza": m.SPORGENZA, "z_centro": 1.63},
              "antenna": [-6.0, 11.2, 0.0, 29.2]}
    else:
        ox, oy = 100, 100
        s |= {"diametro": 2 * m.RAGGIO, "fori": {"diametro": 2.2, "raggio": m.R_VITI, "gradi": m.VITI}, "foro_del_suono_diametro": 0.75,
              "microfoni_visti_da_sopra": {f"M{r[-1]}": [round(-m.pol(m.R_MIC, a)[0], 2) + 0.0, m.pol(m.R_MIC, a)[1]] for r, a in m.AZ_MIC.items()},
              "luci": {"raggio": m.R_LUCI, "quante": m.N_LUCI, "finestra": [3.4, 3.0]}, "tasto": {"centro": [0, 0], "altezza_sopra_la_scheda": 4.3},
              "verso": "x di questo file = x vista dal lato componenti (sotto): cambia segno per chi guarda da sopra"}
    s["componenti"] = []
    for p in m.POSE:
        if p.pezzo.classe == "Meccanico":
            continue
        f = b.FindFootprintByReference(p.ref)
        r = [g.GetBoundingBox() for g in f.GraphicalItems() if g.GetLayer() in (pcbnew.F_Fab, pcbnew.B_Fab) and not isinstance(g, pcbnew.PCB_TEXT)]
        q = [min(x.GetLeft() for x in r), max(x.GetBottom() for x in r), max(x.GetRight() for x in r), min(x.GetTop() for x in r)]
        s["componenti"].append({"sigla": p.ref, "pezzo": p.pezzo.mpn, "faccia": "opposta" if p.retro else "componenti", "altezza": p.pezzo.alt,
                                "ingombro": [round(pcbnew.ToMM(q[0]) - ox, 2), round(oy - pcbnew.ToMM(q[1]), 2), round(pcbnew.ToMM(q[2]) - ox, 2), round(oy - pcbnew.ToMM(q[3]), 2)]})
    json.dump(s, open(os.path.join(c.QUI, "meccanica", f"{m.NOME}.json"), "w"), indent=1, ensure_ascii=False)


def disegni(m, sch, pcb):
    os.makedirs(DIS, exist_ok=True)
    os.makedirs(os.path.join(c.QUI, "meccanica"), exist_ok=True)
    c.esegui("kicad-cli", "sch", "export", "pdf", "--output", os.path.join(DIS, f"{m.NOME}_schema.pdf"), sch)
    c.esegui("pdftoppm", "-png", "-r", "110", "-singlefile", os.path.join(DIS, f"{m.NOME}_schema.pdf"), os.path.join(DIS, f"{m.NOME}_schema"))
    c.esegui("kicad-cli", "pcb", "export", "pdf", "--mode-single", "--layers", "F.Fab,Edge.Cuts", "--ev", "--black-and-white", "--scale", "2.6",
             "--output", os.path.join(DIS, f"{m.NOME}_montaggio.pdf"), pcb)
    _resa(pcb, f"{m.NOME}_3d_sopra.png", "--side", "top")
    _resa(pcb, f"{m.NOME}_3d_sotto.png", "--side", "bottom")
    _resa(pcb, f"{m.NOME}_3d.png", "--perspective", "--rotate", "-38,0,25")
    gerber_resi(m)
    c.esegui("kicad-cli", "pcb", "export", "step", "--force", "--subst-models", "--drill-origin", "--output", os.path.join(c.QUI, "meccanica", f"{m.NOME}.step"), pcb)
    quote(m, pcb)
    print(f"  {m.NOME}: schema, viste 3D, Gerber resi, STEP e quote")
