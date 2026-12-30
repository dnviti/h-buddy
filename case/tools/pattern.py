#!/usr/bin/env python3
"""1:1 pattern of the fabric and of the foam gaskets, measured on the bodies of step/assembly.step: fabric/*.svg and fabric/pattern_A4.pdf. Usage: python3 pattern.py"""
import json
import math
import os
import sys

sys.dont_write_bytecode = True
import cairo  # noqa: E402
import numpy as np  # noqa: E402
import shapely  # noqa: E402

import profile  # noqa: E402
from common import CASE  # noqa: E402

DIR = os.path.join(CASE, "fabric")
MM = 72 / 25.4
MARGIN = 15.0       # extra fabric beyond the bite, to pull it with the fingers
FOLD = 7.0          # microphone fabric beyond the cone: it is turned under and trimmed to 3 mm
SLITS, SLIT_LENGTH = 16, 8.0
q = math.sqrt(.5)
# foam: our name -> (name in the STEP assembly, thickness to buy (design.md and assembly notes), pieces); in the assembly it is drawn already squeezed
FOAMS = {"Mic gasket": ("Guarnizione microfono", 2.0, 4), "Speaker gasket": ("Guarnizione cassa", 2.0, 2), "Duct gasket": ("Guarnizione condotto", 3.0, 2),
         "Grille gasket": ("Guarnizione griglia", 3.0, 2), "Support foam": ("Schiuma appoggio", 2.0, 2), "Foam washer": ("Rondella di schiuma", 1.5, 4)}


def length(p):
    return sum(math.dist(a, b) for a, b in zip(p, p[1:]))


# ---------------------------------------------------------------- dome fabric
def fabric_sizes():
    """Path of the fitted fabric, along its mid line, and the flat sheet it is obtained from by stretching it."""
    g = profile.section(profile.triangles("Stoffa cupola"), 160)[0]
    sp = 2 * abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(g, g[1:] + g[:1]))) / 2 / length(g + g[:1])
    inner = max(range(len(g)), key=lambda i: g[i][1] if 79.5 < g[i][0] < 81.2 and g[i][1] < 45 else -1)      # ends in the bite of the lower ring
    mouth = max(range(len(g)), key=lambda i: g[i][0] if g[i][0] < 60 and g[i][1] < 80 else -1)                # ends under the mouth
    sides = [g[inner:] + g[:inner], None]
    k = (mouth - inner) % len(g)
    sides = [sides[0][:k + 1], [sides[0][0], *sides[0][:k - 1:-1]]]
    outer = max(sides, key=lambda l: max(p[0] for p in l))
    rim = min(range(len(outer) // 2), key=lambda i: outer[i][1])
    crest = max(range(len(outer)), key=lambda i: outer[i][1])
    m = lambda p, turn: length(p) - sp / 2 * math.radians(turn)            # from the outer face to the mid line
    A, B, C = m(outer[rim:crest + 1], 180), m(outer[:rim + 1], 90), m(outer[crest:], 180)
    r_crest, r_rim, r_end = outer[crest][0], max(p[0] for p in outer) - sp / 2, outer[-1][0]
    from_center = r_crest + A                                              # sheet stretched flat up to the crest, then along the dome
    # stretching by t in one direction the fabric shrinks on its own by t^-0.5 in the other: below that limit it wrinkles
    minimum = (from_center / r_rim) ** (2 / 3)
    stretch = math.ceil(minimum * 20 + .2) / 20
    d = dict(thickness=sp, crest_rim=A, rim_bite=B, crest_end=C, min_stretch=minimum, stretch=stretch, rim_radius=from_center / stretch, crest_radius=r_crest / stretch)
    d["cut_radius"] = (from_center + B) / stretch + MARGIN
    d["hole_radius"] = (r_crest - C) / stretch
    d["rim_hoop"], d["natural_hoop"], d["hole_hoop"] = r_rim / d["rim_radius"], stretch ** -.5, r_end / d["hole_radius"]
    # where the slits end the fabric is whole: how wide is it there, once fitted?
    rest, p = SLIT_LENGTH * stretch, outer[::-1]
    k = next(i for i in range(1, len(p)) if length(p[:i + 1]) > rest)
    d["slit_end"], d["max_hoop"] = p[k], p[k][0] / (d["hole_radius"] + SLIT_LENGTH)
    return d


def mic_size():
    """Radius of the circle: mid line of the fabric from the center of the mic cap to the bottom of the cone, plus the fold."""
    g = profile.section(profile.triangles("Stoffa microfono") - np.array([35.0, 0, 0]), 160)[0]
    sp = max(p[1] for p in g) - 88.0                         # the face of the mic cap is at 88
    k = max(range(len(g)), key=lambda i: math.dist(g[i], g[i - 1]) if min(g[i][0], g[i - 1][0]) < .2 else 0)          # the cut on the axis is not outline
    half = (length(g + g[:1]) - math.dist(g[k], g[k - 1]) * (max(g[k][0], g[k - 1][0]) < .2) - sp) / 2
    return math.ceil(half + FOLD)


# ---------------------------------------------------------------- foams
def face(body, axis, side):
    """Shape of the body seen along 'axis', with 'side' as horizontal: polygon with holes, and how thick it is."""
    t = profile.triangles(body, 0.01)
    axis, side = np.array(axis, float), np.array(side, float)
    up = np.cross(axis, side)
    p = np.stack([t @ side, t @ up], -1)
    a = (p[:, 1, 0] - p[:, 0, 0]) * (p[:, 2, 1] - p[:, 0, 1]) - (p[:, 1, 1] - p[:, 0, 1]) * (p[:, 2, 0] - p[:, 0, 0])
    f = shapely.union_all(shapely.polygons(p[abs(a) > 1e-7]).tolist(), grid_size=1e-3)
    f = max(shapely.get_parts(f), key=lambda x: x.area)
    f = shapely.Polygon(f.exterior, [b for b in f.interiors if shapely.Polygon(b).area > .5])
    return f, float(np.ptp(t @ axis))


def flat_grille():
    """The curved frame between duct and dome, laid flat: height along the dome profile, width along the circle."""
    t = profile.triangles("Guarnizione griglia", 0.01)
    tr, tz = np.hypot(t[..., 0], t[..., 1]), t[..., 2]
    c = np.array([p for p in profile.section(profile.triangles("Cupola", 0.01), 160)[0] if p[0] > 60 and 36 < p[1] < 76])
    c = c[c[:, 0] < np.interp(c[:, 1], *np.array(sorted((w, c[abs(c[:, 1] - w) < 1.5, 0].mean()) for w in np.linspace(37, 75, 77))).T)]       # inner face only
    c = c[c[:, 1].argsort()]
    zz = np.linspace(tz.min(), tz.max(), 200)
    rr = np.interp(zz, c[:, 1], c[:, 0])                                   # inner radius of the dome at each height
    outer = (np.interp(tz, zz, rr) - tr < .3).all(1)
    p, r, z = t[outer], tr[outer], tz[outer]
    s = np.concatenate([[0], np.cumsum(np.hypot(np.diff(rr), np.diff(zz)))])
    turn = np.arctan2(p[..., 0], p[..., 1]) - math.pi / 4
    x, y = turn * r, np.interp(z, zz, s)
    f = shapely.union_all([shapely.Polygon(v).buffer(.01) for v in np.stack([x, y], -1)])
    f = max(shapely.get_parts(f), key=lambda g: g.area)
    f = shapely.Polygon(f.exterior, [b for b in f.interiors if shapely.Polygon(b).area > 100]).simplify(.05)
    # length of the strip, if you prefer to cut it straight: mid line of the frame
    strip = (f.exterior.length + f.interiors[0].length) / 2
    thick = abs(np.einsum("ij,ij->i", t[:, 0], np.cross(t[:, 1], t[:, 2])).sum() / 6) / f.area
    return f, strip, thick


class Canvas:
    def __init__(self, ctx):
        self.c = ctx

    def pen(self, width=0.25, dash=(), col=(0, 0, 0)):
        self.c.set_line_width(width)
        self.c.set_dash(dash)
        self.c.set_source_rgb(*col)

    def arc(self, x, y, r, a=0.0, b=360.0):
        self.c.new_sub_path()
        self.c.arc(x, y, r, math.radians(a), math.radians(b))
        self.c.stroke()

    def round_rect(self, x, y, w, h, r):
        """Rectangle with rounded corners centered at x, y."""
        self.c.new_sub_path()
        for sx, sy, a in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
            self.c.arc(x + sx * (w / 2 - r), y + sy * (h / 2 - r), r, math.radians(a), math.radians(a + 90))
        self.c.close_path()
        self.c.stroke()

    def line(self, *p):
        self.c.move_to(*p[0])
        for q in p[1:]:
            self.c.line_to(*q)
        self.c.stroke()

    def text(self, x, y, s, h=3.6, center=False, turn=0.0):
        self.c.save()
        self.c.set_source_rgb(0, 0, 0)
        self.c.select_font_face("DejaVu Sans")
        self.c.set_font_size(h)
        self.c.translate(x, y)
        self.c.rotate(math.radians(turn))
        e = self.c.text_extents(s)
        self.c.move_to(-e.x_advance / 2 if center else 0, 0)
        self.c.show_text(s)
        self.c.restore()

    def arrow(self, a, b):
        self.line(a, b)
        for p, q in ((a, b), (b, a)):
            t = math.atan2(q[1] - p[1], q[0] - p[0])
            for s in (-0.45, 0.45):
                self.line(p, (p[0] + 4 * math.cos(t + s), p[1] + 4 * math.sin(t + s)))

    def ruler(self, x, y, s='Check: this line must measure 100 mm. Print at 100%, without "fit to page".'):
        self.pen(0.3)
        self.line((x, y), (x + 100, y))
        for i in range(11):
            self.line((x + i * 10, y), (x + i * 10, y - (3 if i % 5 else 5)))
        self.text(x, y + 5, s, 3.2)



def polygon(t, f, x, y):
    """Draws a face with its holes, with the center of the bounding box at x, y."""
    x0, y0, x1, y1 = f.bounds
    for ring in (f.exterior, *f.interiors):
        t.line(*[(x + px - (x0 + x1) / 2, y - (py - (y0 + y1) / 2)) for px, py in ring.coords])


num = lambda v, c=0: f"{v:.{c}f}"


def fabric_page(t, m):
    """Half circle on landscape A4: the fabric is cut folded in two."""
    s = m["fabric"]
    cx, cy, R = 148.5, 172.0, s["cut_radius"]
    t.text(12, 12, "H-Buddy, dome fabric: half pattern, scale 1:1", 5)
    t.text(12, 18.5, f"Fold the fabric in two and put the fold on the bottom line. Cut a {num(2 * R)} mm circle and the hole in the middle. You need one.", 3.5)
    t.text(12, 24, "Never tried on real fabric: cut a test copy first.", 3.5)
    t.pen(0.5)
    t.arc(cx, cy, R, 180, 360)
    t.pen(0.35, (6, 2, 1, 2))
    t.line((cx - R, cy), (cx + R, cy))
    t.text(cx, cy + 5, "FOLD OF THE FABRIC", 3.6, True)
    t.pen(0.25, (2, 1.5), (0.75, 0.1, 0.1))
    t.arc(cx, cy, s["rim_radius"], 180, 360)
    t.pen(0.25, (2, 1.5), (0.1, 0.3, 0.7))
    t.arc(cx, cy, s["crest_radius"], 180, 360)
    t.text(cx, cy - s["rim_radius"] - 1.5, f"red line: mark it with a washable pen. Stretched, it reaches the lower rim (Ø {num(2 * s['rim_radius'])})", 3, True)
    t.text(cx, cy - s["crest_radius"] - 1.5, f"blue line: stretched, it reaches the crest (Ø {num(2 * s['crest_radius'])})", 3, True)
    t.pen(0.5)
    r = s["hole_radius"]
    t.arc(cx, cy, r, 180, 360)
    for k in range(SLITS // 2):
        a = 180 + (k + .5) * 360 / SLITS
        c, w = math.cos(math.radians(a)), math.sin(math.radians(a))
        t.line((cx + c * r, cy + w * r), (cx + c * (r + SLIT_LENGTH), cy + w * (r + SLIT_LENGTH)))
    for k, row in enumerate((f"hole Ø {num(2 * r)}", f"with {SLITS} slits", f"of {num(SLIT_LENGTH)} mm")):
        t.text(cx, cy - 11 + 4.2 * k, row, 2.8, True)
    t.pen(0.4)
    t.arrow((cx - 30, cy - 68), (cx + 30, cy - 68))
    t.text(cx, cy - 70.5, "direction in which the fabric stretches most", 3.2, True)
    for a in range(180, 361, 45):        # notches for pulling crosswise: eight in all
        c, w = math.cos(math.radians(a)), math.sin(math.radians(a))
        t.line((cx + c * (R - 6), cy + w * (R - 6)), (cx + c * R, cy + w * R))
    t.text(12, 186, f"Fitted it is stretched by {num(100 * (s['stretch'] - 1))}%: at the edge of the mouth it reaches {num(100 * (s['max_hoop'] - 1))}%. You need a mesh that stretches at least 60% in all directions.", 3.2)
    t.ruler(20, 197)


def small_page(t, m):
    f = m["shapes"]
    sp = lambda n: num(FOAMS[n][1], 1).replace(".0", "")
    t.text(12, 12, "H-Buddy, microphone fabric and foam gaskets, scale 1:1", 5)
    r = m["mic"]
    t.pen(0.5)
    for i in range(4):
        t.arc(32 + i * 42, 38, r)
    t.text(12, 63, f"Microphone fabric: 4 circles of {num(2 * r)} mm. The centre stays visible. After fitting them, trim the fold to 3 mm.", 3.4)
    t.text(188, 22, "Closed-cell foam dots", 3.6)
    y = 32
    for n, row in (("Mic gasket", "microphones: Ø 6.4, hole Ø 2.5"), ("Foam washer", "chamber ears: Ø 8, hole Ø 5.2"), ("Support foam", "tall rests of the bottom: Ø 9")):
        t.pen(0.5)
        for i in range(FOAMS[n][2]):
            polygon(t, f[n], 194 + i * 11, y)
        t.text(238, y - 1, f"{FOAMS[n][2]} pieces, {sp(n)} mm thick", 3.2)
        t.text(238, y + 3.2, row, 2.9)
        y += 13
    for k, (n, row) in enumerate((("Speaker gasket", "under the speaker flange"), ("Duct gasket", "between speaker and duct"))):
        x = 38 + k * 112
        t.pen(0.5)
        for i in range(2):
            polygon(t, f[n], x + i * 52, 96)
        t.text(x - 23, 125, f"{sp(n)} mm foam, 2 pieces: {row}", 3.4)
    t.text(253, 80, "46 × 46 mm", 3.2)
    t.text(253, 85, "speaker: hole Ø 40.5", 3.2)
    t.text(253, 90, "duct: opening 41 × 41", 3.2)
    g = f["Grille gasket"]
    t.pen(0.5)
    for i in range(2):
        polygon(t, g, 46 + i * 74, 158)
    t.text(12, 189, f"{sp('Grille gasket')} mm adhesive foam, 2 frames: curved edge of the ducts, against the dome. Or a strip 2.5 wide and {num(m['strip'])} mm long, leaving no gaps.", 3.2)
    for k, row in enumerate(("All the foam is closed-cell.", "These frames seal the air:", "a gap can be heard in the bass.")):
        t.text(166, 150 + 5 * k, row, 3.4)
    t.ruler(166, 178, "Check: 100 mm. Print at 100%.")


def main():
    m = dict(fabric=fabric_sizes(), mic=mic_size(), shapes={}, squeezed={})
    views = {"Mic gasket": ((0, 0, 1), (1, 0, 0)), "Support foam": ((0, 0, 1), (1, 0, 0)), "Foam washer": ((0, 0, 1), (1, 0, 0)), "Speaker gasket": ((q, q, 0), (q, -q, 0)), "Duct gasket": ((q, q, 0), (q, -q, 0))}
    for n, (axis, side) in views.items():
        m["shapes"][n], m["squeezed"][n] = face(FOAMS[n][0], axis, side)
    m["shapes"]["Grille gasket"], m["strip"], m["squeezed"]["Grille gasket"] = flat_grille()
    os.makedirs(DIR, exist_ok=True)
    W, H = 297, 210
    pdf = cairo.PDFSurface(os.path.join(DIR, "pattern_A4.pdf"), W * MM, H * MM)
    c = cairo.Context(pdf)
    c.scale(MM, MM)
    for f in (fabric_page, small_page):
        f(Canvas(c), m)
        c.show_page()
    pdf.finish()
    for name, f in (("dome_fabric", fabric_page), ("microphones_and_gaskets", small_page)):
        svg = cairo.SVGSurface(os.path.join(DIR, name + ".svg"), W, H)
        svg.set_document_unit(cairo.SVGUnit.MM)
        f(Canvas(cairo.Context(svg)), m)
        svg.finish()
    s = {k: round(v, 3) if isinstance(v, float) else v for k, v in m["fabric"].items()}
    data = dict(fabric=s, mic_circle=round(2 * m["mic"], 1), grille_strip=round(m["strip"], 1),
                foams={n: dict(thickness=FOAMS[n][1], quantity=FOAMS[n][2], mounted=round(m["squeezed"][n], 2), footprint=[round(f.bounds[2] - f.bounds[0], 1), round(f.bounds[3] - f.bounds[1], 1)],
                               holes=[round(2 * math.sqrt(shapely.Polygon(i).area / math.pi), 2) for i in f.interiors]) for n, f in m["shapes"].items()})
    with open(os.path.join(DIR, "dimensions.json"), "w") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    print(json.dumps(data, ensure_ascii=False, indent=1))
    assert s["rim_hoop"] >= s["natural_hoop"], "around the rim the fabric would wrinkle"


if __name__ == "__main__":
    main()
