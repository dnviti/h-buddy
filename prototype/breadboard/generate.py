#!/usr/bin/env python3
"""H-Buddy, breadboard prototype: checks the wires against ../components.json and draws the SVGs and the wire table.

Usage: python3 generate.py    (writes drawings/*.svg, the wire tables in the README and h-buddy-breadboard.pdf; the PDF needs Chrome)
"""
import html
import json
import math
import pathlib
import re
import shutil
import subprocess
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
DATA = json.loads((HERE.parent / "components.json").read_text(encoding="utf-8"))
P = 2.54
COLUMNS, LENGTH, HEIGHT = 63, 165.0, 55.0
ROWS = {"a": 13.97, "b": 11.43, "c": 8.89, "d": 6.35, "e": 3.81, "f": -3.81, "g": -6.35, "h": -8.89, "i": -11.43, "j": -13.97,
         "T+": -21.59, "T-": -24.13, "B+": 21.59, "B-": 24.13}

# Name on the breadboard -> pin in components.json. In the final version button and light are on the control perfboard (J6).
ALIAS = {"SW.1": "J6.1", "SW.2": "J6.2", "L.GND": "J6.2", "L.DIN": "J6.3", "L.5V": "J6.4"}
AMP = "LRC BCLK DIN GAIN SD GND VIN".split()
PARTS = {}
for j, c0 in enumerate((17, 12, 7, 2)):
    PARTS |= {f"J{j + 1}.{i + 1}": f"f{c0 + i}" for i in range(4)}
PARTS |= {"R1.1": "j23", "R1.2": "j19",
          "SW.1": "d34", "SW.2": "g36", "L.DIN": "e39", "L.5V": "e40", "L.GND": "e41", "R6.1": "c43", "R6.2": "c39",
          "D1.A": "B+39", "D1.K": "a40", "R2.1": "b45", "R2.2": "b49", "C1.+": "B+52", "C1.-": "B-52", "C2.+": "B+57", "C2.-": "B-57",
          "R7.1": "d63", "R7.2": "d60"}
PARTS |= {f"U2.{n}": f"e{48 + i}" for i, n in enumerate(AMP)} | {f"U3.{n}": f"e{56 + i}" for i, n in enumerate(AMP)}
# holes covered by the amplifier modules and by the body of the button
COVERED = {f"{r}{c}" for r in "fghij" for c in [*range(48, 55), *range(56, 63)]} | {f"{r}{c}" for r in "ef" for c in range(33, 38)}

COLORS = {"red": "#d62828", "black": "#1c1c1c", "orange": "#f77f00", "blue": "#1864ab", "purple": "#7b2cbf", "grey": "#7d8791",
          "white": "#c9c2ae", "green": "#2a9d4b", "yellow": "#e0b000", "brown": "#7f4f24"}
# (block, net, colour, from, to). "J2.n" is the CoreBoard pin.
WIRES = [
    (1, "5V", "red", "J2.39", "B+46"), (1, "5V", "red", "J2.40", "B+48"),
    (1, "GND", "black", "J2.37", "B-46"), (1, "GND", "black", "J2.38", "B-48"),
    (1, "GND", "black", "J2.33", "B-25"), (1, "GND", "black", "J2.34", "B-27"),
    (1, "3V3", "orange", "J2.35", "a38"), (1, "3V3", "orange", "J2.36", "b38"), (1, "3V3", "orange", "d38", "T+39"),
    (1, "GND", "black", "T-24", "B-24"), (1, "GND", "black", "T-46", "B-45"),
    (2, "CLK_ESP", "blue", "J2.13", "f23"),
    (2, "3V3", "orange", "T+17", "j17"), (2, "GND", "black", "T-18", "j18"),
    (2, "MIC_A", "purple", "J2.18", "i20"),
    (3, "3V3", "orange", "T+12", "j12"), (3, "GND", "black", "T-13", "j13"),
    (3, "3V3", "orange", "T+7", "j7"), (3, "GND", "black", "T-9", "j8"),
    (3, "3V3", "orange", "T+3", "j2"), (3, "GND", "black", "T-4", "j3"),
    (3, "MIC_CLK", "blue", "g19", "g14"), (3, "MIC_CLK", "blue", "h14", "h9"), (3, "MIC_CLK", "blue", "g9", "g4"),
    (3, "MIC_A", "purple", "h20", "h15"), (3, "MIC_B", "grey", "h10", "h5"), (3, "MIC_B", "grey", "J2.20", "i10"),
    (4, "BCLK_ESP", "green", "J2.14", "a45"), (4, "WS", "yellow", "J2.16", "a48"), (4, "AMP_DIN", "brown", "J2.22", "a50"),
    (4, "5V", "red", "B+49", "a51"), (4, "5V", "red", "B+51", "a52"), (4, "GND", "black", "B-53", "a53"), (4, "5V", "red", "B+54", "a54"),
    (5, "WS", "yellow", "d48", "d56"), (5, "BCLK", "green", "c49", "c57"), (5, "AMP_DIN", "brown", "b50", "b58"),
    (5, "5V", "red", "B+59", "a59"), (5, "GND", "black", "B-61", "a61"), (5, "5V", "red", "B+61", "a62"),
    (5, "3V3", "orange", "T+61", "e63"),
    (5, "BUTTON", "white", "J2.10", "a34"), (5, "GND", "black", "T-36", "j36"),
    (5, "LED_ESP", "yellow", "J2.12", "a43"), (5, "GND", "black", "B-41", "a41"),
]
BLOCK_PARTS = {1: ("C1", "C2"), 2: ("J1", "R1"), 3: ("J2", "J3", "J4"), 4: ("U2", "R2"), 5: ("U3", "R7", "SW", "L", "R6", "D1")}
VALUES = DATA["circuit"]["values"] | {"C1": "470 µF", "C2": "470 µF"}


def split_hole(f):
    if f[0] in "TB":
        return f[:2], int(f[2:])
    return f[0], int(f[1:])


def strip_of(f):
    if f.startswith("J2."):
        return f
    r, c = split_hole(f)
    if len(r) == 2:
        assert 3 <= c <= 61 and (c - 3) % 6 != 5, f"on the supply rail there is no hole {f}"
        return r
    assert 1 <= c <= COLUMNS, f
    return ("down" if r in "abcde" else "up") + str(c)


def check(up_to=5):
    """The nets on the breadboard must be those of components.json, up to the given block."""
    mounted = {p for b in range(1, up_to + 1) for p in BLOCK_PARTS[b]}
    parts = {k: v for k, v in PARTS.items() if k.split(".")[0] in mounted}
    wires = [f for f in WIRES if f[0] <= up_to]
    used = [*parts.values(), *(x for f in wires for x in f[3:])]
    doubled = {x for x in used if used.count(x) > 1}
    assert not doubled, f"holes used twice: {doubled}"
    assert not COVERED & {x for f in WIRES for x in f[3:]}, "wire in a covered hole"
    parent_of = {}

    def root(x):
        while parent_of.setdefault(x, x) != x:
            x = parent_of[x]
        return x
    for _, _, _, a, b in wires:
        parent_of[root(strip_of(a))] = root(strip_of(b))
    expected = {}
    for net, pins in DATA["circuit"]["nets"].items():
        expected |= {p.replace("H1.", "J2."): net for p in pins}
    found = {}
    for p, f in parts.items():
        found.setdefault(root(strip_of(f)), {})[p] = expected[ALIAS.get(p, p)]
    for _, net, _, a, b in wires:
        for x in (a, b):
            if x.startswith("J2."):
                found.setdefault(root(x), {})[x] = expected[x]
        found.setdefault(root(strip_of(a)), {})[f"wire {a}-{b}"] = net
    for group in found.values():
        assert len(set(group.values())) == 1, f"short between nets: {group}"
    names = [next(iter(g.values())) for g in found.values()]
    if up_to == 5:
        assert sorted(names) == sorted(DATA["circuit"]["nets"]), f"broken or missing nets: {set(n for n in names if names.count(n) > 1)}"
        taken = {ALIAS.get(p, p) for g in found.values() for p in g if not p.startswith("wire")}
        assert taken == set(expected), f"missing pins: {set(expected) ^ taken}"
    return len(names)


# ---------------------------------------------------------------- drawing
class Svg:
    def __init__(self, w, h):
        self.w, self.h, self.o = w, h, []

    def add(self, s):
        self.o.append(s)

    def rect(self, x, y, w, h, **k):
        self.add(f'<rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" {self.a(k)}/>')

    def circle(self, x, y, r, **k):
        self.add(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{r:.2f}" {self.a(k)}/>')

    def path(self, d, color, width, **k):
        self.add(f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{width}" stroke-linecap="round" stroke-linejoin="round" {self.a(k)}/>')

    def text(self, x, y, t, sz=3, color="#1c2733", anchor="start", weight="normal", halo=False, turn=0):
        g = f' transform="rotate({turn} {x:.2f} {y:.2f})"' if turn else ""
        base = f'<text x="{x:.2f}" y="{y:.2f}" font-size="{sz}" text-anchor="{anchor}" font-weight="{weight}"{g}'
        if halo:
            self.add(f'{base} fill="#fff" stroke="#fff" stroke-width="{sz * .4:.2f}" stroke-linejoin="round">{html.escape(t)}</text>')
        self.add(f'{base} fill="{color}">{html.escape(t)}</text>')

    @staticmethod
    def a(k):
        return " ".join(f'{n.replace("_", "-")}="{v}"' for n, v in k.items())

    def save(self, name):
        (HERE / "drawings").mkdir(exist_ok=True)
        (HERE / "drawings" / name).write_text(
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}mm" height="{self.h}mm" viewBox="0 0 {self.w} {self.h}" '
            f'font-family="DejaVu Sans, Arial, sans-serif"><rect width="100%" height="100%" fill="#fff"/>\n' + "\n".join(self.o) + "\n</svg>\n", encoding="utf-8")


S = 1.62                      # magnification over real size
OX, OY = 14.0, 24.0           # top left corner of the breadboard
CX, CY = OX + 38 * S, OY + (HEIGHT + 22) * S   # top left corner of the CoreBoard


def real(f):
    """Real position in mm on the table, origin at the corner of the breadboard."""
    if f.startswith("J2."):
        n = int(f[3:])
        return 38 + 8.37 + (n - 1) // 2 * P, HEIGHT + 22 + (4.25 if n % 2 else 1.7)
    r, c = split_hole(f)
    return (LENGTH - 62 * P) / 2 + (c - 1) * P, HEIGHT / 2 + ROWS[r]


def pt(f):
    x, y = real(f)
    return OX + x * S, OY + y * S


def wire_length(a, b):
    """Length to use: off-the-shelf leads for the CoreBoard, wire cut to size on the breadboard."""
    (x1, y1), (x2, y2) = real(a), real(b)
    d = math.hypot(x2 - x1, y2 - y1)
    if a.startswith("J2."):
        return next(m for m in (100, 200) if d + 20 <= m)
    return 5 * math.ceil((d + 6) / 5)


def draw(name, title, block):
    """block 0 = everything; otherwise the new block in colour and the earlier ones in grey."""
    g = Svg(297, 205)
    up_to = block or 5
    visible = lambda b: b <= up_to
    g.text(12, 11, title, 6, weight="bold")
    g.text(12, 17.5, "Top view, enlarged 1.6 times. The numbers in the circles are those of the wire table." +
            ("" if not block else " In grey, what is already mounted."), 3.4, "#445")
    g.rect(OX, OY, LENGTH * S, HEIGHT * S, rx=2, fill="#fbfaf5", stroke="#8c8a80", stroke_width=.6)
    g.rect(OX, OY + (HEIGHT / 2 - 1.6) * S, LENGTH * S, 3.2 * S, fill="#e9e6da")
    for r, col, sign in (("T+", "#d62828", "+"), ("T-", "#1864ab", "−"), ("B+", "#d62828", "+"), ("B-", "#1864ab", "−")):
        y = OY + (HEIGHT / 2 + ROWS[r] + (1.27 if r[1] == "+" else -1.27) * (1 if r[0] == "T" else -1)) * S
        g.path(f"M{pt(r + '3')[0]:.1f},{y:.1f} H{pt(r + '61')[0]:.1f}", col, .35)
        for c in (3, 61):
            g.text(pt(f"{r}{c}")[0] + (-5 if c == 3 else 5), pt(f"{r}{c}")[1] + 1.4, sign, 4, col, "middle", "bold")
        for c in range(3, 62):
            if (c - 3) % 6 != 5:
                g.circle(*pt(f"{r}{c}"), .62, fill="#8f9399")
    for c in range(1, COLUMNS + 1):
        for r in "abcdefghij":
            g.circle(*pt(f"{r}{c}"), .62, fill="#8f9399")
        if c % 5 == 0 or c == 1:
            for r, dy in (("j", -2.6), ("a", 4.4)):
                g.text(pt(f"{r}{c}")[0], pt(f"{r}{c}")[1] + dy, str(c), 2.7, "#445", "middle")
    for r in "abcdefghij":
        for c, dx in ((1, -3.4), (63, 3.4)):
            g.text(pt(f"{r}{c}")[0] + dx, pt(f"{r}{c}")[1] + 1, r, 2.7, "#445", "middle")
    # CoreBoard
    g.rect(CX, CY, 65 * S, 34 * S, fill="#dfe5ef", stroke="#33415c", stroke_width=.6)
    g.rect(CX - 6 * S, CY + 23.8 * S, 30 * S, 10.2 * S, fill="#f3f5f8", stroke="#33415c", stroke_width=.4)
    g.text(CX + 9 * S, CY + 30 * S, "ESP32-S31", 4, anchor="middle", weight="bold")
    g.rect(CX + 49.3 * S, CY + 18.5 * S, 19 * S, 15.5 * S, fill="#c3c9d3", stroke="#4a5568", stroke_width=.4)
    g.text(CX + 58.5 * S, CY + 27 * S, "LAN", 3.2, anchor="middle", weight="bold")
    g.text(CX + 36 * S, CY + 31 * S, "USB-C on this side ↓", 3, "#1b6b33", "middle", "bold")
    g.text(CX + 33 * S, CY + 12 * S, "J2", 4.5, anchor="middle", weight="bold")
    used = {x for b, _, _, a, z in WIRES if visible(b) for x in (a, z)}
    for n in range(1, 41):
        x, y = pt(f"J2.{n}")
        g.circle(x, y, 1.05, fill="#c9a227" if f"J2.{n}" in used else "#fff", stroke="#33415c", stroke_width=.3)

    # parts
    def tint(ref, col):
        b = next(b for b, v in BLOCK_PARTS.items() if ref in v)
        return None if not visible(b) else (col if not block or b == block else "#c6cace")

    for ref, text in (("U2", "U2 · LEFT speaker"), ("U3", "U3 · RIGHT speaker")):
        col = tint(ref, "#5b8def")
        if col:
            x, y = pt(PARTS[ref + ".LRC"])
            g.rect(x - 1.28 * S, y - 17.2 * S, 17.8 * S, 19.4 * S, rx=1, fill=col, fill_opacity=.9, stroke="#0353a4", stroke_width=.4)
            g.text(x + 7.6 * S, y - 11.2 * S, text.split(" · ")[0], 4.4, anchor="middle", weight="bold")
            g.text(x + 7.6 * S, y - 9 * S, text.split(" · ")[1], 2.7, anchor="middle", weight="bold")
            for dx, sign in ((5.9, "−"), (9.4, "+")):
                g.circle(x + dx * S, y - 14.8 * S, 2.4, fill="#fff", stroke="#0353a4", stroke_width=.4)
                g.text(x + dx * S, y - 14.8 * S + 1.4, sign, 4, anchor="middle", weight="bold")
            for n in AMP:
                px, py = pt(PARTS[f"{ref}.{n}"])
                g.text(px + 1, py - 2.2, n, 2.5, "#111", turn=-90, weight="bold")
    col = tint("SW", "#ffffff")
    if col:
        x, y = pt("d35")
        g.rect(x - 6 * S, OY + (HEIGHT / 2 - 6) * S, 12 * S, 12 * S, rx=1, fill=col, stroke="#333", stroke_width=.5)
        g.text(x, OY + HEIGHT / 2 * S + 1.2, "BUTTON", 3.3, anchor="middle", weight="bold")
    for ref in ("R1", "R2", "R6", "R7", "D1", "C1", "C2"):
        col = tint(ref, {"R": "#e9cfa0", "D": "#3b4048", "C": "#7fa7d8"}[ref[0]])
        if not col:
            continue
        ends = [pt(v) for k, v in PARTS.items() if k.startswith(ref + ".")]
        (x1, y1), (x2, y2) = ends
        if ref[0] == "C":
            g.circle(x1, (y1 + y2) / 2 + 9.5, 4.1 * S, fill=col, stroke="#224", stroke_width=.4)
            g.path(f"M{x1},{y1} V{(y1 + y2) / 2 + 5}", "#666", .5)
            g.text(x1, (y1 + y2) / 2 + 9.3, ref, 3.3, anchor="middle", weight="bold")
            g.text(x1, (y1 + y2) / 2 + 13, "470 µF", 2.3, anchor="middle")
            g.text(x1 - 2.6, y1 + 1, "+", 3.4, "#d62828", "middle", "bold", True)
            continue
        g.path(f"M{x1:.2f},{y1:.2f} L{x2:.2f},{y2:.2f}", "#777", .6)
        mx, my, ang = (x1 + x2) / 2, (y1 + y2) / 2, math.degrees(math.atan2(y2 - y1, x2 - x1))
        length = min(6.3 * S, math.hypot(x2 - x1, y2 - y1) - 3)
        g.add(f'<g transform="rotate({ang:.1f} {mx:.2f} {my:.2f})"><rect x="{mx - length / 2:.2f}" y="{my - 1.9:.2f}" width="{length:.2f}" height="3.8" rx="1" fill="{col}" stroke="#5b4521" stroke-width=".3"/>'
              + (f'<rect x="{mx + length / 2 - 1.6:.2f}" y="{my - 1.9:.2f}" width="1" height="3.8" fill="#fff"/>' if ref == "D1" else "") + "</g>")
        vert = abs(ang) > 45
        g.text(mx + (1 if vert else 0), my + (0 if vert else 1), ref, 2.6, "#fff" if ref == "D1" and col == "#3b4048" else "#111", "middle", "bold", turn=-90 if vert else 0)
    for ref, t in (("J1", "M1"), ("J2", "M2"), ("J3", "M3"), ("J4", "M4"), ("L", "LED")):
        col = tint(ref, "#ffe8a3")
        if not col:
            continue
        ends = [(k, pt(v)) for k, v in PARTS.items() if k.startswith(ref + ".")]
        x0, x1, y = ends[0][1][0], ends[-1][1][0], ends[0][1][1]
        g.rect(x0 - 2, y - 2, x1 - x0 + 4, 4, rx=.8, fill=col, stroke="#555", stroke_width=.4)
        for i, (k, (x, _)) in enumerate(ends):
            if ref == "L":
                g.text(x, y - 3, k.split(".")[1], 2.2, "#111", "middle", "bold", True)
            else:
                g.text(x, y + .9, k.split(".")[1], 2.5, "#111", "middle", "bold")
        g.text((x0 + x1) / 2, y + (5.4 if ref != "L" else -6), t, 2.9, "#111", "middle", "bold", True)
    # wires
    order = sorted(enumerate(WIRES, 1), key=lambda t: (t[1][0] == block, not t[1][3].startswith("J2.")))
    dots = []
    for n, (b, net, color, a, z) in order:
        if not visible(b):
            continue
        live = not block or b == block
        (x1, y1), (x2, y2) = pt(a), pt(z)
        if a.startswith("J2."):
            even = int(a[3:]) % 2 == 0
            k = (int(a[3:]) - 1) // 2
            ym = CY - 6 - (k % 7) * 2.6
            d = f"M{x1:.2f},{y1:.2f} C{x1:.2f},{ym - 10:.2f} {x2:.2f},{ym + 4:.2f} {x2:.2f},{y2:.2f}"
            dots.append((n, x1 * .72 + x2 * .28, None, live, color, (x1, y1, ym, x2, y2)))
        else:
            dx, dy = x2 - x1, y2 - y1
            dist = math.hypot(dx, dy)
            f = 0 if dist < 16 or abs(dx) < 4 and dist < 30 else min(5, dist * .07)
            mx, my = (x1 + x2) / 2 - dy / dist * f, (y1 + y2) / 2 + dx / dist * f * (-1 if a[0] in "ghij" else 1)
            d = f"M{x1:.2f},{y1:.2f} Q{mx:.2f},{my:.2f} {x2:.2f},{y2:.2f}"
            dots.append((n, .25 * x1 + .5 * mx + .25 * x2, .25 * y1 + .5 * my + .25 * y2, live, color, None))
        g.path(d, "#fff", 2.3, opacity=.85)
        g.path(d, COLORS[color] if live else "#c2c6ca", 1.25)
        for x, y in ((x1, y1), (x2, y2)):
            g.circle(x, y, .95, fill=COLORS[color] if live else "#b0b5ba", stroke="#fff", stroke_width=.25)
    for n in range(1, 41):
        if n in (1, 2, 39, 40) or f"J2.{n}" in used:
            x, y = pt(f"J2.{n}")
            g.text(x, y + (4.2 if n % 2 else -2), str(n), 2.4, "#111", "middle", "bold", True)
    for n, x, y, live, color, curve in dots:
        if not live:
            continue
        if curve:
            x1, y1, ym, x2, y2 = curve
            t = .3 + .11 * (n % 4)
            u = 1 - t
            x = u ** 3 * x1 + 3 * u * u * t * x1 + 3 * u * t * t * x2 + t ** 3 * x2
            y = u ** 3 * y1 + 3 * u * u * t * (ym - 10) + 3 * u * t * t * (ym + 4) + t ** 3 * y2
        g.circle(x, y, 1.75, fill="#fff", stroke=COLORS[color], stroke_width=.5)
        g.text(x, y + .85, str(n), 2.3, "#111", "middle", "bold")
    g.save(name)


def table(block):
    r = ["| No. | From | To | Colour | Length | Net |", "|---|---|---|---|---|---|"]
    for n, (b, net, col, a, z) in enumerate(WIRES, 1):
        if b == block:
            r.append(f"| {n} | {a} | {z} | {col} | {wire_length(a, z) / 10:g} cm | {net} |")
    return "\n".join(r)


def template():
    """1:1 template on A4 with the four microphones at the distance used in the real case."""
    g = Svg(210, 297)
    cx, cy = 105, 112
    pos = DATA["microphone"]["positions"]
    g.text(105, 16, "H-Buddy · Microphone template, scale 1:1", 7, anchor="middle", weight="bold")
    g.text(105, 23, "Print at 100%, without “fit to page”. Glue onto stiff card and cut out the circle.", 3.6, anchor="middle")
    g.circle(cx, cy, 49, fill="none", stroke="#222", stroke_width=.4)
    g.circle(cx, cy, pos["radius"], fill="none", stroke="#9aa5b1", stroke_width=.25, stroke_dasharray="2 1.5")
    g.circle(cx, cy, 12, fill="none", stroke="#9aa5b1", stroke_width=.3)
    g.text(cx, cy + 1, "button", 3.2, "#667", "middle")
    fx, fy = DATA["microphone"]["sound_hole"]
    for m in ("M1", "M2", "M3", "M4"):
        p = pos[m]
        x, y = cx + p["x"], cy - p["y"]
        ang = math.degrees(math.atan2(-p["y"], p["x"]))
        g.add(f'<g transform="translate({x:.2f} {y:.2f}) rotate({ang:.1f})"><rect x="{-fx}" y="{fy - 4.5}" width="25" height="4.5" fill="#ffe8a3" stroke="#8a6d1b" stroke-width=".25"/></g>')
        g.circle(x, y, 1, fill="#fff", stroke="#d62828", stroke_width=.4)
        lx, ly = cx + p["x"] * 1.24, cy - p["y"] * 1.24
        g.text(lx, ly + 1, m, 4.2, anchor="middle", weight="bold")
        g.text(lx, ly + 4.6, p["where"], 2.6, "#445", "middle")
    g.text(105, 170, "FRONT, towards the person speaking", 4.5, "#1b6b33", "middle", "bold")
    g.path("M105,172.5 V180 M102.5,177 L105,180 L107.5,177", "#1b6b33", .7)
    for i, t in enumerate(("Small red circle = sound hole: make it with a 2 mm drill bit.",
                           "Yellow strip = flex strip, under the card, with the side WITHOUT the chip against the hole.",
                           f"Neighbours at {pos['pitch']:g} mm, opposite ones at {pos['opposite_pitch']:g} mm: these are the distances in the real case.",
                           "Fix it with paper tape at the edges. No tape or glue on the hole.")):
        g.text(24, 192 + i * 6, t, 3.6)
    g.text(24, 226, "Where to put the speakers for the echo test (side view, not to scale)", 4.4, weight="bold")
    bx, by = 60, 275
    g.path(f"M24,{by} H186", "#333", .6)
    g.rect(bx, by - 30, 26, 30, fill="#eee6d4", stroke="#7a6a45", stroke_width=.4)
    g.text(bx + 13, by - 13, "box", 3.2, anchor="middle")
    g.text(bx + 13, by - 9, "9 cm high", 3.2, anchor="middle")
    g.rect(bx - 5, by - 32, 36, 2, fill="#ffe8a3", stroke="#8a6d1b", stroke_width=.3)
    g.text(bx + 13, by - 34.5, "template", 3.2, anchor="middle", weight="bold")
    g.rect(bx + 32, by - 21, 7, 13, fill="#c6cace", stroke="#333", stroke_width=.4)
    g.text(bx + 44, by - 17, "speaker: centre 4.5 cm above the table, 6 cm from the template centre,", 3.2)
    g.text(bx + 44, by - 12.5, "one to the right and one to the left of the front, turned outwards by 45°", 3.2)
    g.path("M24,284 H74 M24,282 V286 M74,282 V286", "#111", .4)
    g.text(77, 285.2, "this line must measure 50 mm", 3.4)
    g.save("mic-template.svg")


def in_html(md):
    """The little Markdown the README uses."""
    def inline(t):
        t = html.escape(t, quote=False)
        t = re.sub(r"`([^`]+)`", r"<code>\1</code>", t)
        t = re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", t)
        return re.sub(r"\[([^\]]+)\]\(([^)]+)\)", lambda m: f'<a href="{m[2]}">{m[1]}</a>' if m[2].startswith("http") else m[1], t)
    out, drawings = [], []      # drawings take a whole page and go at the end of their section
    for block in re.split(r"\n\s*\n", re.sub(r"<!--.*?-->", "", md)):
        lines = block.strip().split("\n")
        if not lines[0]:
            continue
        if m := re.match(r"!\[(.*)\]\((.*)\)", lines[0]):
            css_class = "template" if "template" in m[2] else "drawing"
            drawings.append(f'<div class="{css_class}">{(HERE / m[2]).read_text(encoding="utf-8")}</div>')
        elif m := re.match(r"(#+) (.*)", lines[0]):
            out += drawings
            drawings.clear()
            out.append(f"<h{len(m[1])}>{inline(m[2])}</h{len(m[1])}>")
        elif lines[0].startswith("|"):
            cells = [[inline(c.strip()) for c in x.strip("|").split("|")] for x in lines if not x.startswith("|---")]
            body = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in x) + "</tr>" for x in cells[1:])
            out.append("<table><thead><tr>" + "".join(f"<th>{c}</th>" for c in cells[0]) + f"</tr></thead><tbody>{body}</tbody></table>")
        elif m := re.match(r"(-|\d+\.) ", lines[0]):
            entries = re.split(r"\n(?=(?:-|\d+\.) )", block.strip())
            tag = "ul" if m[1] == "-" else "ol"
            out.append(f"<{tag}>" + "".join("<li>" + inline(" ".join(re.sub(r"^(-|\d+\.) ", "", v).split())) + "</li>" for v in entries) + f"</{tag}>")
        else:
            out.append(f"<p>{inline(' '.join(lines))}</p>")
    return "\n".join(out + drawings)


STYLE = """@page{size:A4;margin:16mm 16mm 15mm} @page wide{size:A4 landscape;margin:0} @page full{size:A4;margin:0}
body{font:10.2pt/1.42 'DejaVu Sans',Arial,sans-serif;color:#1c2733;margin:0} h1{font-size:21pt;margin:0 0 6pt} h2{font-size:14.5pt;margin:15pt 0 5pt;break-after:avoid}
h3{font-size:11.5pt;margin:11pt 0 4pt;break-after:avoid} p{margin:0 0 6pt} table{border-collapse:collapse;width:100%;margin:4pt 0 8pt;font-size:9.2pt} td,th{border:.6pt solid #b9c2cc;padding:3pt 5pt;text-align:left;vertical-align:top}
th{background:#e9eef5} tr{break-inside:avoid} li{margin-bottom:2.5pt} ul,ol{margin:0 0 7pt;padding-left:16pt} code{font-family:'DejaVu Sans Mono',monospace;font-size:90%;background:#eef1f5;padding:0 2pt}
a{color:#0353a4;text-decoration:none} h3{break-before:page} .drawing{page:wide;break-before:page} .template{page:full;break-before:page} svg{display:block}"""


def pdf():
    chrome = next(filter(None, map(shutil.which, ("google-chrome", "chromium", "chromium-browser"))))
    with tempfile.TemporaryDirectory() as d:
        page = pathlib.Path(d) / "p.html"
        page.write_text(f'<!doctype html><html lang="en"><meta charset="utf-8"><title>H-Buddy: breadboard prototype</title><style>{STYLE}</style><body>'
                          + in_html((HERE / "README.md").read_text(encoding="utf-8")) + "</body></html>", encoding="utf-8")
        subprocess.run([chrome, "--headless", "--disable-gpu", f"--user-data-dir={d}/c", "--no-pdf-header-footer", f"--print-to-pdf={HERE / 'h-buddy-breadboard.pdf'}", page.as_uri()],
                       check=True, stderr=subprocess.DEVNULL, timeout=60)


if __name__ == "__main__":
    for b in range(1, 6):
        check(b)
    draw("breadboard.svg", "H-Buddy · Complete prototype", 0)
    for b, t in enumerate(("Block 1 · Power", "Block 2 · One microphone", "Block 3 · Four microphones", "Block 4 · One amplifier", "Block 5 · Everything"), 1):
        draw(f"block-{b}.svg", f"H-Buddy · {t}", b)
    template()
    readme = HERE / "README.md"
    text = readme.read_text(encoding="utf-8")
    for b in range(1, 6):
        begin, end = f"<!-- wires {b}: written by generate.py -->", f"<!-- end wires {b} -->"
        text = text[:text.index(begin) + len(begin)] + "\n\n" + table(b) + "\n\n" + text[text.index(end):]
    readme.write_text(text, encoding="utf-8")
    pdf()
    print(f"{check()} nets equal to components.json, {len(WIRES)} wires, {len(PARTS)} pins")
