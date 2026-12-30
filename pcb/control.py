"""Control board: Ø 79 mm disc, 2 layers. Four microphones, twelve lights, button, cable to the main board.

MIND THE ORIENTATION. In KiCad the front face (F.Cu) is the component side, which in the case faces DOWN. The coordinates in this
file are those of someone looking at the components: x is therefore the mirror of the x of someone looking at the speaker from above; y up = back.
The microphones listen through the hole in the board; the light comes out of the milled windows; only the button is on the other face.
"""
import math

from common import Board, Placement, Schematic
import parts as z

NAME, RADIUS, LAYERS = "control", 39.5, 2
R_MIC, R_SCREWS, R_LEDS, N_LEDS = 35.0, 33.0, 14.2, 12
PORT = 0.68        # the sound port is 0.68 mm from the footprint origin
# seen from above: M1 left (-35; 0), M2 right (35; 0), M3 front (0; -35), M4 back (0; 35)
AZ_MIC = {"MK1": 0, "MK2": 180, "MK3": 270, "MK4": 90}
SCREWS = [45, 135, 225, 315]


def pol(r, a, dx=0.0, dy=0.0):
    """Point at radius r and angle a, plus an offset (dx outwards, dy counterclockwise)."""
    c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
    return round((r + dx) * c - dy * s, 4), round((r + dx) * s + dy * c, 4)


PLACEMENTS = [Placement(r, z.MIC, *pol(R_MIC - PORT, a), a) for r, a in AZ_MIC.items()]
PLACEMENTS += [Placement(f"C{i}", z.C1u, *pol(R_MIC - PORT, a, -1.3, 3.0), a + 180) for i, a in enumerate(AZ_MIC.values(), 1)]
PLACEMENTS += [Placement(f"LED{i + 1}", z.RGB_LED, *pol(R_LEDS, 90 + 30 * i), (90 + 30 * i + 180) % 360) for i in range(N_LEDS)]
PLACEMENTS += [Placement(f"C{i + 11}", z.C100n, *pol(14.9, 105 + 30 * i), (105 + 30 * i) % 360) for i in range(N_LEDS)]
PLACEMENTS += [Placement(*p) for p in [
    ("J1", z.IDC, 0, 26.0, 90),
    ("U1", z.LDO, 15.6, 22.6, 90), ("C5", z.C1u, 19.0, 21.0, 90), ("C6", z.C22u, 14.6, 27.2, 0), ("C7", z.C22u, -21.6, 11.5, 90), ("C8", z.C22u, 21.6, 11.5, 90),
    ("U2", z.LEVEL_SHIFTER, -15.6, 22.6, 270), ("C9", z.C100n, -12.6, 19.0, 180), ("R3", z.R470, -16.4, 18.6, 0),
    ("R1", z.R47, 9.6, 34.0, 0), ("R2", z.R47, -9.6, 34.0, 180),
    ("TP1", z.TEST_PAD, 20.0, -14.0, 0), ("TP2", z.TEST_PAD, -20.0, -14.0, 0), ("TP3", z.TEST_PAD, 14.0, -21.0, 0), ("TP4", z.TEST_PAD, -14.0, -21.0, 0),
    ("TP5", z.TEST_PAD, 6.0, -25.0, 0), ("TP6", z.TEST_PAD, -6.0, -25.0, 0),
    ("FID1", z.FIDUCIAL, 27.0, -13.5, 0), ("FID2", z.FIDUCIAL, -27.0, -13.5, 0), ("FID3", z.FIDUCIAL, -29.5, 11.5, 0),
    *((f"H{i}", z.HOLE22, *pol(R_SCREWS, a), 0) for i, a in enumerate(SCREWS, 1)),
]]
# the button is through-hole and is on the other face; the footprint origin is pin 1, the centre is at 6.25 and 2.5
PLACEMENTS.append(Placement("SW1", z.BUTTON, -6.25, -2.5, 0, True))
TEST_POINTS = {"TP1": "+5V", "TP2": "GND", "TP3": "3V3_MIC", "TP4": "PDM_CLK", "TP5": "DATA_A", "TP6": "DATA_B"}
P = {p.ref: p.part for p in PLACEMENTS}
BY_HAND_JLC = ("SW1",)       # assembly on one side only: the button, which is on the other, is soldered by hand
REFERENCE_DISTANCE = 6.0


def schematic(folder):
    s = Schematic(NAME, "H-Buddy - control board", [
        "4 x IM73D122V01 (PDM), 12 x SK6812MINI-E, button", "Components on the face that looks down; button on the top face",
        "Designed and checked on the computer: never built nor tested"])

    def two(ref, x, y, a, b, rot=0, **k):
        s.place(ref, P[ref], x, y, {"1": a, "2": b}, rot, **k)

    s.frame("1. Ribbon cable from the main board", 2, 2, 44, 28, ("Wire for wire: pin 1 goes to pin 1.",))
    s.place("J1", P["J1"], 21, 14, {"1": "+5V", "2": "+5V", "3": "GND", "4": "PDM_CLK", "5": "GND", "6": "MIC_A", "7": "GND", "8": "MIC_B", "9": "BUTTON", "10": "LED"}, ref_pos=(-3, -9), val_pos=(3, -9), length=2, labels=True)
    s.frame("2. Clean supply for the microphones", 46, 2, 100, 28, ("U1 keeps the noise of Wi-Fi and lights out of the 3.3 V of the microphones.",))
    s.place("U1", P["U1"], 66, 13, {"1": "+5V", "3": "+5V", "2": "GND", "5": "3V3_MIC"}, ref_pos=(-6.5, -8), val_pos=(1.5, -8), labels=True)
    two("C5", 55, 13, "+5V", "GND"); two("C6", 78, 13, "3V3_MIC", "GND"); two("C7", 86, 13, "+5V", "GND"); two("C8", 93, 13, "+5V", "GND")
    s.flag("+5V", 50, 21); s.flag("GND", 60, 21)
    s.frame("3. Microphones: two per wire", 2, 30, 100, 62, ("SELECT to ground: data after the falling edge. SELECT to 3.3 V: after the rising one (first and second microphone of the same wire).",
                                                          "Seen from above: M1 left, M2 right, M3 front, M4 back."))
    for i, (m, d, sel) in enumerate((("MK1", "DATA_A", "GND"), ("MK2", "DATA_A", "3V3_MIC"), ("MK3", "DATA_B", "GND"), ("MK4", "DATA_B", "3V3_MIC"))):
        s.place(m, P[m], 13 + 24 * i, 44, {"1": d, "2": "3V3_MIC", "3": "PDM_CLK", "4": sel, "5": "GND"}, ref_pos=(-7, -7), val_pos=(1.5, -7))
        two(f"C{i + 1}", 22 + 24 * i, 47, "3V3_MIC", "GND")
    two("R1", 20, 56, "DATA_A", "MIC_A", 90, ref_pos=(-1, -2.4), val_pos=(-1, 3.2)); two("R2", 44, 56, "DATA_B", "MIC_B", 90, ref_pos=(-1, -2.4), val_pos=(-1, 3.2))
    s.frame("4. Button and light signal from 3.3 to 5 V", 102, 2, 162, 28)
    s.place("SW1", P["SW1"], 114, 12, {"1": "BUTTON", "2": "GND"}, ref_pos=(-3, -4.5), val_pos=(-3, 3.5))
    s.place("U2", P["U2"], 138, 13, {"2": "LED", "3": "GND", "5": "+5V", "4": "LED_5V"}, ref_pos=(-6, -8), val_pos=(1, -8)); two("C9", 128, 13, "+5V", "GND"); two("R3", 152, 14, "LED_5V", "DL1", 90, ref_pos=(-1, -2.4), val_pos=(-1, 3.2))
    s.frame("5. Light ring: LED1 at the back, then clockwise seen from above", 2, 64, 162, 98, ("At most 12 x 36 mA = 0.43 A: the firmware keeps the brightness low.",))
    for i in range(N_LEDS):
        x, y = 12 + 25 * (i % 6), 72 + 14 * (i // 6)
        s.place(f"LED{i + 1}", P[f"LED{i + 1}"], x, y, {"1": "GND", "2": f"DL{i + 1}", "3": "+5V", "4": f"DL{i + 2}" if i + 1 < N_LEDS else None}, ref_pos=(1.5, -6.6), val_pos=(1.5, 6.6))
        two(f"C{i + 11}", x + 11, y, "+5V", "GND")
    s.frame("6. Test points, holes, fiducials", 102, 30, 162, 62)
    for i, (t, r) in enumerate(TEST_POINTS.items()):
        s.place(t, P[t], 108 + 9 * i, 40, {"1": r}, ref_pos=(1.5, -4.5), val_pos=(1.5, -2.5))
    for i in range(4):
        s.place(f"H{i + 1}", P[f"H{i + 1}"], 108 + 8 * i, 50, {})
    for i in range(3):
        s.place(f"FID{i + 1}", P[f"FID{i + 1}"], 142 + 7 * i, 50, {})
    return s.save(folder)


CLASSES = [("Default", .2, .2), ("Power", .2, .4)]
ASSIGN = [("+5V", "Power"), ("3V3_MIC", "Power")]
STACKUP = None
RULES = {"min_copper_edge_clearance": 0.24, "min_hole_clearance": 0.2}      # the light windows are 0.247 mm from their pads; JLCPCB asks for 0.2


def ring(r, n=72, a0=0, a1=360):
    return [pol(r, a0 + (a1 - a0) * i / n) for i in range(n + 1)]


def board(nets, routing=False):
    s = Board(NAME, "H-Buddy - control board", LAYERS, 100, 100, PLACEMENTS, nets)
    s.circle(0, 0, RADIUS)
    s.mount()
    # 5 V: inner ring, on the VDD pin of each light and on its capacitor
    a = ring(9.6)
    s.track("+5V", "F", 1.0, *a)
    for i in range(N_LEDS):
        for ref, n in ((f"LED{i + 1}", 3), (f"C{i + 11}", 1)):
            p = s.pad(ref, n)
            g = math.degrees(math.atan2(p[1], p[0]))
            s.track("+5V", "F", .5, p, pol(9.6, g))
    if routing:
        s.no_vias_in_pads()
    s.zone("ground below", "GND", "F", ring(RADIUS - .4), 0)
    s.zone("ground above", "GND", "B", ring(RADIUS - .4), 0)
    s.solid_ground(*AZ_MIC, "U1")
    for i, a in enumerate(SCREWS, 1):
        c = pol(R_SCREWS, a)
        s.keepout(f"screw {i}", [(c[0] + x, c[1] + y) for x, y in ring(3.5, 24)[:-1]], "FB")
    for m, a in AZ_MIC.items():      # top face flat around the port: no vias, no tracks
        c = pol(R_MIC, a)
        q = [(c[0] + x, c[1] + y) for x, y in ring(4.5, 24)[:-1]]
        s.keepout(f"port {m}", q, "FB", tracks=False, pours=False)
        s.keepout(f"above {m}", q, "B", vias=False, pours=False)
    return s


def stitching(s):
    from stitch import stitch
    before = [pol(19.6, 15 + 30 * i) for i in range(12)] + [pol(38.2, 10 * i) for i in range(36)]
    return stitch(s, before, 5.0, (-38, -38, 38, 38), lambda x, y: math.hypot(x, y) < RADIUS - 1)


def inside_area():
    from shapely.geometry import Point
    return Point(100, 100).buffer(RADIUS - .4)


def silkscreen(s):
    t = s.silk_text
    t("COMPONENT SIDE = BOTTOM", 0, -21.8 + 0, 1.0); t("control v1.1", 0, -23.4, .9); t("H-Buddy", 0, -25.2, 1.2)
    for m, a, x, y in (("M1", 0, 29.2, 0), ("M2", 180, -29.2, 0), ("M3", 270, 4.6, -31.5), ("M4", 90, 4.6, 33.2)):
        t(m, x, y, 1.1)
    for r, n in (("TP1", "5V"), ("TP2", "GND"), ("TP3", "3V3"), ("TP4", "CLK"), ("TP5", "A"), ("TP6", "B")):
        p = next(p for p in PLACEMENTS if p.ref == r)
        t(n, p.x, p.y + 1.5, .8)
    t("1", -7.0, 20.6, 1.0)
    # top face: looking at it, x is the listener's again
    t("BACK", 0, 21, 1.4, back=True); t("FRONT (listener)", 0, -21, 1.4, back=True)
    t("H-Buddy control v1.1", 0, -24, 1.1, back=True); t("designed, never tested", 0, -26, 1.0, back=True)
    t("L", 24, 0, 1.4, back=True); t("R", -24, 0, 1.4, back=True)
