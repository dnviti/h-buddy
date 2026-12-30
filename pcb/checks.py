#!/usr/bin/env python3
"""Checks independent from the programs that draw the boards.

They read the FINISHED files (.kicad_pcb, CSV, Gerber, drill) and compare them with the datasheets saved in checks/sources,
with ../prototype/components.json and with ../firmware/boards/s31/circuit.h. One line per check; at the first error the exit code is 1.
"""
import csv
import glob
import json
import math
import os
import re
import sys

import pcbnew
from shapely.geometry import Point, Polygon, box
from shapely.ops import unary_union

HERE = os.path.dirname(os.path.abspath(__file__))
SOURCES = os.path.join(HERE, "checks", "sources")
RESULTS = []


def ok(name, passed, detail=""):
    RESULTS.append((bool(passed), name, detail))
    print(f"  {'ok ' if passed else 'NO '} {name}{': ' + detail if detail else ''}")


def warning(name, detail):
    RESULTS.append((None, name, detail))
    print(f"  WARNING {name}: {detail}")


def skipped(name, detail):
    RESULTS.append(("skipped", name, detail))
    print(f"  --  {name}: {detail}")


def mm(v):
    return pcbnew.ToMM(v)


class Reading:
    """A board read back from the file: nets, pads, tracks."""

    def __init__(self, name, ox, oy):
        self.name, self.ox, self.oy = name, ox, oy
        self.b = pcbnew.LoadBoard(os.path.join(HERE, name, f"{name}.kicad_pcb"))
        self.pad, self.nets = {}, {}
        for f in self.b.GetFootprints():
            for p in f.Pads():
                if p.GetNumber():
                    n = p.GetNetname().lstrip("/")
                    self.pad.setdefault((f.GetReference(), p.GetNumber()), []).append((self.xy(p.GetPosition()), n, p))
                    self.nets.setdefault(n, set()).add((f.GetReference(), p.GetNumber()))

    def xy(self, v):
        return round(mm(v.x) - self.ox, 4), round(self.oy - mm(v.y), 4)

    def net(self, ref, n):
        return self.pad[(ref, str(n))][0][1]

    def val(self, ref):
        return self.b.FindFootprintByReference(ref).GetValue()

    def across(self, ref, n):
        """Net on the other side of a two-pin part."""
        return self.net(ref, "2" if str(n) == "1" else "1")

    def two_pole(self, net, prefix="R"):
        return [(r, n) for r, n in self.nets[net] if r.startswith(prefix) and r[len(prefix):].isdigit()]


def names(s):
    return [r for r, _ in s]


def module(P):
    print("\nESP32-S31-WROOM-1 module")
    d = json.load(open(os.path.join(SOURCES, "module_wroom1_pins.json"), encoding="utf-8"))
    pin = {n: v[0] for n, v in d["pins"].items()}
    second_reading = d["second_reading_table_3_2_WROOM_1U"]
    ok("table 3-1 complete and equal to table 3-2", len(pin) == 61 and all(pin[k] == v for k, v in second_reading.items()), f"61 pins, {len(second_reading)} read again")
    # drawing 11-1 of the datasheet (coordinates taken from the PDF paths) against the real pads, with the module upright
    drawing = json.load(open(os.path.join(SOURCES, "module_wroom1_land_pattern.json")))
    f = P.b.FindFootprintByReference("U1")
    c, a = f.GetPosition(), math.radians(f.GetOrientationDegrees())
    ours = []
    for p in f.Pads():
        q = p.GetPosition()
        x, y = mm(q.x - c.x), mm(q.y - c.y)
        w, h = mm(p.GetSize().x), mm(p.GetSize().y)
        ours.append((x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a) + 12.75, w, h, p.GetNumber()))
    err = max(min(math.dist(r[:2], m[:2]) + abs(r[2] - m[2]) + abs(r[3] - m[3]) for m in ours) for r in drawing)
    ok("69 pads as in drawing 11-1", len(ours) == len(drawing) == 69 and err < .02, f"maximum deviation {err:.3f} mm")
    # numbering: 1 top left, 14 bottom left, 15-26 at the bottom, 27-40 on the right from the bottom, 42 and 49 above the belly
    at = {m[4]: m[:2] for m in ours}
    order = at["1"] == min(ours, key=lambda m: (round(m[0]), m[1]))[:2] and at["14"][1] > at["1"][1] and at["15"][0] < 0 < at["26"][0] and at["27"][1] > at["40"][1] \
        and at["27"][0] > 8 and at["49"][0] < at["42"][0] and at["50"][1] < at["55"][1] and at["56"][1] > at["61"][1]
    ok("direction of the numbering (figure 3-1)", order)
    # expected GPIOs, written here by hand and not taken from the generator
    comp = json.load(open(os.path.join(HERE, "..", "prototype", "components.json"), encoding="utf-8"))["circuit"]["gpio"]
    fw = open(os.path.join(HERE, "..", "firmware", "boards", "s31", "circuit.h"), encoding="utf-8").read()
    fw = {k: int(v) for k, v in re.findall(r"constexpr int (\w+) = (\d+);", fw)}
    expected = {"PDM_CLK": (47, "PDM_CLK"), "MIC_A": (44, "MIC_SD_A"), "MIC_B": (42, "MIC_SD_B"), "BCLK": (48, "AUDIO_BCLK"), "WS": (46, "AUDIO_WS"),
           "AMP_DIN": (38, "AMP_DIN"), "BUTTON": (3, "BUTTON"), "LED": (1, "LED")}
    ok("GPIOs equal to components.json and to the firmware", all(comp[k] == g == fw[n] for k, (g, n) in expected.items()), ", ".join(f"{k} {g}" for k, (g, _) in expected.items()))
    num = {v: k for k, v in pin.items()}
    series = {"PDM_CLK": "PDM_CLK", "BCLK": "BCLK", "WS": "WS", "AMP_DIN": "AMP_DIN", "BUTTON": "BUTTON", "LED": "LED"}
    for k, (g, _) in expected.items():
        r = P.net("U1", num[f"IO{g}"])
        if k in series:
            ok(f"GPIO{g} (pin {num[f'IO{g}']}) → {k}", any(P.across(*x) == series[k] for x in P.two_pole(r)), f"net {r}, then a series resistor")
        else:
            ok(f"GPIO{g} (pin {num[f'IO{g}']}) → {k}", r == k and ("J2", {"MIC_A": "6", "MIC_B": "8"}[k]) in P.nets[r], "straight from the ribbon cable")
    ok("GPIO45, spare for BCLK, on the same net as GPIO48", P.net("U1", num["IO45"]) == P.net("U1", num["IO48"]))
    ok("USB Serial/JTAG: GPIO33 = D-, GPIO34 = D+", all(any(P.across(*x) == n for x in P.two_pole(P.net("U1", num[g]))) for g, n in (("IO33", "USB_DM_C"), ("IO34", "USB_DP_C"))))
    usb = {n: P.net("J1", n) for n in ("A6", "B6", "A7", "B7")}
    ok("USB socket: A6/B6 = D+, A7/B7 = D-, diodes in between", usb["A6"] == usb["B6"] == P.net("U2", 1) == P.net("U2", 6) == "USB_DP_C" and usb["A7"] == usb["B7"] == P.net("U2", 3) == P.net("U2", 4) == "USB_DM_C")
    ok("pins 3V3, EN, ground", P.net("U1", num["3V3"]) == "+3V3" and P.net("U1", num["EN"]) == "EN" and all(P.net("U1", n) == "GND" for n in pin if pin[n] == "GND"))
    used = {n for n in pin if not P.net("U1", n).startswith("unconnected")}
    ok("no other pin connected", used == {num[f"IO{g}"] for g in (47, 44, 42, 48, 45, 46, 38, 3, 1, 33, 34, 60, 61, 37)} | {num[x] for x in ("3V3", "EN", "TX0", "RX0")} | {n for n in pin if pin[n] == "GND"}, f"{len(used)} used, {61 - len(used)} free")

    print("\nBoot")
    for g, why in ((61, "high = starts from flash; BOOT button to ground"), (60, "high: with 61 low it enters download mode"), (37, "high = JTAG over USB")):
        r = P.net("U1", num[f"IO{g}"])
        pull_up = [x for x in P.two_pole(r) if P.across(*x) == "+3V3"]
        ok(f"GPIO{g} pulled up", len(pull_up) == 1 and P.val(pull_up[0][0]) == "10k" and not P.two_pole(r, "C"), f"{pull_up[0][0]} 10k, no capacitor; {why}")
    ok("GPIO36 free", P.net("U1", num["IO36"]).startswith("unconnected"), "pulled up inside the module (note 2 of the table)")
    ok("BOOT and RESET", P.net("SW2", 1) == P.net("U1", num["IO61"]) and P.net("SW1", 1) == "EN" and P.net("SW1", 2) == P.net("SW2", 2) == "GND")
    r6 = [x for x in P.two_pole("EN") if P.across(*x) == "+3V3"][0][0]
    c10 = [x for x in P.two_pole("EN", "C") if P.across(*x) == "GND"][0][0]
    ok("EN delay as specified by Espressif", P.val(r6) == "10k" and P.val(c10).startswith("1uF"), "10k × 1 µF = 10 ms")
    ok("service UART can be crossed over", P.net("U1", num["RX0"]) == P.net("J6", 3) and any(P.across(*x) == P.net("J6", 2) for x in P.two_pole(P.net("U1", num["TX0"]))), "J6: 1 GND, 2 TX, 3 RX, 4 EN, 5 BOOT, 6 3V3")


def audio(P, C):
    print("\nMicrophones and speakers")
    fw = open(os.path.join(HERE, "..", "firmware", "boards", "s31", "circuit.h"), encoding="utf-8").read()
    pos = [(float(a), float(b)) for a, b in re.findall(r"\{(-?[\d.]+)f, (-?[\d.]+)f\}", fw[fw.index("MICROPHONES_MM"):])]
    comp = json.load(open(os.path.join(HERE, "..", "prototype", "components.json"), encoding="utf-8"))["microphone"]["positions"]
    for i in range(4):
        ref = f"MK{i + 1}"
        f = C.b.FindFootprintByReference(ref)
        port_hole = [C.xy(p.GetPosition()) for p in f.Pads() if p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH][0]
        above = (-port_hole[0] + 0.0, port_hole[1])
        m = comp[f"M{i + 1}"]
        ok(f"M{i + 1}: sound port", math.dist(above, pos[i]) < .02 and math.dist(above, (m["x"], m["y"])) < .02, f"({above[0]:.2f}; {above[1]:.2f}) seen from above, {m['where']}")
        data, sel = ("DATA_A", "DATA_A", "DATA_B", "DATA_B")[i], {"GND": "GND", "VDD": "3V3_MIC"}[m["SELECT"]]
        ok(f"M{i + 1}: pins (table 9)", [C.net(ref, n) for n in range(1, 6)] == [data, "3V3_MIC", "PDM_CLK", sel, "GND"], f"1 {data}, 2 VDD, 3 clock, 4 SELECT to {sel}, 5 ground")
    ok("data A and B from the microphone to the cable", all(any(C.across(*x) == b for x in C.two_pole(a)) for a, b in (("DATA_A", "MIC_A"), ("DATA_B", "MIC_B"))), "47 Ω in series")
    cable = {str(n): (P.net("J2", n), C.net("J1", n)) for n in range(1, 11)}
    ok("ribbon cable: same nets on the two boards", all(a == b for a, b in cable.values()), ", ".join(f"{n} {a}" for n, (a, _) in cable.items()))
    ok("data A and B straight from the cable to the ESP32", P.nets["MIC_A"] == {("J2", "6"), ("U1", "30"), ("TP2", "1")} and P.nets["MIC_B"] == {("J2", "8"), ("U1", "28"), ("TP3", "1")}, "nothing else on the two wires, only a test point")
    ok("lights idle during boot", any(P.across(*x) == "GND" for x in P.two_pole("LED") if P.val(x[0]).startswith("100k")), "R27, 100k to ground")
    for u in ("U5", "U6"):
        v = [P.xy(t.GetPosition()) for t in P.b.GetTracks() if isinstance(t, pcbnew.PCB_VIA) and t.GetNetname() == "GND"]
        ok(f"{u}: ground vias under the chip", sum(max(abs(x - P.pad[(u, "17")][0][0][0]), abs(y - P.pad[(u, "17")][0][0][1])) < .6 for x, y in v) >= 2)
    for u, sd, r, lim in (("U5", "left", 10, (1.5, 5.5)), ("U6", "right", 220, (.825, 1.245))):
        v = [3.3 * p / (r + p) for p in (92, 100, 108)]
        rs = [x[0] for x in P.two_pole(P.net(u, 4))][0]
        ok(f"{u}: channel {sd}", P.val(rs).startswith(f"{r}k") and lim[0] < min(v) and max(v) < lim[1], f"SD_MODE {v[1]:.2f} V ({min(v):.2f}–{max(v):.2f}), allowed {lim[0]}–{lim[1]}")
        ok(f"{u}: signals and power", [P.net(u, n) for n in (1, 14, 16, 7, 8, 3, 11, 15, 17)] == ["AMP_DIN", "WS", "BCLK", "+5V", "+5V", "GND", "GND", "GND", "GND"])
    ok("speakers: + on OUTP, - on OUTN, correct channels", all(P.across(fb, 1) == P.net(j, n) and P.net(fb, 1) == P.net(u, o) for fb, u, o, j, n in
                                                        (("FB1", "U5", 9, "J4", 1), ("FB2", "U5", 10, "J4", 2), ("FB3", "U6", 9, "J5", 1), ("FB4", "U6", 10, "J5", 2))), "J4 left, J5 right")
    ok("6 dB gain with R25", P.net("U5", 2) == P.net("U6", 2) and P.val("R25") == "0" and "+5V" in (P.net("R25", 1), P.net("R25", 2)))
    chain = [C.net(f"LED{i}", 2) == (C.net("R3", 2) if i == 1 else C.net(f"LED{i - 1}", 4)) and C.net(f"LED{i}", 1) == "GND" and C.net(f"LED{i}", 3) == "+5V" for i in range(1, 13)]
    ok("twelve lights in a chain", all(chain), "1 ground, 2 input, 3 5 V, 4 output (OPSCO datasheet)")
    ok("level shifter of the lights", [C.net("U2", n) for n in (2, 3, 4, 5)] == ["LED", "GND", "LED_5V", "+5V"], "from 3.3 to 5 V: input high from 2.0 V, the lights ask for 3.25 V")
    ok("microphone regulator", [C.net("U1", n) for n in (1, 2, 3, 5)] == ["+5V", "GND", "+5V", "3V3_MIC"])
    ok("button to ground, pulled up on the main board", {C.net("SW1", 1), C.net("SW1", 2)} == {"BUTTON", "GND"} and any(P.across(*x) == "+3V3" for x in P.two_pole("BUTTON_ESP")))


def power(P, C):
    print("\nPower, currents, heat")
    ok("CC1 and CC2: one 5.1k resistor each", all(len(P.two_pole(n)) == 1 and P.val(P.two_pole(n)[0][0]) == "5.1k" and P.across(*P.two_pole(n)[0]) == "GND" for n in ("CC1", "CC2")))
    ok("U3 (TPS2553)", [P.net("U3", n) for n in (1, 2, 3, 5, 6)] == ["VBUS", "GND", "VBUS", "ILIM", "+5V"] and P.val(P.two_pole("ILIM")[0][0]).startswith("15k"), "limit 1.61–1.80 A with 15k (datasheet)")
    ok("U4 (TLV62569)", [P.net("U4", n) for n in range(1, 6)] == ["+5V", "GND", "SW", "+5V", "FB"])
    v = [.588 * (1 + 100 * .99 / (22 * 1.01)), .6 * (1 + 100 / 22), .612 * (1 + 100 * 1.01 / (22 * .99))]
    ok("voltage at 3.3 V", 3.0 < v[0] and v[2] < 3.6 and P.val([x for x in P.two_pole("FB") if P.across(*x) == "GND"][0][0]).startswith("22k"), f"{v[1]:.2f} V ({v[0]:.2f}–{v[2]:.2f}); the module accepts 3.0–3.6")
    ok("TVS the right way round", P.net("D1", 1) == "VBUS" and P.net("D1", 2) == "GND", "cathode (1) on the 5 V")
    ok("large capacitor the right way round", P.net("C3", 1) == "+5V" and P.net("C3", 2) == "GND", "+ (1) on the 5 V")
    cv = sum({"1": 1, "22": 22, "100n": .1}.get(re.match(r"\d+(?:n)?", P.val(r)).group(0), 0) for r in {x for x, _ in P.nets["VBUS"]} if r[0] == "C")
    ok("capacitance directly on the USB socket ≤ 10 µF", cv <= 10, f"{cv:g} µF")
    esp33 = .6
    speakers, leds = 2 * .81 / .85, 12 * .036
    i5 = speakers / 5 + esp33 * 3.33 / .9 / 5 + leds + .01
    ok("maximum current below the limit of U3", i5 < 1.61, f"speakers {speakers / 5:.2f} + module {esp33 * 3.33 / .9 / 5:.2f} + all lights white {leds:.2f} = {i5:.2f} A out of 1.61")
    heat = {"U3": (i5 ** 2 * .135, 182), "U4": (esp33 * 3.33 * .11, 188), "U5": (.81 * .15 + .012, 48)}
    ok("temperatures at 45 °C in the case", all(45 + p * r < 105 for p, r in heat.values()), ", ".join(f"{u} {45 + p * r:.0f} °C" for u, (p, r) in heat.items()))

    def capacity(w, dt=20, outer=True):      # IPC-2221, 35 µm copper
        return (.048 if outer else .024) * dt ** .44 * (w / .0254 * 1.378) ** .725
    for S, net, i in ((P, "LEFT_P_F", .32), (P, "RIGHT_N_F", .32), (C, "+5V", .45), (C, "3V3_MIC", .01)):
        w = min(mm(t.GetWidth()) for t in S.b.GetTracks() if not isinstance(t, pcbnew.PCB_VIA) and t.GetNetname().lstrip("/") == net)
        ok(f"{S.name}: narrowest track of {net}", capacity(w) > i, f"{w:.2f} mm carries {capacity(w):.1f} A, load {i}")
    w = [mm(t.GetWidth()) for t in P.b.GetTracks() if not isinstance(t, pcbnew.PCB_VIA) and t.GetNetname() == "+5V"]
    nv = len([t for t in P.b.GetTracks() if isinstance(t, pcbnew.PCB_VIA) and t.GetNetname() == "+5V"])
    ok("5 V on the inner plane", nv >= 8 and capacity(min(w)) > .45, f"{nv} vias to In2, narrowest track {min(w):.2f} mm = {capacity(min(w)):.1f} A")
    limits = [(P, "U1", "2", "GND", 5.5, "100nF"), (P, "U1", "2", "GND", 8, "22uF"), (P, "U4", "4", "GND", 4.0, "22uF"), (P, "U4", "4", "GND", 2.0, "100nF"), (P, "U3", "1", "GND", 6.5, "1uF"),
              (P, "U5", "7", "GND", 3.0, "100nF"), (P, "U6", "7", "GND", 3.0, "100nF"), (P, "U5", "7", "GND", 5.5, "22uF"), (P, "U6", "7", "GND", 5.5, "22uF"),
              (C, "U1", "1", "GND", 5, "1uF"), (C, "U1", "5", "GND", 6, "22uF"), (C, "U2", "5", "GND", 6, "100nF"),
              *((C, f"MK{i}", "2", "GND", 3.2, "1uF") for i in range(1, 5)), *((C, f"LED{i}", "3", "GND", 5.2, "100nF") for i in range(1, 13))]
    bad, worst = [], 0
    for S, u, n, _, lim, val in limits:
        p, r = S.pad[(u, n)][0][0], S.net(u, n)
        d = min((math.dist(p, S.pad[(c, k)][0][0]) for c, k in S.two_pole(r, "C") if S.val(c).startswith(val)), default=99)
        worst = max(worst, d / lim)
        if d > lim:
            bad.append(f"{S.name} {u}.{n} {val} at {d:.1f} mm (max {lim})")
    z = next(z for z in P.b.Zones() if z.GetZoneName() == "5V output").GetFilledPolysList(pcbnew.F_Cu)
    islands = [Polygon([(mm(z.Outline(k).CPoint(i).x), mm(z.Outline(k).CPoint(i).y)) for i in range(z.Outline(k).PointCount())]).buffer(0) for k in range(z.OutlineCount())]
    at = [[k for k, g in enumerate(islands) if g.distance(Point(*(mm(v) for v in P.b.FindFootprintByReference(r).FindPadByNumber(n).GetPosition()))) < .01] for r, n in (("U3", "6"), ("C3", "1"), ("C4", "1"), ("U4", "4"))]
    ok("5 V in a single piece of copper from U3 to the converter", all(at) and len({k[0] for k in at}) == 1, "U3, C3, C4, U4")
    ok("capacitors close to every supply pin", not bad, "; ".join(bad) or f"{len(limits)} pairs, the farthest at {worst * 100:.0f}% of its limit")


def levels():
    print("\nLevels and edges")
    ok("ESP32 → amplifiers", .8 * 3.23 > 1.3, "output high ≥ 2.58 V, the MAX98357A asks for 1.3 V")
    ok("ESP32 → microphone clock", .8 * 3.23 > .65 * 3.37 and 3.43 <= 3.23 + .3, "output high ≥ 2.58 V, threshold 0.65 × VDD = 2.19 V; never more than 0.3 V above the microphone supply")
    warning("microphones → ESP32", "Infineon guarantees 0.7 × VDD = 2.3 V, Espressif asks for 0.75 × VDD = 2.5 V: in practice the output gets close to 3.3 V, but it must be measured (README, risks)")
    c = 4 * 5 + 20 + 30
    ok("PDM clock edge within 13 ns", 2.2 * 47 * c * 1e-3 < 13, f"47 Ω × {c} pF (4 microphones, 20 cm cable, tracks: estimate) = {2.2 * 47 * c * 1e-3:.1f} ns")


def geometry(P, C):
    print("\nFootprints, antenna, mechanics")
    def pads_of(S, ref):
        return [(n, *S.xy(p.GetPosition()), mm(p.GetSize().x), mm(p.GetSize().y)) for (r, n), v in S.pad.items() if r == ref for _, _, p in v]
    f = C.b.FindFootprintByReference("MK1")
    dr = [mm(p.GetDrillSize().x) for p in f.Pads() if p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH][0]
    q = {n: (x, y) for n, x, y, *_ in pads_of(C, "MK1") if n != "5"}
    port = [C.xy(p.GetPosition()) for p in f.Pads() if p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH][0]
    expected = {"1": (-2.18, .85), "2": (-1.48, .85), "3": (-2.18, -.85), "4": (-1.48, -.85)}     # fig. 13: 0.68 + 0.8 + 0.7 from the port, 1.7 between the rows
    ok("microphone against Infineon figure 13", all(math.dist((q[n][0] - port[0], q[n][1] - port[1]), a) < .01 for n, a in expected.items()) and .6 < dr <= .8, f"port {dr:.2f} mm (0.8 recommended; the capsule has 0.6)")
    u = {n: (x - 31.4, y) for n, x, y, *_ in pads_of(P, "J1") if n != "SH"}
    ok("USB-C against the HRO drawing", all(abs(u[a][0] - x) < .06 for a, x in (("A1", -3.2), ("A4", -2.4), ("B8", -1.75), ("A5", -1.25), ("B7", -.75), ("A6", -.25), ("A7", .25), ("B6", .75), ("A8", 1.25), ("B5", 1.75), ("A9", 2.4), ("A12", 3.2))), "order and pitch of the 12 contacts")
    a = {n: (x, y) for n, x, y, *_ in pads_of(P, "U5")}
    ok("MAX98357A, TQFN 3 × 3 pitch 0.5", abs(math.dist(a["1"], a["4"]) - 1.5) < .01 and abs(a["1"][0] - a["12"][0]) > 2.8 and a["1"][1] > a["4"][1] and a["5"][0] < a["8"][0])
    i = {n: (x, y) for n, x, y, *_ in pads_of(P, "J2")}
    ok("2×5 connector against the XFCN drawing", abs(math.dist(i["1"], i["9"]) - 10.16) < .01 and abs(math.dist(i["1"], i["2"]) - 6.5) < .01, "pitch 2.54, pads 4.0 × 1.1 over 10.5 mm")
    # antenna: 6 mm outside the board, from the centre of the module
    u1 = P.b.FindFootprintByReference("U1")
    cx, cy = P.xy(u1.GetPosition())
    ok("antenna entirely outside the board", u1.GetOrientationDegrees() == 90 and cx - 12.75 + 6 <= .001, f"x from {cx - 12.75:.2f} to {cx - 6.75:.2f}, y from {cy - 9:.1f} to {cy + 9:.1f}; same place as on the CoreBoard")
    screws = [(x, y) for x, y in ((3.5, 51.5), (61.5, 3.5), (61.5, 51.5))]
    d = min(max(0, math.hypot(max(0, x - 0), max(0, y - (cy + 9), (cy - 9) - y))) for x, y in screws)
    ok("metal screws at least 15 mm from the antenna", d >= 15, f"{d:.1f} mm; the plastic peg goes in the hole (3.5; 3.5)")
    comp = json.load(open(os.path.join(HERE, "..", "prototype", "components.json"), encoding="utf-8"))["coreboard"]
    holes = sorted(P.xy(f.GetPosition()) for f in P.b.GetFootprints() if f.GetReference().startswith("H"))
    bb = P.b.GetBoardEdgesBoundingBox()
    ok("outline and holes of the CoreBoard", holes == sorted(tuple(c) for c in comp["holes"]["centers"]) and abs(mm(bb.GetWidth()) - .1 - comp["width"]) < .01 and abs(mm(bb.GetHeight()) - .1 - comp["height"]) < .01, f"{comp['width']} × {comp['height']} mm, holes Ø 2.7")
    ok("USB-C socket where it was", abs(P.xy(P.b.FindFootprintByReference("J1").GetPosition())[0] - comp["usb_c"]["sockets"]["UART"]) < .01)
    # around the mounting holes and the sound ports
    for S, r in ((P, 3.0), (C, 3.5)):
        bad = []
        for f in S.b.GetFootprints():
            if not f.GetReference().startswith("H"):
                continue
            z = Point(S.xy(f.GetPosition())).buffer(r)
            for g in S.b.GetFootprints():
                for p in g.Pads():
                    b = p.GetBoundingBox()
                    x0, y1 = S.xy(pcbnew.VECTOR2I(b.GetLeft(), b.GetTop())); x1, y0 = S.xy(pcbnew.VECTOR2I(b.GetRight(), b.GetBottom()))
                    if g is not f and g.GetReference() != f.GetReference() and z.intersects(box(x0, y0, x1, y1)):
                        bad.append(f"{f.GetReference()}/{g.GetReference()}")
        ok(f"{S.name}: nothing around the mounting holes", not bad, f"radius {r} mm" + ("; " + ", ".join(set(bad)) if bad else ""))
    vias = [C.xy(t.GetPosition()) for t in C.b.GetTracks() if isinstance(t, pcbnew.PCB_VIA)]
    sound = [(-35, 0), (35, 0), (0, 35), (0, -35)]
    ok("top face flat around the microphones", min(math.dist(v, s) for v in vias for s in sound) >= 4.5 and not any(
        d.GetLayer() == pcbnew.B_SilkS and min(math.dist(C.xy(d.GetPosition()), s) for s in sound) < 4.5 for d in C.b.GetDrawings()), "no via or text within 4.5 mm")
    above = [f.GetReference() for f in C.b.GetFootprints() if f.IsFlipped()]
    ok("only the button on the other face, in the centre", above == ["SW1"] and max(math.dist((0, 0), C.xy(p.GetPosition())) for p in C.b.FindFootprintByReference("SW1").Pads()) < 7.5)
    courtyards = {}
    for S in (P, C):
        for g in S.b.GetFootprints():
            ps = g.GetCourtyard(pcbnew.B_CrtYd if g.IsFlipped() else pcbnew.F_CrtYd)
            if ps.OutlineCount():
                o = ps.Outline(0)
                courtyards[(S.name, g.IsFlipped(), g.GetReference())] = Polygon([(mm(o.CPoint(k).x), mm(o.CPoint(k).y)) for k in range(o.PointCount())])
    k = list(courtyards)
    ok("no part on top of another", not [1 for a in range(len(k)) for b in range(a) if k[a][:2] == k[b][:2] and courtyards[k[a]].intersection(courtyards[k[b]]).area > 1e-6], f"{len(k)} courtyards")
    for S in (P, C):
        paste = unary_union([box(*(mm(v) for v in (b.GetLeft(), b.GetTop(), b.GetRight(), b.GetBottom()))) for g in S.b.GetFootprints() for p in g.Pads()
                             if p.IsOnLayer(pcbnew.F_Paste) for b in [p.GetBoundingBox()]])
        inside = [S.xy(t.GetPosition()) for t in S.b.GetTracks() if isinstance(t, pcbnew.PCB_VIA) and paste.intersects(Point(mm(t.GetPosition().x), mm(t.GetPosition().y)).buffer(.15))]
        ok(f"{S.name}: no via hole under the paste", not inside, str(inside[:4]) if inside else f"{sum(isinstance(t, pcbnew.PCB_VIA) for t in S.b.GetTracks())} vias")
    planes = [t for t in P.b.GetTracks() if not isinstance(t, pcbnew.PCB_VIA) and t.GetLayer() in (pcbnew.In1_Cu, pcbnew.In2_Cu)]
    ok("inner planes without tracks", not planes, "In1 is solid ground under USB and signals")


def impedance():
    """USB pair: two lines 0.50 wide above the plane, stackup JLC04161H-7628. 2D finite differences, with solder mask."""
    import numpy as np
    from scipy.sparse import csr_matrix
    from scipy.sparse.linalg import spsolve
    print("\nUSB")
    h, t, w, s, er, em, tm = .2104, .035, .50, 1.4, 4.4, 3.8, .02
    d = .0175
    nx, ny = int(4.6 / d), int(1.6 / d)
    x = (np.arange(nx) + .5) * d - 2.3
    y = np.arange(ny) * d
    X, Y = np.meshgrid(x, y)

    def cap(eps):
        cond = (np.abs(np.abs(X) - (s + w) / 2) <= w / 2) & (Y >= h - 1e-9) & (Y <= h + t + 1e-9)
        V = np.where(cond, np.sign(X), 0.0)
        fixed = cond | (Y == 0) | (np.arange(ny)[:, None] == ny - 1) | (np.arange(nx)[None, :] == 0) | (np.arange(nx)[None, :] == nx - 1)
        n = nx * ny
        I = np.arange(n).reshape(ny, nx)
        R, Cc, D, diag = [], [], [], np.zeros(n)
        for a, b, ea in ((I[:, :-1], I[:, 1:], (eps[:, :-1] + eps[:, 1:]) / 2), (I[:-1], I[1:], (eps[:-1] + eps[1:]) / 2)):
            a, b, ea = a.ravel(), b.ravel(), ea.ravel()
            R += [a, b]; Cc += [b, a]; D += [-ea, -ea]
            np.add.at(diag, a, ea); np.add.at(diag, b, ea)
        A = csr_matrix((np.concatenate(D + [diag]), (np.concatenate(R + [np.arange(n)]), np.concatenate(Cc + [np.arange(n)]))), shape=(n, n))
        v, lib = V.ravel(), ~fixed.ravel()
        v[lib] = spsolve(A[lib][:, lib].tocsc(), -(A[lib][:, ~lib] @ v[~lib]))
        return float(v @ (A @ v)) / 4 * 8.854e-12        # energy with ±1 V: differential C = 2W/V², V = 2
    air = np.ones((ny, nx))
    e = np.where(Y < h - 1e-9, er, 1.0)
    track = np.abs(np.abs(X) - (s + w) / 2) <= w / 2
    e = np.where((Y >= h - 1e-9) & (Y < np.where(track, h + t + tm, h + tm)), em, e)
    c0, c1 = cap(air), cap(e)
    z = 1 / (299792458 * math.sqrt(c0 * c1))
    ok("differential impedance", 81 <= z <= 99, f"{z:.0f} Ω (90 ± 10%); tracks of 0.50 mm, 0.21 mm above ground")
    return z


def production(P, C):
    print("\nFiles for the manufacturer")
    data_file = os.path.join(SOURCES, "jlcpcb_footprints.json")      # cannot be redistributed: whoever has their own copy puts it here
    J = json.load(open(data_file, encoding="utf-8"))["parts"] if os.path.exists(data_file) else None
    swap = {"C2286": {"1": "2", "2": "1"}, "C165948": {"A1B12": "A1", "B1A12": "B1", "A4B9": "A4", "B4A9": "B4"}, "C5563886": {"5": None}}
    symmetric = {"C318884"}
    for S in (P, C):
        dest = os.path.join(HERE, "production", S.name)
        bom = list(csv.DictReader(open(f"{dest}/bom_jlcpcb.csv", encoding="utf-8")))
        cpl = {r["Designator"]: r for r in csv.DictReader(open(f"{dest}/cpl_jlcpcb.csv"))}
        cpw = {r["Designator"]: r for r in csv.DictReader(open(f"{dest}/cpl_pcbway.csv"))}
        bpw = list(csv.DictReader(open(f"{dest}/bom_pcbway.csv", encoding="utf-8")))
        mounted = {f.GetReference() for f in S.b.GetFootprints() if not f.IsExcludedFromBOM()}
        refs = [r for b in bom for r in b["Designator"].split(",")]
        by_hand = mounted - set(refs)
        ok(f"{S.name}: BOM, CPL and board have the same parts", set(refs) == set(cpl) and len(refs) == len(set(refs)) and set(cpw) == mounted == {r for b in bpw for r in b["Designator"].split(",")}
           and by_hand <= {"SW1"}, f"{len(bom)} lines, {len(refs)} parts" + (f"; by hand: {', '.join(by_hand)}" if by_hand else ""))
        deviation, seen = 0, 0
        for b in bom if J is not None else ():
            cod = b["JLCPCB Part #"]
            if cod not in J:
                continue
            part, m = J[cod]["pads"], swap.get(cod, {})
            cx = (min(x - w / 2 for _, x, _, w, _ in part) + max(x + w / 2 for _, x, _, w, _ in part)) / 2
            cy = (min(y - h / 2 for _, _, y, _, h in part) + max(y + h / 2 for _, _, y, _, h in part)) / 2
            for r in b["Designator"].split(","):
                q = cpl[r]
                a = math.radians(float(q["Rotation"]))
                X, Y = float(q["Mid X"][:-2]), float(q["Mid Y"][:-2])
                for n, x, y, *_ in part:
                    n = m.get(n, n)
                    if n is None or (r, n) not in S.pad and cod not in symmetric:
                        continue        # mounting tabs with another name
                    u, v = x - cx, -(y - cy)
                    p = (X + u * math.cos(a) - v * math.sin(a), Y + u * math.sin(a) + v * math.cos(a))
                    all_pads = [z[0] for (rr, _), l in S.pad.items() if rr == r for z in l] if cod in symmetric else [z[0] for z in S.pad[(r, n)]]
                    deviation = max(deviation, min(math.dist(p, z) for z in all_pads))
                seen += 1
        text = f"{S.name}: every CPL part lands on its pads, pin by pin"
        if J is None:
            skipped(text, "skipped: JLCPCB data cannot be redistributed")
        else:
            ok(text, deviation < .35, f"{seen} parts with the JLCPCB footprint, maximum deviation {deviation:.2f} mm")
        g = sorted(os.path.basename(f) for f in glob.glob(f"{dest}/gerber/*"))
        layers = 4 if S.name == "main" else 2
        ok(f"{S.name}: complete Gerbers", len([x for x in g if "_Cu." in x]) == layers and all(any(k in x for x in g) for k in ("F_Mask", "B_Mask", "F_Paste", "F_Silk", "B_Silk", "Edge_Cuts", "-PTH.drl", "-NPTH.drl")), f"{len(g)} files")
        diam = {}
        for x in g:
            if x.endswith(".drl"):
                t = open(f"{dest}/gerber/{x}").read()
                for n, dd in re.findall(r"^T(\d+)C([\d.]+)", t, re.M):
                    diam[float(dd)] = diam.get(float(dd), 0) + len(re.findall(rf"^T{n}\n((?:[XYG].*\n)+)", t, re.M) and re.findall(rf"^T{n}\n((?:[XYG].*\n)+)", t, re.M)[0].splitlines())
        ok(f"{S.name}: holes of 0.30 mm and up", min(diam) >= .3, ", ".join(f"Ø {k:g} × {v}" for k, v in sorted(diam.items())))


def run_all():
    RESULTS.clear()
    P, C = Reading("main", 100, 120), Reading("control", 100, 100)
    module(P); audio(P, C); power(P, C); levels(); geometry(P, C); impedance(); production(P, C)
    no, warnings, skips = ([e for e in RESULTS if e[0] is v] for v in (False, None, "skipped"))
    print(f"\n{len(RESULTS) - len(no) - len(warnings) - len(skips)} checks passed, {len(no)} failed, {len(warnings)} to keep an eye on, {len(skips)} skipped")
    with open(os.path.join(HERE, "checks", "result.txt"), "w", encoding="utf-8") as f:
        f.write("".join(f"{'skipped' if v == 'skipped' else 'WARNING' if v is None else 'ok' if v else 'NO'}\t{n}\t{d}\n" for v, n, d in RESULTS))
    if no:
        raise SystemExit(1)


if __name__ == "__main__":
    run_all()
