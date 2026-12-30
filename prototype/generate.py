#!/usr/bin/env python3
"""ESP32-S31 version. Generates schematic.svg, perfboard.svg and components.json from a single list of connections.

Before drawing it checks that every net joins all of its pins on the board, and only those.
Usage: python3 prototype/generate.py
"""
import html
import json
import pathlib

HERE = pathlib.Path(__file__).resolve().parent
P, COLUMNS, ROWS = 2.54, 27, 22
WIDTH, HEIGHT = 80.0, 60.0
X0, Y0 = (WIDTH - (COLUMNS - 1) * P) / 2, (HEIGHT - (ROWS - 1) * P) / 2

# net: (colour, description, pins, paths on the solder side)
NETS = {
    "5V": ("#d62828", "5 V from the CoreBoard", ["H1.39", "H1.40", "U2.VIN", "U2.SD", "U2.GAIN", "U3.VIN", "U3.GAIN", "C1.+", "C2.+", "D1.A"],
           ["W02-W03", "W03-Y03-Y08", "Y08-Z08-Z14", "Z14-Z15-X15-X14", "X14-W14", "W14-W17-J17-J18", "J18-H18-H14", "H16-E16-E14", "E14-E05-D05"]),
    "GND": ("#222222", "ground", ["H1.33", "H1.34", "H1.37", "H1.38", "U2.GND", "U3.GND", "C1.-", "C2.-", "J1.2", "J2.2", "J3.2", "J4.2", "J6.2"],
           ["T02-T03", "T02-T01-V01-V02", "V02-V03", "V01-AA01-AA08", "AA08-AA13-Y13-Y14", "Y14-Y16-M16-M18-L18", "L18-L19-G19-G14", "G17-A17-A07-B07", "Y13-Y11-S11-S09-R09", "R09-P09", "P09-N09", "N09-L09"]),
    "3V3": ("#f77f00", "3.3 V", ["H1.35", "H1.36", "J1.1", "J2.1", "J3.1", "J4.1", "R7.1"],
           ["U02-U03", "U03-U05-W05-W10-R10", "R10-P10", "P10-N10", "N10-L10", "L10-F10-F08"]),
    "CLK_ESP": ("#7fb7c4", "microphone clock, before R1", ["H1.13", "R1.1"], ["J02-J01-C01-C06-G06-G05"]),
    "MIC_CLK": ("#1864ab", "clock of the four microphones", ["R1.2", "J1.3", "J2.3", "J3.3", "J4.3"],
           ["G09-G08-L08", "L08-N08", "N08-P08", "P08-R08"]),
    "BCLK_ESP": ("#8fd3a5", "speaker clock, before R2", ["H1.14", "R2.1"], ["J03-J05"]),
    "BCLK": ("#1d7a8c", "speaker clock", ["R2.2", "U2.BCLK", "U3.BCLK"], ["J09-J13-C13-C14", "J13-U13-U14"]),
    "WS": ("#2a9d4b", "speaker channel", ["H1.16", "U2.LRC", "U3.LRC"], ["K03-K14-T14", "K11-B11-B14"]),
    "MIC_A": ("#7b2cbf", "data of microphones 1 and 2", ["H1.18", "J1.4", "J2.4"], ["L03-L07", "L07-N07"]),
    "MIC_B": ("#b5179e", "data of microphones 3 and 4", ["H1.20", "J3.4", "J4.4"], ["M03-M05-P05-P07", "P07-R07"]),
    "AMP_DIN": ("#00a6c8", "sound to the amplifiers", ["H1.22", "U2.DIN", "U3.DIN"], ["N03-N04-X04-X13-V13-V14", "V14-V15-D15-D14"]),
    "SD_RIGHT": ("#8d6e33", "right channel selection", ["R7.2", "U3.SD"], ["F12-F14"]),
    "BUTTON": ("#6a994e", "talk / stop button", ["H1.10", "J6.1"], ["H03-H04-B04-B06"]),
    "LED_ESP": ("#b5838d", "light control", ["H1.12", "R6.1"], ["I03-I05"]),
    "LED": ("#6d597a", "light control, after R6", ["R6.2", "J6.3"], ["I09-I07-D07-D08-B08"]),
    "5V_LED": ("#ff5d3b", "light supply", ["D1.K", "J6.4"], ["D09-B09"]),
}
# J2 of the CoreBoard: pin number -> name (official schematic V1.0, sheet 2)
J2 = {1: "GND", 2: "GND", 3: "58 TX0", 4: "59 RX0", 5: "61 BOOT", 6: "60", 7: "2", 8: "GND", 9: "0", 10: "3", 11: "49", 12: "1", 13: "47", 14: "48",
      15: "45", 16: "46", 17: "43", 18: "44", 19: "40", 20: "42", 21: "39", 22: "38", 23: "37", 24: "36", 25: "35", 26: "20", 27: "21", 28: "22",
      29: "23", 30: "24", 31: "25", 32: "4", 33: "GND", 34: "GND", 35: "3V3", 36: "3V3", 37: "GND", 38: "GND", 39: "5V", 40: "5V"}
AMP = "LRC BCLK DIN GAIN SD GND VIN".split()


def hole_name(c, r):
    return (chr(65 + c) if c < 26 else "A" + chr(39 + c)) + f"{r:02d}"


def hole(s):
    letters, r = s[:-2], int(s[-2:])
    return (ord(letters) - 65 if len(letters) == 1 else 26 + ord(letters[1]) - 65), r


def xy(c, r):
    return X0 + c * P, Y0 + (r - 1) * P


HOLES = {f"H1.{n}": (3 + (n - 1) // 2, 2 if n % 2 else 3) for n in J2}
for i, n in enumerate(AMP):
    HOLES["U3." + n], HOLES["U2." + n] = (1 + i, 14), (19 + i, 14)
for i in range(4):
    for j in range(4):
        HOLES[f"J{j + 1}.{i + 1}"] = (11 + 2 * j, 10 - i)
    HOLES[f"J6.{i + 1}"] = (1, 6 + i)
for r, c, y in (("R1", 6, 5), ("R6", 8, 5), ("R2", 9, 5)):
    HOLES[r + ".1"], HOLES[r + ".2"] = (c, y), (c, y + 4)
HOLES |= {"R7.1": (5, 8), "R7.2": (5, 12), "D1.A": (3, 5), "D1.K": (3, 9),
         "C1.+": (24, 8), "C1.-": (26, 8), "C2.+": (9, 18), "C2.-": (11, 18)}
VALUES = {"R1": "47 Ω", "R2": "47 Ω", "R6": "330 Ω", "R7": "300 k", "D1": "1N4007"}


def check():
    assert len(set(HOLES.values())) == len(HOLES), "two pins in the same hole"
    used = [p for r in NETS.values() for p in r[2]]
    assert len(used) == len(set(used)), "pin in two nets"
    pin_at = {v: k for k, v in HOLES.items()}
    edges, nodes, joints = {}, {}, {}
    for net, (_, _, pins, paths) in NETS.items():
        graph = {}
        for path in paths:
            corners = [hole(s) for s in path.split("-")]
            for e in (corners[0], corners[-1]):
                joints.setdefault(e, set()).add(net)
            for a, b in zip(corners, corners[1:]):
                assert (a[0] == b[0]) != (a[1] == b[1]), path
                d = ((b[0] > a[0]) - (b[0] < a[0]), (b[1] > a[1]) - (b[1] < a[1]))
                while a != b:
                    n = (a[0] + d[0], a[1] + d[1])
                    assert 0 <= n[0] < COLUMNS and 1 <= n[1] <= ROWS
                    k = frozenset((a, n))
                    assert edges.setdefault(k, net) == net, f"overlapping wires {path}"
                    graph.setdefault(a, set()).add(n)
                    graph.setdefault(n, set()).add(a)
                    for q in (a, n):
                        nodes.setdefault(q, set()).add(net)
                        assert q not in pin_at or pin_at[q] in pins, f"{net} runs over {pin_at.get(q)}"
                    a = n
        seen, queue = set(), [HOLES[pins[0]]]
        while queue:
            q = queue.pop()
            if q not in seen:
                seen.add(q)
                queue += graph.get(q, ())
        assert {HOLES[p] for p in pins} <= seen, f"{net} incomplete"
    crossings = [q for q, r in nodes.items() if len(r) > 1]
    assert all(len(nodes[q]) == 2 and q not in joints for q in crossings), "solder joint on a crossing"
    return crossings


CROSSINGS = check()


class Svg:
    def __init__(self, w, h):
        self.w, self.h, self.o = w, h, []

    def rect(self, x, y, w, h, **k):
        self.o.append(f'<rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" {self.a(k)}/>')

    def circle(self, x, y, r, **k):
        self.o.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{r:.2f}" {self.a(k)}/>')

    def polyline(self, pts, color, width, **k):
        p = " ".join(f"{x:.2f},{y:.2f}" for x, y in pts)
        self.o.append(f'<polyline points="{p}" fill="none" stroke="{color}" stroke-width="{width}" stroke-linejoin="round" '
                      f'stroke-linecap="round" {self.a(k)}/>')

    def text(self, x, y, t, sz=3.2, color="#1c2733", anchor="start", weight="normal", halo=False):
        base = f'<text x="{x:.2f}" y="{y:.2f}" font-size="{sz}" text-anchor="{anchor}" font-weight="{weight}"'
        if halo:
            self.o.append(f'{base} fill="#fff" stroke="#fff" stroke-width="{sz * .35:.2f}" stroke-linejoin="round">{html.escape(t)}</text>')
        self.o.append(f'{base} fill="{color}">{html.escape(t)}</text>')

    @staticmethod
    def a(k):
        return " ".join(f'{n.replace("_", "-")}="{v}"' for n, v in k.items())

    def save(self, file_name, mm=True):
        u = "mm" if mm else ""
        (HERE / file_name).write_text(
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}{u}" height="{self.h}{u}" viewBox="0 0 {self.w} {self.h}" '
            f'font-family="DejaVu Sans, Arial, sans-serif"><rect width="100%" height="100%" fill="#ffffff"/>\n'
            + "\n".join(self.o) + "\n</svg>\n", encoding="utf-8")


# ---------------------------------------------------------------- perfboard
S = 2.4  # magnification over real size


def board(g, ox, oy, below):
    def pt(x, y):
        return ox + ((WIDTH - x) if below else x) * S, oy + (HEIGHT - y) * S

    def hole_pt(q):
        return pt(*xy(*q))

    def body(x0, y0, x1, y1, label="", dy=6, **k):
        (ax, ay), (bx, by) = pt(x0, y1), pt(x1, y0)
        g.rect(min(ax, bx), ay, abs(bx - ax), by - ay, **k)
        if label:
            g.text((ax + bx) / 2, ay + dy, label, 3.6, anchor="middle", weight="bold", halo=True)

    g.rect(ox, oy, WIDTH * S, HEIGHT * S, rx=2, fill="#e3efe5", stroke="#3c7a50", stroke_width=.7)
    names = []
    if not below:
        body(11.9, 3.2, 65.6, 11.1, fill="#33415c", fill_opacity=.25, stroke="#33415c", stroke_width=.6, rx=1)
        for x0, t in ((8.2, "U3 · RIGHT speaker"), (54.0, "U2 · LEFT speaker")):
            body(x0, 34.1, x0 + 17.8, 53.5, fill="#3a86ff", fill_opacity=.18, stroke="#0353a4", stroke_width=.5, rx=1)
            g.text(*pt(x0 + 8.9, 43.2), t, 3.1, anchor="middle", weight="bold", halo=True)
            for dx, sign in ((7.1, "−"), (10.6, "+")):
                g.circle(*pt(x0 + dx, 49), 2.6, fill="#fff", stroke="#0353a4", stroke_width=.6)
                g.text(pt(x0 + dx, 49)[0], pt(x0 + dx, 49)[1] + 1.4, sign, 4, anchor="middle", weight="bold")
        for ref, t in (("J1", "M1"), ("J2", "M2"), ("J3", "M3"), ("J4", "M4"), ("J6", "J6")):
            q = [HOLES[k] for k in HOLES if k.startswith(ref + ".")]
            (x0, y0), (x1, y1) = xy(*min(q)), xy(*max(q))
            body(x0 - 1.4, y0 - 1.4, x1 + 1.4, y1 + 1.4, fill="#ffffff", stroke="#555", stroke_width=.5, rx=1)
            names.append((*pt(x0, y1 + 2), t))
        for ref, y0, y1 in (("C1", -13.2, 1), ("C2", -1, 11.6)):
            x, y = xy(HOLES[ref + ".+"][0] + 1, HOLES[ref + ".+"][1])
            body(x - 4.1, y + y0, x + 4.1, y + y1, ref + " laid flat", 14, fill="#7fa7d8", fill_opacity=.5, stroke="#224", stroke_width=.5, rx=2)
        for ref in ("R1", "R2", "R6", "R7", "D1"):
            a, b = [HOLES[k] for k in HOLES if k.startswith(ref + ".")]
            (x1, y1), (x2, y2) = xy(*a), xy(*b)
            g.polyline([pt(x1, y1), pt(x2, y2)], "#666", .7)
            mx, my = (x1 + x2) / 2, (y1 + y2) / 2
            if ref == "D1":
                body(mx - 1.1, my - 2.6, mx + 1.1, my + 2.6, fill="#30343b")
                body(mx - 1.1, my + 1.5, mx + 1.1, my + 2.1, fill="#ffffff")
            else:
                body(mx - 1.1, my - 3.1, mx + 1.1, my + 3.1, fill="#e6c79c", stroke="#7a5b2b", stroke_width=.3)
            g.text(pt(mx, my)[0], pt(mx, my)[1] + 1.1, ref, 2.7, "#fff" if ref == "D1" else "#1c2733", "middle", "bold")
    occupied = {v: k for k, v in HOLES.items()}
    for c in range(COLUMNS):
        for r in range(1, ROWS + 1):
            x, y = hole_pt((c, r))
            if (c, r) not in occupied and not (not below and any(a <= c <= b and u <= r <= v for a, b, u, v in COVERED)):
                g.circle(x, y, .85, fill="#c9b27a", stroke="none")
                g.circle(x, y, .5, fill="#ffffff")
    for x, y, t in names:
        g.text(x, y, t, 2.9, anchor="middle", weight="bold", halo=True)
    net_of = {p: k for k, v in NETS.items() for p in v[2]}
    if below:
        for wide in (True, False):
            for k, (col, _, _, paths) in NETS.items():
                width = 1.7 if k in ("5V", "GND") else 1.15
                for path in paths:
                    g.polyline([hole_pt(hole(s)) for s in path.split("-")], "#ffffff" if wide else col, width + 1 if wide else width, opacity=.9 if wide else 1)
        for col, _, _, paths in NETS.values():
            for path in paths:
                for s in (path.split("-")[0], path.split("-")[-1]):
                    g.circle(*hole_pt(hole(s)), 1.35, fill=col, stroke="#fff", stroke_width=.3)
    for q, p in occupied.items():
        x, y = hole_pt(q)
        ref, pin = p.split(".")
        col = NETS[net_of[p]][0] if p in net_of else "#9aa5b1"
        g.circle(x, y, 1.9 if p in net_of or ref != "H1" else 1.5, fill=col, stroke="#ffffff", stroke_width=.35)
        g.circle(x, y, .7, fill="#ffffff")
        if ref == "H1":
            if p in net_of or pin in ("1", "2"):
                g.text(x, y + (5 if q[1] == 2 else -2.6), pin, 2.2, "#111", "middle", "bold", True)
        elif ref in ("U2", "U3"):
            g.text(x, y + 4.7, pin, 1.95, "#111", "middle", "bold", True)
        elif below and ref[0] in "RDC":
            g.text(x, y + (4.4 if pin in ("1", "A") else -2.6), f"{ref}.{pin}", 2, "#111", "middle", halo=True)
        elif below:
            g.text(x + 2.4, y - 1.4, f"{ref}.{pin}", 2, "#111", halo=True)
        elif ref[0] == "J":
            g.text(x + 3.6, y + .9, pin, 2.4, "#111", halo=True)
        elif ref[0] == "C":
            g.text(x, y - 2.4, pin.replace("-", "−"), 3.4, "#111", "middle", "bold", True)
    for c in range(COLUMNS):
        x, _ = hole_pt((c, 1))
        g.text(x, oy - 1.8, hole_name(c, 1)[:-2], 3, "#445", "middle")
        g.text(x, oy + HEIGHT * S + 4, hole_name(c, 1)[:-2], 3, "#445", "middle")
    for r in range(1, ROWS + 1):
        _, y = hole_pt((0, r))
        g.text(ox - 2, y + 1, f"{r:02d}", 3, "#445", "end")
        g.text(ox + WIDTH * S + 2, y + 1, f"{r:02d}", 3, "#445")


# holes hidden by the parts in the top view: columns and rows, inclusive
COVERED = [(1, 7, 15, 20), (19, 25, 15, 20), (24, 26, 3, 7), (9, 11, 19, 22), (3, 3, 6, 8), (5, 5, 9, 11), (6, 6, 6, 8), (8, 9, 6, 8)]


def layout(g, ox, oy, k):
    """The two boards seen from above, front at the top."""
    def pt(x, y):
        return ox + x * k, oy + (62 - y) * k

    def box(x0, y0, x1, y1, t="", sz=3, **a):
        px, py = pt(x0, y1)
        g.rect(px, py, (x1 - x0) * k, (y1 - y0) * k, **a)
        if t:
            g.text(px + (x1 - x0) * k / 2, py + (y1 - y0) * k / 2 + 1, t, sz, anchor="middle", weight="bold")
    box(0, 0, 80, 60, "PERFBOARD", 4, rx=1, fill="#e3efe5", stroke="#3c7a50", stroke_width=.6)
    box(8.2, 34.1, 26, 53.5, "U3", fill="#d5e4ff", stroke="#0353a4", stroke_width=.4)
    box(54, 34.1, 71.8, 53.5, "U2", fill="#d5e4ff", stroke="#0353a4", stroke_width=.4)
    cx, cy = 6.2, -58
    box(cx, cy, cx + 65, cy + 55, rx=2, fill="#d9dee8", stroke="#33415c", stroke_width=.6)
    box(cx - 6, cy + 9.2, cx, cy + 31.2, fill="#f4a261", stroke="#c4681f", stroke_width=.4)
    box(cx, cy + 9.2, cx + 24, cy + 31.2, "ESP32-S31", 2.8, fill="#f3f5f8", stroke="#33415c", stroke_width=.4)
    box(cx + 49.3, cy + 19.9, cx + 68.5, cy + 36.5, "LAN", 2.8, fill="#b8c0cc", stroke="#4a5568", stroke_width=.4)
    box(cx + 45.7, cy + 11.8, cx + 70, cy + 18.5, "USB-A", 2.6, fill="#b8c0cc", stroke="#4a5568", stroke_width=.4)
    box(cx + 26.9, cy - 1, cx + 35.8, cy + 7.5, "UART", 2.4, fill="#8fd3a5", stroke="#1b6b33", stroke_width=.6)
    box(cx + 39.2, cy - 1, cx + 48.2, cy + 7.5, "DBG", 2.4, fill="#b8c0cc", stroke="#4a5568", stroke_width=.4)
    box(cx + 6.3, cy + 49.5, cx + 58.7, 11.1, "2×20 ribbon cable", 3, fill="#6b7a99", fill_opacity=.45, stroke="#33415c", stroke_width=.4)
    g.text(pt(cx - 6, 0)[0], pt(0, cy + 6)[1], "antenna", 2.8, "#c4681f")
    g.text(pt(40, 0)[0], pt(0, 63.5)[1], "FRONT", 3.2, "#445", "middle", "bold")
    g.text(pt(cx + 31, 0)[0], pt(0, cy - 5)[1], "BACK · power supply here", 3.2, "#1b6b33", "middle", "bold")


def perfboard():
    g = Svg(430, 372)
    g.text(12, 12, "H-Buddy (ESP32-S31): perfboard 6 × 8 cm, 27 × 22 holes, pitch 2.54 mm", 7, weight="bold")
    g.text(12, 19, "Drawing at scale 2.4 : 1. Letters = columns, numbers = rows from back to front. Hole A01 is the same in both views.", 4)
    g.text(14, 31, "1 · COMPONENT SIDE (front at the top)", 5.5, weight="bold")
    board(g, 14, 40, False)
    g.text(222, 31, "2 · SOLDER SIDE (mirrored: the board turned like a page)", 5.5, weight="bold")
    board(g, 224, 40, True)
    y = 203
    g.text(14, y, "3 · WIRES, hole to hole (insulated; solder at the ends and at the marked joints)", 5.5, weight="bold")
    y += 7
    for i, (k, (col, desc, _, path)) in enumerate(NETS.items()):
        yy = y + i * 6
        t = " · ".join(path)
        g.polyline([(14, yy - 1.2), (22, yy - 1.2)], col, 1.8 if k in ("5V", "GND") else 1.2)
        g.text(24, yy, k, 3.5, weight="bold")
        g.text(47, yy, desc, 3.2)
        first_part = t if len(t) < 125 else t[:t.rfind(" · ", 0, 125)]
        g.text(111, yy, first_part, 2.95)
        if first_part != t:
            y += 4.6
            g.text(111, yy + 4.6, t[len(first_part) + 3:], 2.95)
    end = y + len(NETS) * 6
    g.text(318, 203, "4 · THE TWO BOARDS", 5.5, weight="bold")
    layout(g, 322, 210, .85)
    x, y = 316, 0
    kx, ky = 24, end + 14
    g.text(14, end + 8, "5 · CONTROL PERFBOARD (same as before)", 5.5, weight="bold")

    def pc(a, b):
        return kx + a * 1.5, ky + (30 - b) * 1.5
    g.rect(kx, ky, 35 * 1.5, 30 * 1.5, rx=1, fill="#e3efe5", stroke="#3c7a50", stroke_width=.6)
    for yy in (2.2, 27.8):
        g.circle(*pc(2.2, yy), 1.5, fill="#fff", stroke="#c9b27a", stroke_width=.8)
    ax, ay = pc(13.76, 22.27)
    g.rect(ax, ay, 18, 18, rx=1, fill="#fff", stroke="#333", stroke_width=.6)
    g.text(*pc(19.76, 15.6), "BUTTON", 3.2, anchor="middle", weight="bold")
    g.circle(*pc(7.06, 16.27), 7.5, fill="#fff", stroke="#6d597a", stroke_width=.7)
    g.text(*pc(7.06, 15.6), "LED", 3, anchor="middle", weight="bold")
    for t, i in (("Half a PY-3cmx7cm, 35 × 30 mm, component side.", 0), ("J6.1 → hole D05 of the button", 1), ("J6.2 → hole I07 of the button and GND of the light", 2),
                 ("J6.3 → DIN of the light", 3), ("J6.4 → 5V of the light", 4)):
        g.text(84, ky + 8 + i * 6, t, 3.5)
    for i, t in enumerate((f"Wires that cross without touching: {len(CROSSINGS)} points.",
                           "Filled dot in the middle of the board = joint between wires of the same net, soldered in a free hole.",
                           "5V and GND wires: 0.2 mm² or more; the others AWG30.",
                           "M1–M4 are the leads J1–J4. Connector H1: the numbers are those of J2 on the CoreBoard. Grey pins are not connected.")):
        g.text(200, ky + 8 + i * 6, t, 3.5)
    g.polyline([(200, ky + 36), (200 + 20 * S, ky + 36)], "#111", 1)
    g.text(200 + 20 * S + 3, ky + 37.2, "20 mm real size (views 1 and 2)", 3.5)
    g.h = round(ky + 52)
    g.save("perfboard.svg")


# ---------------------------------------------------------------- schematic
def schematic():
    g = Svg(1500, 1050)
    g.text(40, 45, "H-Buddy (ESP32-S31): wiring schematic", 26, weight="bold")
    g.text(40, 72, "Same colour and same name = same wire. 5V, 3V3 and GND are marked with a label instead of a line.", 15)
    pos, done = {}, set()

    def tag(x, y, net):
        g.rect(x - 26, y - 10, 52, 20, rx=4, fill=NETS[net][0])
        g.text(x, y + 5, net, 13, "#fff", "middle", "bold")

    def label(x, y, net, direction):
        g.polyline([(x, y), (x + direction * 14, y)], NETS[net][0], 3)
        tag(x + direction * 40, y, net)

    def block(x, y, w, h, title, below="", color="#eef2f7"):
        g.rect(x, y, w, h, rx=8, fill=color, stroke="#33415c", stroke_width=1.8)
        g.text(x + w / 2, y + 22, title, 16, anchor="middle", weight="bold")
        if below:
            g.text(x + w / 2, y + 40, below, 12, "#445", "middle")

    def pin_row(x, y, direction, text, *keys):
        g.circle(x, y, 4, fill="#33415c")
        g.text(x - direction * 9, y + 5, text, 13, anchor="end" if direction > 0 else "start")
        for c in keys:
            pos[c] = (x, y)
        net = next((k for k, v in NETS.items() if keys[0] in v[2]), None)
        if net in ("5V", "GND", "3V3"):
            label(x, y, net, direction)

    def wire(net, a, b, lane):
        (x1, y1), (x2, y2) = pos[a], pos[b]
        assert a in NETS[net][2] and b in NETS[net][2], (net, a, b)
        done.update((a, b))
        g.polyline([(x1, y1), (lane, y1), (lane, y2), (x2, y2)], NETS[net][0], 3)

    def comp(x, y, ref, a, b, tag_left=None, tag_right=None):
        g.rect(x - 30, y - 10, 60, 20, rx=3, fill="#f3dcb5", stroke="#7a5b2b", stroke_width=1.5)
        g.text(x, y + 5, VALUES[ref], 12, anchor="middle", weight="bold")
        g.text(x, y - 14, ref, 13, anchor="middle", weight="bold")
        pos[a], pos[b] = (x - 30, y), (x + 30, y)
        for t, v, px in ((tag_left, -1, x - 30), (tag_right, 1, x + 30)):
            if t:
                g.polyline([(px, y), (px + v * 8, y), (px + v * 8, y + 20)], NETS[t][0], 3)
                tag(px + v * 8, y + 28, t)

    ex, ey, ew, eh = 700, 110, 210, 800
    block(ex, ey, ew, eh, "CoreBoard ESP32-S31", "connector J2, ribbon cable", "#dfe7f3")
    for n, y in ((13, 210), (18, 400), (20, 500), (10, 770), (12, 830)):
        pin_row(ex, y, -1, f"GPIO{J2[n]} · {n}", f"H1.{n}")
    for ns, y in (((39, 40), 200), ((35, 36), 230), ((33, 34, 37, 38), 260)):
        pin_row(ex + ew, y, 1, f"{J2[ns[0]]} · {', '.join(map(str, ns))}", *(f"H1.{n}" for n in ns))
    for n, y in ((14, 420), (16, 460), (22, 500)):
        pin_row(ex + ew, y, 1, f"GPIO{J2[n]} · {n}", f"H1.{n}")
    g.rect(ex + 60, ey + eh - 14, 90, 34, rx=6, fill="#8fd3a5", stroke="#1b6b33", stroke_width=1.6)
    g.text(ex + 105, ey + eh + 8, "USB-C", 14, anchor="middle", weight="bold")
    g.text(ex + 105, ey + eh + 42, "“USB-UART” socket, 5 V 3 A", 14, anchor="middle")
    for j, (t, lr) in enumerate((("M1 · left", "S joined to G"), ("M2 · right", "S joined to V"), ("M3 · front", "S joined to G"), ("M4 · back", "S joined to V"))):
        y = 100 + j * 155
        block(60, y, 220, 147, t, f"IM72D128V01 · wires J{j + 1}", "#e8f5ec")
        for i, d in enumerate(("V", "G", "C, clock", "D, data")):
            pin_row(280, y + 58 + i * 24, 1, f"{i + 1} · {d}", f"J{j + 1}.{i + 1}")
        g.text(70, y + 100, lr, 12, "#a33", "start", "bold")
    block(60, 748, 220, 150, "BUTTON AND LIGHT", "wires J6", "#fff4e0")
    for n, d, y in ((1, "button", 806), (3, "light, data", 830), (4, "light, 5 V", 854), (2, "common ground", 878)):
        pin_row(280, y, 1, f"{n} · {d}", f"J6.{n}")
    for ref, y, t in (("U2", 130, "U2 · LEFT AMPLIFIER"), ("U3", 570, "U3 · RIGHT AMPLIFIER")):
        block(1140, y, 250, 285, t, "MAX98357A", "#e5efff")
        for i, n in enumerate(AMP):
            pin_row(1140, y + 75 + i * 30, -1, n, f"{ref}.{n}")
        g.polyline([(1390, y + 120), (1426, y + 120)], "#c1121f", 4)
        g.polyline([(1390, y + 160), (1426, y + 160)], "#222", 4)
        g.text(1378, y + 126, "+", 18, anchor="end")
        g.text(1378, y + 165, "−", 18, anchor="end")
        g.polyline([(1426, y + 108), (1442, y + 108), (1464, y + 78), (1464, y + 202), (1442, y + 172), (1426, y + 172), (1426, y + 108)], "#33415c", 2.5)
        g.text(1445, y + 228, "DMA45-8", 12, anchor="middle")
        g.text(1445, y + 244, "8 Ω", 12, anchor="middle")
    comp(600, 210, "R1", "R1.2", "R1.1")
    wire("CLK_ESP", "R1.1", "H1.13", 660)
    for j in (1, 2, 3, 4):
        wire("MIC_CLK", "R1.2", f"J{j}.3", 380)
    for j in (1, 2):
        wire("MIC_A", f"J{j}.4", "H1.18", 430)
    for j in (3, 4):
        wire("MIC_B", f"J{j}.4", "H1.20", 460)
    wire("BUTTON", "J6.1", "H1.10", 490)
    comp(600, 830, "R6", "R6.2", "R6.1")
    wire("LED_ESP", "R6.1", "H1.12", 650)
    wire("LED", "J6.3", "R6.2", 515)
    comp(400, 854, "D1", "D1.K", "D1.A", tag_right="5V")
    g.polyline([(375, 844), (375, 864)], "#333", 3)
    wire("5V_LED", "J6.4", "D1.K", 350)
    comp(975, 420, "R2", "R2.1", "R2.2")
    wire("BCLK_ESP", "H1.14", "R2.1", 928)
    for ref in ("U2", "U3"):
        wire("BCLK", "R2.2", f"{ref}.BCLK", 1022)
        wire("WS", "H1.16", f"{ref}.LRC", 1044)
        wire("AMP_DIN", "H1.22", f"{ref}.DIN", 1000)
    comp(1040, 765, "R7", "R7.1", "R7.2", tag_left="3V3")
    wire("SD_RIGHT", "R7.2", "U3.SD", 1090)
    g.text(1265, 910, "C1 and C2 · 470 µF 16 V, one per amplifier", 14, anchor="middle", weight="bold")
    for i, c in enumerate(("C1", "C2")):
        y = 940 + i * 45
        g.polyline([(1258, y - 15), (1258, y + 15)], "#333", 4)
        g.polyline([(1272, y - 15), (1272, y + 15)], "#333", 4)
        g.text(1249, y - 8, "+", 14, anchor="end")
        pos[c + ".+"], pos[c + ".-"] = (1258, y), (1272, y)
        label(1258, y, "5V", -1)
        label(1272, y, "GND", 1)
    for net, x, y in (("MIC_CLK", 460, 204), ("CLK_ESP", 636, 180), ("MIC_A", 560, 394), ("MIC_B", 560, 494), 
                       ("BUTTON", 540, 764), ("LED_ESP", 634, 860), ("LED", 440, 824), ("5V_LED", 296, 848),
                       ("BCLK_ESP", 914, 443), ("WS", 1006, 478), ("AMP_DIN", 930, 520), ("BCLK", 1026, 560), ("SD_RIGHT", 1076, 759)):
        g.text(x, y, net.replace("_", " "), 12, NETS[net][0], "start", "bold", True)
    g.text(1090, 1030, "GAIN joined to 5V = 6 dB: no distortion even at maximum.", 13)
    g.save("schematic.svg", mm=False)
    power = {p for k in ("5V", "GND", "3V3") for p in NETS[k][2]}
    missing = [p for v in NETS.values() for p in v[2] if p not in pos or (p not in power and p not in done)]
    assert not missing, missing


# ---------------------------------------------------------------- measurements for the case
def components():
    def f(p):
        x, y = xy(*HOLES[p])
        return {"hole": hole_name(*HOLES[p]), "x": round(x, 2), "y": round(y, 2)}
    D, C = "to be measured", "confirmed"
    shared = json.loads((HERE / "shared_parts.json").read_text(encoding="utf-8"))
    core = "https://dl.espressif.com/schematics/esp32-s31-function-coreboard-1-dimensions.pdf (Espressif, scale checked against 65.00)"
    photos = "estimated from the official photos: https://docs.espressif.com/projects/esp-dev-kits/en/latest/esp32s31/esp32-s31-function-coreboard-1/user_guide.html"
    ux, uy = xy(1, 14)
    dx, _ = xy(19, 14)
    amp = lambda x: [round(x - 1.28, 1), round(uy - 2.2, 1), round(x + 16.52, 1), round(uy + 17.2, 1), 5.5]
    c1x, c1y = xy(25, 8)
    c2x, c2y = xy(10, 18)
    mic = "https://community.infineon.com/t5/Knowledge-Base-Articles/FAQs-XENSIV-MEMS-microphone-flex-kit/ta-p/1035567"
    chip = "https://www.infineon.com/assets/row/public/documents/24/49/infineon-im72d128-datasheet-en.pdf"
    data = {
        "unit": "mm",
        "version": "ESP32-S31 with four PDM microphones, no side switch, 30 December 2026. Test bench: the case is for the SMD boards in pcb/",
        "note": "“confirmed” = dimension from the manufacturer's drawing, the seller's sheet or the hole pitch. “to be measured” = taken from photos, "
                "from similar parts or estimated: check it with a caliper before printing.",
        "measure_before_printing": [
            "CoreBoard: height and protrusion of RJ45 and USB-A, protrusion of the USB-C, diameter of the 4 holes",
            "Ribbon cable plugged into J2 and into the perfboard: height including the fold",
            "USB-C cable: width and height of the rubber part",
            "Speakers: flange thickness, depth behind the flange, space taken by the terminals",
            "Microphone flex strip: position of the sound hole, thickness, height with the wires soldered",
            "Button: total height with its cap above the control perfboard",
            "Perfboard 6×8: real sides, diameter and position of the 4 corner holes",
        ],
        "coreboard": {
            "name": "ESP32-S31-Function-CoreBoard-1", "quantity": 1, "status": C, "source": core,
            "origin": "bottom left corner of the drawing, USB-C at the bottom, components up; x to the right, y towards J2",
            "width": 65.0, "height": 55.0, "thickness": 1.6, "thickness_status": D, "corner_radius": 3.5, "radius_status": D,
            "holes": {"diameter": 2.7, "diameter_status": D, "centers": [[3.5, 3.5], [61.5, 3.5], [3.5, 51.5], [61.5, 51.5]]},
            "usb_c": {"used": "UART", "sockets": {"UART": 31.4, "DBG": 43.7}, "width": 8.94, "height": 3.2, "protrusion": 1.0, "protrusion_max": 2.0,
                      "z_center": 1.6, "z_reference": "above the top face of the board", "cable_clearance": [14.0, 8.4], "status": D,
                      "note": "only UART is used: it powers and programs. The two plugs do not fit together"},
            "parts_format": "[x0, y0, x1, y1, height above the top face]", "parts_status": "x and y from the drawing; heights and protrusions to be measured", "parts_heights_source": photos,
            "parts": {
                "RJ45": [49.3, 19.9, 68.5, 36.5, 13.5], "USB_A": [45.7, 11.8, 70.0, 18.5, 14.0],
                "USB_C_UART": [26.9, -1.0, 35.8, 7.5, 3.2], "USB_C_DBG": [39.2, -1.0, 48.2, 7.5, 3.2],
                "J2_pins": [6.3, 49.5, 58.7, 54.6, 8.5], "J2_with_cable_plugged": [4.0, 48.0, 61.0, 55.5, 14.0],
                "ESP32_module": [-6.0, 9.2, 24.0, 31.2, 3.5], "network_transformer": [38.0, 20.0, 48.5, 35.2, 6.5],
                "J5_jumper": [6.4, 0.5, 11.6, 3.5, 9.0], "J9_speaker_socket": [-0.5, 38.0, 5.5, 47.2, 5.0], "buttons": [18.0, 38.0, 23.0, 46.5, 2.5],
            },
            "max_protrusion_x": 73.0,
            "underside": {"clearance": 2.5, "status": D},
            "antenna": [-6.0, 9.2, 0.0, 31.2], "antenna_distance_from_metal": 15,
            "antenna_source": "https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32s31/pcb-layout-design.html",
        },
        "positions": {
            "description": "CoreBoard at the back and perfboard at the front, flat, components up",
            "distance_between_boards": 3.0,
            "coreboard_origin_on_perfboard": [6.2, -58.0],
            "ribbon_cable": "2×20 female-female, 10-15 cm, folds back over the CoreBoard away from the antenna",
        },
        "main_perfboard": {
            "quantity": 1, "status": D, "source": "https://www.otronic.it/it/piastra-sperimentale-per-prototipazione-6x8cm-verde",
            "width": WIDTH, "height": HEIGHT, "thickness": 1.6, "holes": [COLUMNS, ROWS], "pitch": P,
            "origin": "back left corner, component side; x to the right, y towards the front", "first_hole_A01": [round(X0, 2), round(Y0, 2)],
            "corner_holes": {"diameter": 2.0, "centers": [[2.2, 2.2], [77.8, 2.2], [2.2, 57.8], [77.8, 57.8]], "note": "position taken from the PY-3cmx7cm of the same type"},
            "underside_clearance": 3.0,
            "parts_format": "[x0, y0, x1, y1, height above the component face]",
            "parts": {
                "H1_with_cable_plugged": [11.0, 3.0, 66.3, 11.5, 11.0],
                "rear_resistors": [20.7, 12.0, 31.4, 25.2, 3.0], "R7": [18.4, 19.8, 20.7, 32.6, 3.0], "D1": [13.2, 12.5, 16.0, 24.6, 3.0],
                "U3_right_amplifier": amp(ux), "U2_left_amplifier": amp(dx),
                "C1_laid_flat": [round(c1x - 4.1, 1), round(c1y - 13.2, 1), round(c1x + 4.1, 1), round(c1y + 1, 1), 9.0],
                "C2_laid_flat": [round(c2x - 4.1, 1), round(c2y - 1, 1), round(c2x + 4.1, 1), round(min(c2y + 13.2, 60), 1), 9.0],
                "microphone_wires": [33.4, 17.1, 51.7, 27.7, 6.0], "control_wires": [8.0, 14.5, 11.0, 25.0, 6.0],
            },
            "max_height": {"rear_half": 11.0, "front_half": 9.0},
            "speaker_wire_exit": {"right_U3": [round(ux + 7.4, 1), round(uy + 12.7, 1)], "left_U2": [round(dx + 7.4, 1), round(uy + 12.7, 1)],
                                  "note": "right and left of the listener in front: the left speaker is the one towards +x"},
            "soldered_wires": {j: f(j + ".1") for j in ("J1", "J2", "J3", "J4", "J6")},
        },
        "cables": {"microphones": "4 bundles of 4 wires Ø 1.0 with inline JST-PH connector", "bundle_section": [5.4, 2.0], "inline_connector": [13.0, 8.0, 6.0],
                 "connector_status": D, "total_length": 150, "max_microphone_length": 150, "length_source": mic},
        "speaker": shared["speaker"],
        "microphone": {
            "name": "IM72D128V01 on Infineon flex strip", "kit": "KIT_IM72D128V01_FLEX", "quantity": 4, "spare": 1, "status": D, "source": mic, "chip_source": chip,
            "alternative": "KIT_IM73D122V01_FLEX: same strip, same wires",
            "origin": "bottom left corner seen from the chip side, contacts on the left, microphone on the right",
            "note": "25.0 × 4.5 is an Infineon dimension; the body is from the datasheet; the rest is measured on the official photo, to scale, ±0.3",
            "sides": [25.0, 4.5], "corner_radius": 0.0, "thickness": 1.5, "strip_thickness": 0.25, "thickness_with_soldered_wires": 2.5, "thicknesses_status": D,
            "body": {"sides": [4.0, 3.0], "height": 1.2, "center": [22.7, 2.25]},
            "sound_hole": [23.3, 2.25], "hole_diameter": 0.8, "hole_side": "face WITHOUT chip",
            "pads": {"side": "face with the chip", "size": [1.9, 0.6], "centers": {"V": [13.7, 3.5], "S": [13.7, 2.2], "G": [13.7, 0.9], "D": [16.1, 2.85], "C": [16.1, 1.6]}},
            "locating_holes": {"diameter": 1.0, "centers": [[6.4, 2.2], [11.5, 2.2]]},
            "contact_tail": {"x": [0.0, 4.5], "use": "none: it can be bent, not cut"},
            "positions": {
                "origin": "centre of the disc; x to the right for the listener in front, y towards the back; these are the centres of the sound holes",
                "layout": "square, cross orientation", "radius": 35.0, "pitch": 49.5, "opposite_pitch": 70.0,
                "M1": {"x": -35.0, "y": 0.0, "where": "left", "line": "A", "SELECT": "GND"},
                "M2": {"x": 35.0, "y": 0.0, "where": "right", "line": "A", "SELECT": "VDD"},
                "M3": {"x": 0.0, "y": -35.0, "where": "front", "line": "B", "SELECT": "GND"},
                "M4": {"x": 0.0, "y": 35.0, "where": "back", "line": "B", "SELECT": "VDD"},
            },
        },
        "circuit": {
            "note": "nets and pins written by prototype/generate.py; H1.n is pin n of J2 on the CoreBoard",
            "nets": {k: v[2] for k, v in NETS.items()}, "values": VALUES,
            "gpio": {k: int(J2[n]) for k, n in (("PDM_CLK", 13), ("MIC_A", 18), ("MIC_B", 20), ("BCLK", 14), ("WS", 16), ("AMP_DIN", 22), ("BUTTON", 10), ("LED", 12))},
        },
        "amplifier": shared["amplifier"] | {"mounting": "soldered to the perfboard with 7 pins, WITHOUT the screw terminal block: the speaker wires are soldered into the two holes",
                                                     "mounted_height": 5.5},
        "control_board": shared["control_board"],
        "acoustics": shared["acoustics"] | {
            "microphone_distance": {"value": 49.5, "minimum": 40, "maximum": 65, "layout": "square, cross orientation, between neighbours"},
            "left_right_microphone_distance": {"value": 70.0, "note": "opposite: for the two-microphone pair use two neighbours"}},
    }
    data["amplifier"].pop("height_with_terminal", None)
    (HERE / "components.json").write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    components()
    perfboard()
    schematic()
    print(f"{len(NETS)} nets, {sum(len(v[2]) for v in NETS.values())} pins, {sum(len(v[3]) for v in NETS.values())} wires, {len(CROSSINGS)} crossings")
