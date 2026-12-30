#!/usr/bin/env python3
"""Estimate for N boards assembled by JLCPCB, "Standard" type, one side. Part prices in parts.py (jlcpcb.com, 30 December 2026).

Fees: jlcpcb.com/help/article/pcb-assembly-price, read on 30 December 2026. Bare boards: JLCPCB quotes for similar sizes
(72 × 56 mm, ENIG: 4 layers $25.10, 2 layers $19.10), December 2026. Shipping, VAT and customs are not included.
"""
import sys

import pcbnew

import common as c
import control
import main

SETUP, STENCIL, LOADING, JOINT = 25.56, 8.21, 1.53, .0016
BARE = {"main": 25.10, "control": 19.10}


def estimate(m, n):
    excluded = getattr(m, "BY_HAND_JLC", ())
    p = [x for x in m.PLACEMENTS if x.part.category != "Mechanical" and x.ref not in excluded]
    parts_cost = n * sum(x.part.price for x in p)
    types = len({x.part for x in p})
    b = pcbnew.LoadBoard(f"{c.HERE}/{m.NAME}/{m.NAME}.kicad_pcb")
    joints = n * sum(1 for x in p for z in b.FindFootprintByReference(x.ref).Pads() if z.GetNumber() and z.GetAttribute() != pcbnew.PAD_ATTRIB_NPTH)
    v = {"bare boards, ENIG": BARE[m.NAME], "setup and stencil": SETUP + STENCIL, f"loading of {types} part types": types * LOADING,
         f"{joints} solder joints": joints * JOINT, f"components ({len(p)} per board)": parts_cost}
    return v


if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 5
    total = 0
    for m in (main, control):
        v = estimate(m, n)
        print(f"\n{m.NAME}, {n} pieces")
        for k, x in v.items():
            print(f"  {k:<45}{x:>9.2f} $")
        print(f"  {'total':<45}{sum(v.values()):>9.2f} $")
        total += sum(v.values())
    print(f"\nAll: {total:.0f} $, that is {total / n:.0f} $ per speaker (plus shipping, VAT and customs)")
