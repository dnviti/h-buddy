"""Drawings and files for whoever views or assembles: schematic PDF, 3D views, rendered Gerbers, STEP, dimensions for the case."""
import json
import os

import pcbnew

import common as c

DRAWINGS = os.path.join(c.HERE, "drawings")


def _render(pcb, name, *extra):
    c.execute("kicad-cli", "pcb", "render", "--output", os.path.join(DRAWINGS, name), "--width", "1800", "--height", "1500", "--quality", "high",
             "--background", "opaque", *extra, pcb)


def _svg_to_png(svg, png, size):
    import cairo
    import gi
    gi.require_version("Rsvg", "2.0")
    from gi.repository import Rsvg
    h = Rsvg.Handle.new_from_file(svg)
    _, w, a = h.get_intrinsic_size_in_pixels()
    k = size / max(w, a)
    f = cairo.ImageSurface(cairo.FORMAT_RGB24, round(w * k), round(a * k))
    x = cairo.Context(f)
    x.set_source_rgb(1, 1, 1); x.paint()
    v = Rsvg.Rectangle()
    v.x, v.y, v.width, v.height = 0, 0, w * k, a * k
    h.render_document(x, v)
    f.write_to_png(png)


def rendered_gerbers(m):
    """Draws the Gerbers already exported, not the board: that is what the manufacturer will see. Needs the gerbonara library (GERBONARA=a python that has it)."""
    g = os.path.join(c.HERE, "production", m.NAME, "gerber.zip")
    py = os.environ.get("GERBONARA")
    if not py:
        print("  rendered Gerbers not redone: GERBONARA is missing")
        return
    prog = """
import math, sys
from gerbonara import LayerStack
from gerbonara.utils import MM
s = LayerStack.open(sys.argv[1])

def segment(e):
    e = e.as_primitive(MM)
    if not hasattr(e, "cx"):
        return [(e.x1, e.y1), (e.x2, e.y2)]
    a, b, r = math.atan2(e.y1 - e.cy, e.x1 - e.cx), math.atan2(e.y2 - e.cy, e.x2 - e.cx), math.hypot(e.x1 - e.cx, e.y1 - e.cy)
    g = (b - a + math.pi) % (2 * math.pi) - math.pi
    return [(e.x1, e.y1)] + [(e.cx + r * math.cos(a + g * k / 40), e.cy + r * math.sin(a + g * k / 40)) for k in range(1, 40)] + [(e.x2, e.y2)]

def outline(tol=0.01, unit=None):      # the one in the library loses the last arc of a circle
    rest, d = [segment(o) for o in s.outline.instance.objects], []
    while rest:
        p = rest.pop()
        while math.dist(p[0], p[-1]) > tol:
            k = min(range(len(rest)), key=lambda k: min(math.dist(p[-1], rest[k][0]), math.dist(p[-1], rest[k][-1])))
            q = rest.pop(k)
            q = q if math.dist(p[-1], q[0]) < math.dist(p[-1], q[-1]) else q[::-1]
            if math.dist(p[-1], q[0]) > tol:
                raise SystemExit("open outline in the Gerbers")
            p += q[1:]
        d.append("M " + " L ".join(f"{x:.4f} {y:.4f}" for x, y in p) + " Z")
    return " ".join(d)

s.outline_svg_d = outline
for side in ("top", "bottom"):
    open(f"{sys.argv[2]}_gerber_{side}.svg", "w").write(str(s.to_pretty_svg(side=side)))
"""
    r = os.path.join(DRAWINGS, m.NAME)
    c.execute(py, "-c", prog, g, r)
    for n in ("top", "bottom"):
        _svg_to_png(f"{r}_gerber_{n}.svg", f"{r}_gerber_{n}.png", 1800)
        os.remove(f"{r}_gerber_{n}.svg")


def dimensions(m, pcb):
    """Positions and heights of everything, for whoever designs the case. Designer coordinates."""
    b = pcbnew.LoadBoard(pcb)
    s = {"board": m.NAME, "thickness": 1.6, "note": m.__doc__.strip().splitlines()[0]}
    if m.NAME == "main":
        ox, oy = 100, 120
        s |= {"outline": [m.W, m.H], "corner_radius": 3.5, "holes": {"diameter": 2.7, "centers": m.HOLES}, "usb_c": {"x": m.USB_X, "protrusion": m.PROTRUSION, "z_center": 1.63},
              "antenna": [-6.0, 11.2, 0.0, 29.2]}
    else:
        ox, oy = 100, 100
        s |= {"diameter": 2 * m.RADIUS, "holes": {"diameter": 2.2, "radius": m.R_SCREWS, "degrees": m.SCREWS}, "sound_hole_diameter": 0.75,
              "microphones_seen_from_above": {f"M{r[-1]}": [round(-m.pol(m.R_MIC, a)[0], 2) + 0.0, m.pol(m.R_MIC, a)[1]] for r, a in m.AZ_MIC.items()},
              "leds": {"radius": m.R_LEDS, "count": m.N_LEDS, "window": [3.4, 3.0]}, "button": {"center": [0, 0], "height_above_board": 4.3},
              "orientation": "x in this file = x seen from the component side (bottom): its sign changes for someone looking from above"}
    s["components"] = []
    for p in m.PLACEMENTS:
        if p.part.category == "Mechanical":
            continue
        f = b.FindFootprintByReference(p.ref)
        r = [g.GetBoundingBox() for g in f.GraphicalItems() if g.GetLayer() in (pcbnew.F_Fab, pcbnew.B_Fab) and not isinstance(g, pcbnew.PCB_TEXT)]
        q = [min(x.GetLeft() for x in r), max(x.GetBottom() for x in r), max(x.GetRight() for x in r), min(x.GetTop() for x in r)]
        s["components"].append({"reference": p.ref, "part": p.part.mpn, "face": "opposite" if p.back else "components", "height": p.part.height,
                                "bounds": [round(pcbnew.ToMM(q[0]) - ox, 2), round(oy - pcbnew.ToMM(q[1]), 2), round(pcbnew.ToMM(q[2]) - ox, 2), round(oy - pcbnew.ToMM(q[3]), 2)]})
    json.dump(s, open(os.path.join(c.HERE, "mechanical", f"{m.NAME}.json"), "w"), indent=1, ensure_ascii=False)


def drawings(m, sch, pcb):
    os.makedirs(DRAWINGS, exist_ok=True)
    os.makedirs(os.path.join(c.HERE, "mechanical"), exist_ok=True)
    c.execute("kicad-cli", "sch", "export", "pdf", "--output", os.path.join(DRAWINGS, f"{m.NAME}_schematic.pdf"), sch)
    c.execute("pdftoppm", "-png", "-r", "110", "-singlefile", os.path.join(DRAWINGS, f"{m.NAME}_schematic.pdf"), os.path.join(DRAWINGS, f"{m.NAME}_schematic"))
    c.execute("kicad-cli", "pcb", "export", "pdf", "--mode-single", "--layers", "F.Fab,Edge.Cuts", "--ev", "--black-and-white", "--scale", "2.6",
             "--output", os.path.join(DRAWINGS, f"{m.NAME}_assembly.pdf"), pcb)
    _render(pcb, f"{m.NAME}_3d_top.png", "--side", "top")
    _render(pcb, f"{m.NAME}_3d_bottom.png", "--side", "bottom")
    _render(pcb, f"{m.NAME}_3d.png", "--perspective", "--rotate", "-38,0,25")
    rendered_gerbers(m)
    c.execute("kicad-cli", "pcb", "export", "step", "--force", "--subst-models", "--drill-origin", "--output", os.path.join(c.HERE, "mechanical", f"{m.NAME}.step"), pcb)
    dimensions(m, pcb)
    print(f"  {m.NAME}: schematic, 3D views, rendered Gerbers, STEP and dimensions")
