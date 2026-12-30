"""Main board, 65 × 55 mm, 4 layers: power, ESP32-S31, amplifiers, connectors.

Same outline, same 4 holes, same USB-C and same antenna as the ESP32-S31-Function-CoreBoard-1: it takes its place in the case.
x to the right, y up, origin at the bottom left corner; USB-C at the bottom (the back of the case), antenna on the left.
"""
import pcbnew

from common import Board, Placement, Schematic, stackup
import parts as z

NAME, W, H, LAYERS = "main", 65.0, 55.0, 4
HOLES = [(3.5, 3.5), (61.5, 3.5), (3.5, 51.5), (61.5, 51.5)]
USB_X, PROTRUSION = 31.4, 1.0
MOD = (6.75, 20.2)      # centre of the module; the antenna overhangs by 6 mm on the left

PLACEMENTS = [Placement(*p) for p in [
    ("U1", z.MODULE, *MOD, 90),
    # USB-C, protections, current limit
    ("J1", z.USB, USB_X, 3.65 - PROTRUSION, 0), ("U2", z.ESD, 26.0, 9.75, 0), ("R1", z.R5k1, 27.6, 13.0, 0), ("R2", z.R5k1, 34.6, 9.6, 90),
    ("R10", z.R22, 21.95, 8.8, 180), ("R11", z.R22, 21.95, 10.7, 180),
    ("D1", z.TVS, 40.6, 2.4, 0), ("C1", z.C1u, 39.2, 5.4, 0), ("U3", z.CURRENT_LIMIT, 40.6, 9.3, 0), ("R3", z.R15k, 44.4, 8.35, 0),
    ("C3", z.C220u, 49.9, 4.2, 0),
    # 3.3 V converter
    ("U4", z.BUCK, 49.27, 14.6, 0), ("L1", z.INDUCTOR, 44.6, 14.0, 180), ("C4", z.C22u, 53.87, 13.2, 90), ("C5", z.C100n, 52.11, 14.43, 90),
    ("C6", z.C22u, 40.0, 14.2, 90), ("C7", z.C22u, 37.6, 14.2, 90), ("R4", z.R100k, 49.6, 18.2, 180), ("R5", z.R22k, 49.6, 20.0, 180),
    # around the module
    ("C9", z.C100n, 2.55, 8.45, 270), ("C8", z.C22u, 5.4, 8.3, 270), ("R6", z.R10k, 8.0, 8.5, 90), ("C10", z.C1u, 9.7, 8.5, 90),
    ("R20", z.R470, 11.4, 8.5, 90), ("R21", z.R10k, 13.1, 8.5, 90), ("R22", z.R470, 14.8, 8.5, 90),
    ("R9", z.R10k, 22.3, 20.5, 0), ("R16", z.R47, 22.3, 23.3, 0), ("R8", z.R10k, 21.25, 27.6, 90), ("R7", z.R10k, 19.6, 32.2, 90),
    ("R14", z.R47, 14.5, 32.2, 90), ("R15", z.R47, 12.8, 32.2, 90),
    ("R13", z.R47, 11.1, 32.2, 90), ("R12", z.R470, 5.3, 32.4, 90),
    ("SW1", z.TACT, 33.0, 48.6, 0), ("SW2", z.TACT, 41.4, 48.6, 0), ("J6", z.UART, 17.5, 48.0, 90),
    ("R27", z.R100k, 38.0, 22.3, 0),
    ("LED1", z.LED, 26.6, 16.4, 0), ("R26", z.R5k1, 26.6, 18.4, 0),
    # amplifiers and speakers
    ("U5", z.AMP, 48.4, 41.6, 0), ("U6", z.AMP, 48.4, 30.0, 0),
    ("FB1", z.FERRITE, 52.55, 40.6, 0), ("FB2", z.FERRITE, 52.55, 42.6, 0), ("FB3", z.FERRITE, 52.55, 29.0, 0), ("FB4", z.FERRITE, 52.55, 31.0, 0),
    ("C15", z.C220p, 53.3, 38.6, 180), ("C16", z.C220p, 53.3, 44.6, 180), ("C17", z.C220p, 53.3, 27.0, 180), ("C18", z.C220p, 53.3, 33.0, 180),
    ("C12", z.C100n, 49.3, 38.2, 0), ("C11", z.C22u, 49.0, 36.3, 0), ("C14", z.C100n, 49.3, 26.6, 0), ("C13", z.C22u, 49.0, 24.7, 0),
    ("R23", z.R10k, 45.0, 38.6, 90), ("R24", z.R220k, 45.6, 26.2, 90), ("R25", z.R0, 47.8, 46.0, 0),
    ("J4", z.PH2, 60.0, 41.6, 90), ("J5", z.PH2, 60.0, 30.6, 90),
    # cable to the control board
    ("J2", z.IDC, 33.0, 30.0, 90),
    *((f"H{i}", z.HOLE27, *f, 0) for i, f in enumerate(HOLES, 1)),
    ("FID1", z.FIDUCIAL, 8.6, 52.6, 0), ("FID2", z.FIDUCIAL, 56.6, 52.6, 0), ("FID3", z.FIDUCIAL, 57.4, 2.2, 0),
    ("TP1", z.TEST_PAD, 11.0, 38.6, 0), ("TP2", z.TEST_PAD, 14.4, 38.6, 0), ("TP3", z.TEST_PAD, 17.8, 38.6, 0),
    ("TP6", z.TEST_PAD, 28.0, 38.6, 0), ("TP7", z.TEST_PAD, 31.4, 38.6, 0), ("TP8", z.TEST_PAD, 34.8, 38.6, 0),
    ("TP9", z.TEST_PAD, 38.2, 38.6, 0), ("TP10", z.TEST_PAD, 41.6, 38.6, 0), ("TP11", z.TEST_PAD, 36.9, 9.9, 0), ("TP12", z.TEST_PAD, 53.6, 17.4, 0),
]]
TEST_POINTS = {"TP1": "PDM_CLK", "TP2": "MIC_A", "TP3": "MIC_B", "TP6": "BCLK", "TP7": "WS", "TP8": "AMP_DIN",
         "TP9": "GND", "TP10": "+3V3", "TP11": "VBUS", "TP12": "+5V"}
TEST_NAMES = {"PDM_CLK": "CLK", "MIC_A": "A", "MIC_B": "B", "BCLK": "BCK", "WS": "WS", "AMP_DIN": "DIN", "GND": "GND",
              "+3V3": "3V3", "VBUS": "USB", "+5V": "5V"}

# module pin -> net (numbers of table 3-1 of the datasheet)
MODULE = {"1": "GND", "2": "+3V3", "3": "EN", "40": "GND", "41": "GND",
          "13": "USB_DM", "14": "USB_DP",                      # GPIO33, GPIO34: USB Serial/JTAG
          "27": "BOOT", "26": "IO60", "22": "IO37",            # boot pins
          "37": "TX0", "36": "RX0",
          "33": "PDM_CLK_ESP", "30": "MIC_A", "28": "MIC_B",   # GPIO47, 44, 42
          "56": "BCLK_ESP", "31": "BCLK_ESP",                  # GPIO48 and, as a spare on the edge, GPIO45
          "32": "WS_ESP", "23": "DIN_ESP",                     # GPIO46, 38
          "5": "BUTTON_ESP", "9": "LED_ESP"}                   # GPIO3, 1
P = {p.ref: p.part for p in PLACEMENTS}


def schematic(folder):
    s = Schematic(NAME, "H-Buddy - main board", [
        "ESP32-S31-WROOM-1-N16R16V, 2 x MAX98357A, USB-C 5 V 3 A", "Module datasheet: v0.5, pre-release (provisional data)",
        "Designed and checked on the computer: never built nor tested"])

    def two(ref, x, y, a, b, rot=0, **k):
        s.place(ref, P[ref], x, y, {"1": a, "2": b}, rot, **k)

    s.frame("1. USB-C, protections and current limit", 2, 2, 72, 40,
               ("CC1 and CC2 to ground through 5.1 kohm: any USB-C charger gives 5 V.", "U3 limits to 1.6-1.8 A, starts softly and lets no current flow back to the socket."))
    s.place("J1", P["J1"], 11, 17, {"A1": "GND", "A4": "VBUS", "A5": "CC1", "B5": "CC2", "A6": "USB_DP_C", "B6": "USB_DP_C", "A7": "USB_DM_C", "B7": "USB_DM_C", "SH": "GND",
                                  "A9": "VBUS", "B4": "VBUS", "B9": "VBUS", "A12": "GND", "B1": "GND", "B12": "GND"}, ref_pos=(-15, -21), val_pos=(-15, -18.5))
    two("R1", 25, 13, "CC1", "GND"); two("R2", 31, 13, "CC2", "GND")
    s.place("U2", P["U2"], 28, 25, {"1": "USB_DP_C", "6": "USB_DP_C", "3": "USB_DM_C", "4": "USB_DM_C", "2": "GND", "5": "VBUS"}, ref_pos=(3.5, -7.5), val_pos=(3.5, -5.3))
    two("R11", 42, 20, "USB_DP_C", "USB_DP", 90, ref_pos=(-1, -2.6), val_pos=(-1, 3.4)); two("R10", 42, 26, "USB_DM_C", "USB_DM", 90, ref_pos=(-1, -2.6), val_pos=(-1, 3.4))
    s.place("D1", P["D1"], 40, 10, {"1": "VBUS", "2": "GND"}, 270, ref_pos=(3, -1), val_pos=(3, 1.2)); two("C1", 47, 10, "VBUS", "GND")
    s.place("U3", P["U3"], 58, 12, {"1": "VBUS", "3": "VBUS", "2": "GND", "4": None, "5": "ILIM", "6": "+5V"}, ref_pos=(-9.5, -9), val_pos=(-3, -9))
    two("R3", 67, 21, "ILIM", "GND"); two("C3", 58, 24, "+5V", "GND")
    s.flag("VBUS", 48, 21); s.flag("GND", 48, 28); s.flag("+3V3", 48, 25)

    s.frame("2. From 5 V to 3.3 V, 2 A", 74, 2, 126, 40, ("Vout = 0.6 x (1 + 100/22) = 3.33 V", "Module peak when transmitting: 375 mA (datasheet, provisional figure)."))
    s.place("U4", P["U4"], 90, 14, {"4": "+5V", "1": "+5V", "2": "GND", "3": "SW", "5": "FB"}, ref_pos=(-6, -7.5), val_pos=(-1, -7.5))
    two("C4", 79, 14, "+5V", "GND"); two("C5", 83, 23, "+5V", "GND")
    two("L1", 102, 13, "SW", "+3V3", 90, ref_pos=(-1, -2.4), val_pos=(-4, 3.2)); two("R4", 100, 22, "+3V3", "FB"); two("R5", 106, 22, "FB", "GND")
    two("C6", 112, 13, "+3V3", "GND"); two("C7", 119, 13, "+3V3", "GND"); two("R26", 113, 23, "+3V3", "LED_A"); s.place("LED1", P["LED1"], 120, 24, {"2": "LED_A", "1": "GND"}, 90, ref_pos=(9.5, -1), val_pos=(9.5, 1.2))

    s.frame("3. ESP32-S31 module", 2, 42, 72, 114, (
        "GPIO48 (56) is under the belly of the module: GPIO45 (31, on the edge) carries the same wire and is the spare.",
        "The firmware uses ONE of the two and leaves the other as an input. GPIO36: pulled up inside the module, not connected."))
    m = s.place("U1", P["U1"], 38, 76, MODULE, ref_pos=(-15, -47.3), val_pos=(3, -47.3))
    two("R6", 6, 52, "+3V3", "EN"); two("C10", 12, 52, "EN", "GND"); s.place("SW1", P["SW1"], 9, 62, {"1": "EN", "2": "GND"}, ref_pos=(-3, -4.5), val_pos=(-8, 3.5))
    two("R7", 6, 73, "+3V3", "BOOT"); two("R8", 12, 73, "+3V3", "IO60"); two("R9", 18, 73, "+3V3", "IO37")
    s.place("SW2", P["SW2"], 9, 82, {"1": "BOOT", "2": "GND"}, ref_pos=(-3, -4.5), val_pos=(-8, 3.5))
    two("C8", 6, 92, "+3V3", "GND"); two("C9", 12, 92, "+3V3", "GND"); two("R12", 10, 102, "TX0", "TX", 90, ref_pos=(-1, -2.6), val_pos=(-1, 3.4))
    s.place("J6", P["J6"], 64, 102, {"1": "GND", "2": "TX", "3": "RX0", "4": "EN", "5": "BOOT", "6": "+3V3"}, ref_pos=(-2, -9), val_pos=(-2, 12), labels=True)

    s.frame("4. Audio and control signals", 74, 42, 116, 80, ("Series resistors near the module: clean edges and less radio interference.",))
    for i, (r, a, b) in enumerate((("R13", "PDM_CLK_ESP", "PDM_CLK"), ("R14", "BCLK_ESP", "BCLK"), ("R15", "WS_ESP", "WS"), ("R16", "DIN_ESP", "AMP_DIN"),
                                   ("R20", "BUTTON", "BUTTON_ESP"), ("R22", "LED_ESP", "LED"))):
        two(r, 88, 48 + 4.5 * i, a, b, 90, ref_pos=(-1, -2.3), val_pos=(-1, 3.2))
    two("R21", 104, 50, "+3V3", "BUTTON_ESP"); two("R27", 104, 64, "LED", "GND")

    s.frame("5. Ribbon cable to the control board", 118, 42, 162, 80, (
        "Wire for wire: pin 1 goes to pin 1. 2x5 cable, pitch 2.54, female-female, 15-20 cm.",
        "MIC_A and MIC_B go straight to GPIO44 and 42: the 47 ohm series resistors are next to the microphones."))
    s.place("J2", P["J2"], 138, 59, {"1": "+5V", "2": "+5V", "3": "GND", "4": "PDM_CLK", "5": "GND", "6": "MIC_A", "7": "GND", "8": "MIC_B", "9": "BUTTON", "10": "LED"}, ref_pos=(-3, -9), val_pos=(3, -9), length=2, labels=True)

    s.frame("6. Amplifiers: 0.8 W per speaker at full scale with R25 fitted (6 dB)", 74, 82, 162, 103, ())
    for u, x, sd, op, on, fa, fb, ca, cb, c1, c2, j in (("U5", 86, "SD_LEFT", "LEFT_P", "LEFT_N", "FB1", "FB2", "C15", "C16", "C11", "C12", "J4"),
                                                       ("U6", 131, "SD_RIGHT", "RIGHT_P", "RIGHT_N", "FB3", "FB4", "C17", "C18", "C13", "C14", "J5")):
        s.place(u, P[u], x, 91, {"1": "AMP_DIN", "16": "BCLK", "14": "WS", "4": sd, "2": "GAIN", "7": "+5V", "8": "+5V", "3": "GND", "11": "GND", "15": "GND", "17": "GND", "9": op, "10": on}, ref_pos=(-9.5, -11), val_pos=(2, -11))
        two(fa, x + 11.5, 87, op, op + "_F", 90, ref_pos=(-1.5, -3.6), val_pos=(9, -3.6)); two(fb, x + 11.5, 91, on, on + "_F", 90, ref_pos=(-1.5, -3.6), val_pos=(9, -3.6))
        two(ca, x + 19, 90, op + "_F", "GND", ref_pos=(1.6, -1), val_pos=(1.6, 1.2)); two(cb, x + 24, 90, on + "_F", "GND", ref_pos=(1.6, -1), val_pos=(1.6, 1.2))
        s.place(j, P[j], x + 29, 98, {"1": op + "_F", "2": on + "_F", "MP": "GND"}, ref_pos=(-2, -4), val_pos=(-14, 6))
        two(c1, x + 11, 98, "+5V", "GND"); two(c2, x + 16, 98, "+5V", "GND")
    s.frame("7. Channel and gain", 74, 104, 102, 116, ())
    two("R23", 79, 110, "+3V3", "SD_LEFT"); two("R24", 87, 110, "+3V3", "SD_RIGHT"); two("R25", 96, 110, "+5V", "GAIN")
    s.frame("8. Test points, holes, fiducials", 128, 2, 162, 40)
    for i, (t, r) in enumerate(TEST_POINTS.items()):
        s.place(t, P[t], 134 + 10 * (i % 3), 8 + 7 * (i // 3), {"1": r}, ref_pos=(1.5, -4.5), val_pos=(1.5, -2.5))
    for i in range(4):
        s.place(f"H{i + 1}", P[f"H{i + 1}"], 132 + 7 * i, 36, {}, val_pos=(2.2, 1.2))
    for i in range(3):
        s.place(f"FID{i + 1}", P[f"FID{i + 1}"], 132 + 7 * i, 38.5, {}, val_pos=(2.2, 1.2))
    return s.save(folder)


CLASSES = [("Default", .2, .2), ("Power", .2, .5), ("Speakers", .2, .6), ("USB", .2, .5)]
ASSIGN = [("VBUS", "Power"), ("+5V", "Power"), ("+3V3", "Power"), ("SW", "Power"),
           *((f"{c}_{p}{f}", "Speakers") for c in ("LEFT", "RIGHT") for p in "PN" for f in ("", "_F")),
           ("USB_DP*", "USB"), ("USB_DM*", "USB")]
# JLCPCB, 4 layers, 1.6 mm, "JLC04161H-7628"
STACKUP = stackup([
    ("F.Mask", "Top Solder Mask", 0.01524, "", 0), ("F.Cu", "copper", 0.035, "", 0), ("dielectric 1", "prepreg", 0.2104, "7628", 4.4), ("In1.Cu", "copper", 0.0152, "", 0),
    ("dielectric 2", "core", 1.065, "FR4", 4.6), ("In2.Cu", "copper", 0.0152, "", 0), ("dielectric 3", "prepreg", 0.2104, "7628", 4.4), ("B.Cu", "copper", 0.035, "", 0),
    ("B.Mask", "Bottom Solder Mask", 0.01524, "", 0)])


def board(nets, routing=False):
    s = Board(NAME, "H-Buddy - main board", LAYERS, 100, 120, PLACEMENTS, nets)
    s.rounded_rectangle(W, H, 3.5)
    s.mount()
    # USB: D- and D+ on F.Cu, over the continuous ground of In1, no vias
    y0, y1, y2 = 7.95, 8.8, 10.7
    pad = s.pad
    dm = [pad("J1", "B7"), pad("J1", "A7")]
    dp = [pad("J1", "A6"), pad("J1", "B6")]
    s.track("USB_DM_C", "F", .2, dm[0], (dm[0][0], y0)); s.track("USB_DM_C", "F", .2, dm[1], (dm[1][0], y0), (dm[0][0], y0), (dm[0][0] - .85, y1))
    s.track("USB_DM_C", "F", .5, (dm[0][0] - .85, y1), pad("U2", "4"))
    s.track("USB_DP_C", "F", .2, dp[0], (dp[0][0], 5.55), (dp[1][0], 5.55), dp[1], (dp[1][0], y2 - .5), (dp[1][0] - .5, y2))
    s.track("USB_DP_C", "F", .5, (dp[1][0] - .5, y2), pad("U2", "6"))
    s.track("USB_DP_C", "F", .5, pad("U2", "6"), pad("U2", "1"), pad("R11", "1"))
    s.track("USB_DM_C", "F", .5, pad("U2", "4"), pad("U2", "3"), pad("R10", "1"))
    a, b = pad("U1", "14"), pad("U1", "13")
    s.track("USB_DP", "F", .5, pad("R11", "2"), (a[0] + .3, y2), a)
    s.track("USB_DM", "F", .5, pad("R10", "2"), (b[0] + .6, y1), (b[0], y1 + .6), b)
    for n, m in (("A1", 0), ("A12", 2)):        # socket ground: straight to the shell tabs
        g, t = pad("J1", n), [p for p in s.fp["J1"].Pads() if p.GetNumber() == "SH"][m]
        s.track("GND", "F", .5, g, (g[0] + (.35 if m else -.35), g[1] - .9), s.from_k(t.GetPosition()))
    # VBUS: the two pairs of contacts joined under the socket body, then to TVS, C1 and U3
    v1, v2 = pad("J1", "A4")[0], pad("J1", "A9")[0]
    for x, g in ((v1, 1), (v2, -1)):        # they pass between the next pad and the peg hole
        s.track("VBUS", "F", .25, (x + .13 * g, 6.3), (x + .13 * g, 5.95), (x + .29 * g, 5.6), (x + .29 * g, 4.5))
    s.track("VBUS", "F", .8, (v1 + .29, 4.5), (v2 - .29, 4.5))
    s.zone("VBUS", "VBUS", "F", [(33.62, 6.2), (34.2, 6.2), (34.2, 7.75), (36.4, 7.75), (37.6, 6.6), (37.6, 1.2), (40.1, 1.2), (40.1, 11.0), (35.6, 11.0), (35.6, 8.7), (33.62, 8.0)], 5, solid=True)
    s.zone("5V output", "+5V", "F", [(41.0, 9.7), (45.6, 9.7), (45.6, 5.5), (46.4, 2.6), (49.4, 2.6), (49.4, 5.8), (47.2, 5.8), (47.2, 10.4), (51.4, 10.4), (51.4, 10.4), (54.7, 10.4), (54.7, 12.95), (52.9, 12.95), (52.9, 14.3),
                                       (50.0, 14.3), (50.0, 12.9), (49.0, 12.2), (43.0, 12.2), (43.0, 11.4), (41.0, 10.9)], 4, solid=True)
    s.track("+5V", "F", .6, s.pad("U3", 6), (42.9, 10.35)); s.track("+5V", "F", 1.0, (42.9, 10.35), (46.6, 10.35)); s.track("+5V", "F", 1.2, (46.6, 10.25), (46.6, 5.4), s.pad("C3", 1))
    s.track("VBUS", "F", .5, s.pad("U2", 5), (29.4, 9.75)); s.via("VBUS", 29.4, 9.75); s.track("VBUS", "B", .5, (29.4, 9.75), (29.4, 4.5)); s.via("VBUS", 29.4, 4.5)
    # 5 V backbone up to the converter, before routing: no signal can cut it
    s.track("+5V", "F", 1.0, (46.6, 10.35), (47.6, 11.0), (53.2, 11.0), (54.1, 11.0)); s.track("+5V", "F", .8, (53.87, 11.0), s.pad("C4", 1))
    s.track("+5V", "F", .7, (52.11, 11.0), s.pad("C5", 1), s.pad("U4", 4))
    s.track("GND", "F", .4, s.pad("U4", 2), (49.27, 14.6)); s.via("GND", 49.27, 14.6)
    s.zone("SW", "SW", "F", [(45.3, 12.1), (46.9, 12.1), (47.5, 13.1), (49.1, 13.1), (49.1, 14.1), (47.0, 14.1), (47.0, 15.9), (45.3, 15.9)], 6, solid=True)
    s.zone("3V3 output", "+3V3", "F", [(36.6, 11.6), (42.2, 11.6), (42.2, 12.1), (43.9, 12.1), (43.9, 15.9), (42.2, 15.9), (42.2, 13.8), (36.6, 13.8)], 6, solid=True)
    for x, y in ((41.5, 12.2), (41.5, 13.2), (42.3, 16.6), (43.2, 16.6), (36.0, 12.4), (36.0, 13.3)):
        s.via("+3V3", x, y)
    s.track("+3V3", "F", .8, (42.3, 16.6), (42.8, 15.5)); s.track("+3V3", "F", .8, (43.2, 16.6), (43.1, 15.5)); s.track("+3V3", "F", .8, (36.0, 12.4), (37.6, 12.6)); s.track("+3V3", "F", .8, (36.0, 13.3), (37.6, 13.3))
    for x, y in ((46.4, 8.0), (46.4, 9.0), (46.4, 7.0), (54.1, 11.0), (53.2, 11.0)):
        s.via("+5V", x, y)
    # module supply: four vias next to C8 and C9
    s.zone("3V3 module", "+3V3", "F", [(1.9, 8.7), (3.2, 8.7), (3.9, 8.6), (6.3, 8.6), (6.3, 10.2), (3.25, 10.4), (3.25, 12.1), (2.3, 12.1), (2.3, 10.4), (1.9, 10.2)], 6, solid=True)
    for x, y in ((3.8, 9.75), (3.8, 8.95), (1.35, 9.4)):
        s.via("+3V3", x, y)
    s.track("+3V3", "F", .6, (1.35, 9.4), (2.3, 9.3))
    # module ground: vias between the pads, never inside them
    cx, cy = MOD[0] - 12.75 + 15.21, MOD[1] - 1.5       # centre of the belly, with the module turned by 90 degrees
    for i in (-.7, .7):
        for j in (-1.4, 0, 1.4):
            s.via("GND", cx + i, cy + j)
            s.via("GND", cx + j, cy + i) if abs(j) > 1 else None
        s.track("GND", "F", .3, (cx + i, cy - 1.4), (cx + i, cy + 1.4))
    for j in (-1.4, 0, 1.4):
        s.track("GND", "F", .5, (cx - 1.4, cy + j), (cx + 1.4, cy + j))
    # power grounds joined to the plane without thermal spokes
    s.solid_ground("C1", "C3", "C4", "C5", "C6", "C7", "C8", "C9", "D1", "U3", "U4", "C11", "C13", "U5", "U6")
    for u in ("U5", "U6"):
        for x in (-.4, .4):         # in the thermal pad, between the two paste windows
            o = s.from_k(s.fp[u].GetPosition()); s.via("GND", o[0] + x, o[1])
        for n in (3, 11, 15):
            p, o = s.pad(u, n), s.from_k(s.fp[u].GetPosition())
            s.track("GND", "F", .25, p, (p[0], o[1] + .5) if n == 15 else (o[0] + (.5 if n == 11 else -.5), p[1]))
    s.track("GND", "F", .5, s.pad("C5", 2), (53.45, 15.35), s.pad("C4", 2), (54.3, 15.35))
    for x in (53.45, 54.3):
        s.via("GND", x, 15.35)
    for u, fp, fn, r in (("U5", "FB1", "FB2", "LEFT"), ("U6", "FB3", "FB4", "RIGHT")):      # amplifier outputs: short, before routing
        p, n = s.pad(u, 9), s.pad(u, 10)
        s.track(f"{r}_P", "F", .3, p, (p[0] + 1.0, p[1] - .1)); s.track(f"{r}_P", "F", .5, (p[0] + 1.0, p[1] - .1), s.pad(fp, 1))
        s.track(f"{r}_N", "F", .3, n, (n[0] + .7, n[1]), (n[0] + 1.0, n[1] + .25)); s.track(f"{r}_N", "F", .5, (n[0] + 1.0, n[1] + .25), s.pad(fn, 1))
    for p in s.fp["J1"].Pads():
        if p.GetNumber() in ("A1", "A12", "B1", "B12"):
            p.SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_FULL)
    s.track("GND", "F", .3, s.pad("U3", 2), (40.55, 9.3)); s.via("GND", 40.55, 9.3)
    s.track("GND", "F", .3, s.pad("R3", 2), (45.1, 7.1)); s.via("GND", 45.1, 7.1)
    plane = [(.3, .3), (W - .3, .3), (W - .3, H - .3), (.3, H - .3)]
    if routing:
        s.no_vias_in_pads()
    s.zone("GND", "GND", "1" if routing else "F1B", plane, 0)     # when routing only the inner plane: every ground gets its own via
    s.zone("3V3", "+3V3", "2", [(.3, .3), (44.2, .3), (44.2, 16.0), (50.9, 16.0), (50.9, 19.2), (46.3, 19.2), (46.3, H - .3), (.3, H - .3)], 1)
    s.zone("5V", "+5V", "2", [(44.6, .3), (W - .3, .3), (W - .3, H - .3), (46.7, H - .3), (46.7, 36.2), (26.2, 36.2), (26.2, 23.4), (43.6, 23.4), (43.6, 27.0), (46.7, 27.0), (46.7, 19.6), (51.3, 19.6), (51.3, 15.6), (44.6, 15.6)], 2)
    for i, (x, y) in enumerate(HOLES):
        s.keepout(f"hole {i + 1}", [(x + 3.1 * a, y + 3.1 * b) for a, b in ((-1, -.42), (-.42, -1), (.42, -1), (1, -.42), (1, .42), (.42, 1), (-.42, 1), (-1, .42))], "F12B")
    return s


def stitching(s):
    """Ground vias placed after routing, where there is room: next to the antenna, around the edges, near the amplifiers."""
    from stitch import stitch
    return stitch(s, [(.9, y) for y in (12.6, 14.5, 16.5, 18.5, 20.5, 22.5, 24.5, 26.5, 28.2)], 2.4, (.9, .9, W - .9, H - .9), lambda x, y: min(x, W - x) + min(y, H - y) > 3)


def inside_area():
    """Where the silkscreen can go, in KiCad coordinates."""
    from shapely.geometry import box
    return box(100.4, 120.4 - H, 99.6 + W, 119.6)


def silkscreen(s):
    t = s.silk_text
    t("H-Buddy", 24.6, 44.1, 1.5); t("main v1.2", 24.6, 42.4, .9)
    t("RESET", 33.0, 44.9, 1.0); t("BOOT", 41.4, 44.9, 1.0)
    for x, n in zip((11.15, 13.69, 16.23, 18.77, 21.31, 23.85), ("GND", "TX", "RX", "EN", "BT", "3V3")):
        t(n, x, 52.0, .8)
    t("SPK L", 53.4, 47.4, .9); t("SPK R", 51.0, 34.6, .9)
    t("+", 55.6, 36.8, 1.2); t("-", 55.6, 46.2, 1.2); t("+", 55.6, 25.8, 1.2); t("-", 55.6, 35.4, 1.2)
    t("CONTROL CABLE", 33.0, 36.4, .9); t("1", 26.0, 24.3, 1.0)
    for r, n in TEST_POINTS.items():
        x, y = next((p.x, p.y) for p in PLACEMENTS if p.ref == r)
        t(TEST_NAMES[n], x, y + (1.5 if r not in ("TP11",) else 1.4), .8)
    t("USB-C 5V 3A", 31.4, 10.5, 1.0, back=True); t("H-Buddy main v1.2", 34, 27.5, 1.2, back=True)
    t("designed, never tested", 34, 25.3, 1.0, back=True); t("ANTENNA: no metal within 15 mm", 3.0, 27.5, .9, rot=90, back=True)
