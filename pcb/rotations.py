"""Rotation and centre for the JLCPCB CPL.

JLCPCB places each part with its OWN footprint, which is often rotated with respect to the KiCad one. Here the two footprints are compared
pad by pad (same number, or same function): this gives how far the JLCPCB one is rotated and where its centre falls.
If no rotation matches, the program stops.

The JLCPCB footprints cannot be redistributed and are not here: without checks/sources/jlcpcb_footprints.json the comparison is skipped
and cpl_jlcpcb.csv stays the approved one (README.md, "The JLCPCB footprints").
"""
import functools
import json
import math
import os

import pcbnew

import common

DATA_FILE = os.path.join(common.HERE, "checks", "sources", "jlcpcb_footprints.json")
SKIPPED = "skipped: JLCPCB data cannot be redistributed"
J = json.load(open(DATA_FILE, encoding="utf-8"))["parts"] if os.path.exists(DATA_FILE) else None
if J is None:
    print(f"  rotations for JLCPCB {SKIPPED}; cpl_jlcpcb.csv stays the approved one")
# different numbers, same function: {code: {JLCPCB number: our number}}
SWAP = {"C2286": {"1": "2", "2": "1"},                                        # LED: 1 = anode for them, 1 = cathode for us
          "C5563886": {"5": "-"},                                               # ring ground: for them the centre is the hole, for us a point on the edge
          "C165948": {"A1B12": "A1", "B1A12": "B1", "A4B9": "A4", "B4A9": "B4"}}
# parts without a direction: only the positions count
NO_DIRECTION = {"C318884", "C87494"}
TOLERANCE = 0.6    # mm: the pads may be longer or shorter, but not elsewhere


def _ours(footprint):
    lib, name = footprint.split(":")
    f = pcbnew.FootprintLoad(common.PRETTY if lib == "h-buddy" else f"{common.KFP}/{lib}.pretty", name)
    out = {}
    for p in f.Pads():
        if p.GetNumber() and p.GetAttribute() != pcbnew.PAD_ATTRIB_NPTH:
            q = p.GetPosition()
            out.setdefault(p.GetNumber(), []).append((pcbnew.ToMM(q.x), pcbnew.ToMM(q.y)))
    return out


@functools.lru_cache(None)
def comparison(lcsc, footprint):
    """(degrees counterclockwise, dx, dy, maximum deviation, pads compared); dx, dy = centre of the bounding box in the system of our footprint, y up."""
    ours, theirs, c = _ours(footprint), J[lcsc]["pads"], SWAP.get(lcsc, {})
    best = []
    for g in (0, 90, 180, 270):
        s, k = round(math.sin(math.radians(g))), round(math.cos(math.radians(g)))
        pairs = []
        for n, x, y, *_ in theirs:
            a = (x * k + y * s, -x * s + y * k)       # counterclockwise on the screen, y down
            if lcsc in NO_DIRECTION:
                every = [q for v in ours.values() for q in v]
                pairs.append((a, min(every, key=lambda q: math.dist(a, _rel(q, every)))))
            elif len(ours.get(c.get(n, n), [])) == 1:
                pairs.append((a, ours[c.get(n, n)][0]))
        dx = sum(q[0] - a[0] for a, q in pairs) / len(pairs)
        dy = sum(q[1] - a[1] for a, q in pairs) / len(pairs)
        err = max(math.hypot(q[0] - a[0] - dx, q[1] - a[1] - dy) for a, q in pairs)
        best.append((round(err, 3), g, round(dx, 3), round(-dy, 3), len(pairs)))
    best.sort()
    err, g, dx, dy, n = best[0]
    if err > TOLERANCE or n < 2:
        raise SystemExit(f"{lcsc} / {footprint}: no rotation matches {best}")
    # the JLCPCB "Mid X/Y" is the centre of the bounding box of the pads, not the origin of the drawing
    cx = (min(x - w / 2 for _, x, _, w, _ in theirs) + max(x + w / 2 for _, x, _, w, _ in theirs)) / 2
    cy = -(min(y - h / 2 for _, _, y, _, h in theirs) + max(y + h / 2 for _, _, y, _, h in theirs)) / 2
    s, k = math.sin(math.radians(g)), math.cos(math.radians(g))
    return g, round(dx + cx * k - cy * s, 3), round(dy + cx * s + cy * k, 3), err, n


def _rel(q, every):
    cx, cy = (sum(p[i] for p in every) / len(every) for i in (0, 1))
    return q[0] - cx, q[1] - cy


def correction(p):
    if p.part.lcsc not in J:       # ESP32 module: JLCPCB does not publish the footprint, the datasheet one applies
        if "WROOM" not in p.part.mpn and not p.part.footprint.startswith(("Resistor_SMD", "Capacitor_SMD")):
            raise SystemExit(f"{p.ref}: JLCPCB footprint missing for {p.part.lcsc}")
        return p.x, p.y, p.rot % 360
    g, dx, dy, *_ = comparison(p.part.lcsc, p.part.footprint)
    a = math.radians(p.rot)
    return p.x + dx * math.cos(a) - dy * math.sin(a), p.y + dx * math.sin(a) + dy * math.cos(a), (p.rot + g) % 360
