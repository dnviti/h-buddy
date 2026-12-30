#!/usr/bin/env python3
"""Rebuilds everything from scratch: libraries, schematics, boards, files for JLCPCB and PCBWay, drawings, STEP. Stops at the first ERC, DRC or check error.

    python3 generate.py              everything, with the traces saved in tracks_*.json
    python3 generate.py --route      redoes the traces too (needs FREEROUTING_JAR), then everything else
    python3 generate.py --export     Gerbers and drawings from the boards as they are, without rebuilding them
    python3 generate.py --trial      only schematics, boards and ERC/DRC
    python3 generate.py main ...     a single board
"""
import json
import os
import subprocess
import sys

import common as c
import control
import library
import main


def export(m, sch, pcb):
    dest = os.path.join(c.HERE, "production", m.NAME)
    os.makedirs(dest, exist_ok=True)
    c.gerber(pcb, dest, m.LAYERS)
    import deliver
    deliver.drawings(m, sch, pcb)


def one(m, route, trial):
    folder = os.path.join(c.HERE, m.NAME)
    os.makedirs(folder, exist_ok=True)
    sch = m.schematic(folder)
    c.project(folder, m.NAME, m.CLASSES, m.ASSIGN, getattr(m, "RULES", {}))
    nets = c.nets_from_schematic(sch)
    pcb = os.path.join(folder, f"{m.NAME}.kicad_pcb")
    traces_file = os.path.join(c.HERE, f"tracks_{m.NAME}.json")
    if route:
        m.board(nets, True).save(folder, m.STACKUP)
        import pcbnew
        s = m.board(nets, True)
        s.b = pcbnew.LoadBoard(pcb)         # read again with the net classes of the project
        s.fp = {f.GetReference(): f for f in s.b.GetFootprints()}
        s.fill()
        t = c.route(s, folder)
        with open(traces_file, "w") as f:
            f.write("[\n" + ",\n".join(json.dumps(r) for r in t) + "\n]\n")
    s = m.board(nets)
    t = json.load(open(traces_file))
    c.apply(s, t)
    m.silkscreen(s)
    if route:        # the ground vias avoid the silkscreen text: they are decided here and then stay put, even if a text changes
        m.stitching(s)
        s.fill(); s.prune()
        with open(traces_file, "w") as f:
            f.write("[\n" + ",\n".join(json.dumps(r) for r in t + c.added_vias(s, t)) + "\n]\n")
    s.fill()
    without = s.references(m.inside_area(), getattr(m, "REFERENCE_DISTANCE", 4.5))
    s.save(folder, m.STACKUP)
    if without:
        print("  references with no room on the silkscreen:", ", ".join(without))
    v = c.erc_drc(sch, pcb)
    print(f"  ERC {len(v['erc'])}, DRC + connections + parity {len(v['drc'])}")
    if v["erc"] or v["drc"]:
        c.print_violations(v["erc"]); c.print_violations(v["drc"])
        if not trial:
            raise SystemExit(1)
    if trial:
        return
    export(m, sch, pcb)
    c.bom(s, os.path.join(c.HERE, "production", m.NAME), getattr(m, "BY_HAND_JLC", ()))


def run():
    a = sys.argv[1:]
    library.build_all()
    for m in (main, control):
        if m.NAME in a or not {"main", "control"} & set(a):
            if "--export" in a:
                f = os.path.join(c.HERE, m.NAME, m.NAME)
                v = c.erc_drc(f + ".kicad_sch", f + ".kicad_pcb")
                print(f"{m.NAME}: ERC {len(v['erc'])}, DRC + connections + parity {len(v['drc'])}")
                export(m, f + ".kicad_sch", f + ".kicad_pcb")
            else:
                one(m, "--route" in a, "--trial" in a)
    if "--trial" not in a:
        import checks
        checks.run_all()


if __name__ == "__main__":
    os.chdir(c.HERE)
    run()
