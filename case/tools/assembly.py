#!/usr/bin/env python3
"""Builds solidcraft/h-buddy_assembly.sc from step/assembly.step and the two real boards, then checks it. Usage: python3 assembly.py [--check]"""
import json
import math
import os
import re
import sys
import zipfile
from collections import Counter

sys.dont_write_bytecode = True
from common import ASSEMBLY, GROUPS, ASSEMBLY_SC, MECHANICAL, PARTS, BOARDS, SCREWS, run, measure, temp_dir  # noqa: E402

FILE = ASSEMBLY_SC
# prefix of the component name inside the board STEP files: our name
BOARD_PART_NAMES = [("C_0603", "Capacitor 0603"), ("C_0805", "Capacitor 0805"), ("CP_Elec", "Electrolytic capacitor"), ("R_0603", "Resistor 0603"), ("L_0805", "Ferrite bead 0805"),
                    ("L_Changjiang", "Inductor FNR4030S"), ("D_SMF", "SMF protection diode"), ("LED_0603", "Indicator LED 0603"), ("LED_SK6812", "SK6812 LED"), ("ts1187", "Push button"),
                    ("SW-SMD", "Push button"), ("SOT-23", "SOT-23 IC"), ("ESP32", "ESP32-S31 module"), ("tqfn", "TQFN-16 amplifier"), ("TQFN", "TQFN-16 amplifier"),
                    ("ph2", "JST-PH speaker connector"), ("CONN-SMD", "JST-PH speaker connector"), ("usbc", "USB-C socket"), ("USB-C", "USB-C socket"), ("PinHeader", "1x6 service header"),
                    ("IDC", "2x5 ribbon cable connector"), ("mic", "IM73D122 microphone"), ("MIC-SMD", "IM73D122 microphone"), ("button", "Center button"), ("Pin", "LED pin"),
                    ("main_PCB", "Main circuit board"), ("control_PCB", "Control circuit board")]
# pairs that touch on purpose (parts of the two names): why
INTENDED = [("Thread-forming screw", "", "the screw cuts its thread into the plastic"),
            ("Dome fabric", "Lower ring", "the lower ring clamps the fabric"), ("Dome fabric", "Upper ring", "the upper ring clamps the fabric"),
            ("Dome fabric", "Dome", "fabric stretched over the dome"), ("gasket", "", "squeezed foam"), ("Foam washer", "", "squeezed foam"),
            ("grommet", "chamber", "grommet glued in its hole"), ("Base", "Lower ring", "preloaded snap arms"), ("Dome", "Lower ring", "preloaded fabric hooks"),
            ("Center button", "Control circuit board", "pins soldered into the board")]
REAL_BOARDS = ("Main board", "Control board")
TOP = "H-Buddy smart speaker"
# STEP names shared by a left and a right part: the name they get before the two are told apart
SHARED = {"Condotto": "Duct", "Guarnizione griglia": "Grille gasket", "Camera, guscio davanti": "Chamber, front shell", "Camera, guscio dietro": "Chamber, rear shell", "Passafilo": "Grommet"}


def import_name(n):
    """Name in the translated copy of the STEP of the part called n in the original."""
    base, sep, copy = n.partition(" (")
    return SHARED.get(base, PARTS[base][0]) + sep + copy


def translated_step(folder):
    """Copy of the STEP assembly with English part and material names (only the names change), so that no Italian name ends up in the .sc."""
    names = {base: SHARED.get(base, our) for base, (our, *_) in PARTS.items() if " (2)" not in base}
    names["Altoparlante da tavolo"] = "Desktop speaker"
    names |= {"Cartone": "Cardboard", "Cassa": "Speaker", "Rete elastica": "Stretch mesh", "Schiuma": "Foam"}      # material names
    with open(ASSEMBLY, encoding="latin-1") as f:
        text = f.read()
    for old, new in names.items():
        text = re.sub(rf"'{re.escape(old)}(\.\d+)?'", lambda m: f"'{new}{m[1] or ''}'", text)
    path = os.path.join(folder, os.path.basename(ASSEMBLY))
    with open(path, "w", encoding="latin-1") as f:
        f.write(text)
    return path


def copy_name(name, k):
    return name if k == 1 else f"{name} ({k})"


def build():
    with temp_dir() as tmp:
        build_from(translated_step(tmp))


def build_from(source):
    os.makedirs(os.path.dirname(FILE), exist_ok=True)
    count = Counter()
    for b in measure(source)["bodies"]:
        n = b["name"].split(" (assembly:1/")[0]
        count[n] += 1
    parts = {import_name(n): v for n, v in PARTS.items()}
    assert set(count) == set(parts) and sum(count.values()) == 87, count
    listing = {c["name"]: c for c in run([("component.list", {"compact": True})], "--in", source)[0]["components"]}
    # SolidCraft names the component of the STEP import after the file: "assembly"
    cmd = [("component.rename", {"component": 0, "name": "H-Buddy"}), ("component.unlock", {"component": "assembly"})]
    top = listing["assembly"]["id"]
    # the bodies belong to the STEP import, which sits in this component: the groups go inside it
    cmd.append(("component.rename", {"component": top, "name": TOP}))
    for g in GROUPS:
        cmd.append(("component.create", {"name": g, "parent": top, "activate": False, "grounded": True}))
    for g in SCREWS:
        cmd.append(("component.create", {"name": g, "parent": "Screws", "activate": False, "grounded": True}))
    where = {(v, i): g for g, (v, first, n) in SCREWS.items() for i in range(first, first + n)}
    occurrences = {o["name"]: o["id"] for c in run([("component.list", {"compact": True})], "--in", source)[0]["components"] for o in c["occurrences"]}
    simplified = REAL_BOARDS
    for n, (our, group, color) in parts.items():
        if n in simplified:
            continue
        for k in range(1, count[n] + 1):
            o = occurrences[copy_name(n, k)]
            cmd.append(("occurrence.reparent", {"occurrence": o, "parent": where.get((our, k), group)}))
            cmd.append(("occurrence.ground", {"occurrence": o, "grounded": True}))
        cmd.append(("body.rename", {"body": n, "name": our}))
        cmd.append(("appearance.assign", {"bodies": [our], "color": color}))
    run(cmd, "--in", source, "--save", FILE)
    # read again because the bodies have changed name
    # left/right component names and real boards in place of the simplified ones
    every = run([("component.list", {"compact": True, "bodies": True})], "--in", FILE)[0]["components"]
    cmd = [("component.rename", {"component": c["id"], "name": c["bodies"][0]}) for c in every if c["bodies"] and c["bodies"][0] != c["name"] and c["name"] not in simplified]
    cmd.append(("component.delete", {"components": list(simplified)}))
    for name, m in BOARDS.items():
        cmd.append(("component.activate", {"component": "Electronics"}))
        cmd.append(("file.insert_step", {"path": os.path.join(MECHANICAL, name + ".step"), "link": False, "name": f"{name.capitalize()} board", "matrix": m}))
    cmd.append(("component.activate", {"component": "root"}))
    run(cmd, "--in", FILE, "--save", FILE)
    every = run([("component.list", {"compact": True, "bodies": True})], "--in", FILE)[0]["components"]
    cmd = []
    ours = {v[0] for v in PARTS.values()} | set(GROUPS) | set(SCREWS) | {TOP}
    by_id = {c["id"]: c for c in every}
    for c in every:
        if c["id"] == 0 or c["name"] in ours:
            continue
        who = c
        while who["name"].split(" (")[0] in ("COMPOUND", "SOLID"):      # models with several solids: KiCad wraps them, the name is the parent's
            who = by_id[who["occurrences"][0]["parent"]]
        name = next((ours_name for pre, ours_name in BOARD_PART_NAMES if who["name"].startswith(pre)), "Light body" if who["name"] == "Body" else None)
        assert name, c["name"]
        cmd.append(("component.rename", {"component": c["id"], "name": name}))
        for b in c["bodies"]:
            cmd.append(("body.rename", {"bodies": [b], "name": name}))
    for occ in [o["id"] for c in every for o in c["occurrences"] if c["name"] in REAL_BOARDS]:
        cmd.append(("occurrence.ground", {"occurrence": occ, "grounded": True}))
    run(cmd, "--in", FILE, "--save", FILE)
    if os.path.exists(FILE + ".bak"):
        os.remove(FILE + ".bak")


def check():
    err = []

    def report(ok, text):
        print("  OK  " if ok else "  NO  ", text, flush=True)
        if not ok:
            err.append(text)

    size = os.path.getsize(FILE) / 1e6
    ev = measure(FILE)
    warnings = [(t["name"], t.get("error")) for t in ev["timeline"] if t.get("error")]
    report(not warnings, f"opens without errors, {size:.1f} MB {warnings or ''}")
    with zipfile.ZipFile(FILE) as z:
        doc = z.read("document.json").decode()
    report("/home/" not in doc and "/tmp/" not in doc and not json.loads(doc).get("links"), "self-contained: no external paths")
    bodies = {}
    for b in ev["bodies"]:
        bodies.setdefault(b["name"].split(" (")[0], []).append(b)
    wanted = {v[0] for v in PARTS.values()}
    ours = [b for n, l in bodies.items() if n in wanted for b in l]
    boards = len(ev["bodies"]) - len(ours)
    print(f"      {len(ev['bodies'])} bodies: {len(ours)} from the STEP assembly + {boards} from the two real boards")
    report(len(ours) == 85, "85 bodies from the assembly (87 minus the two simplified boards)")
    worst, offset, rest = 0, 0, list(ours)
    for a in measure(ASSEMBLY)["bodies"]:
        n = a["name"].split(" (assembly:1/")[0]
        if n in ("Scheda principale", "Scheda comandi"):
            continue
        b = min((x for x in rest if x["name"].split(" (")[0] == PARTS[n][0]), key=lambda x: math.dist(x["center_of_mass"], a["center_of_mass"]))
        rest.remove(b)
        worst = max(worst, abs(b["volume_mm3"] / a["volume_mm3"] - 1))
        offset = max(offset, *(abs(a["bbox"][e][i] - b["bbox"][e][i]) for e in ("min", "max") for i in range(3)))
    report(not rest and worst < 1e-3 and offset < 0.01, f"same as the STEP: volume within {100 * worst:.5f}%, position within {offset:.5f} mm")
    lo, hi = ([f(b["bbox"][e][i] for b in ours if b["name"] != "USB-C cable") for i in range(3)] for f, e in ((min, "min"), (max, "max")))
    print("      size without the USB cable:", [round(h - l, 2) for l, h in zip(lo, hi)], "mm, z from", round(lo[2], 2), "to", round(hi[2], 2))
    screws = sum(len(l) for n, l in bodies.items() if n.startswith("Thread-forming screw"))
    report(screws == 34, f"{screws} screws")
    listing = run([("component.list", {"compact": True, "bodies": True})], "--in", FILE)[0]["components"]
    parent = next(c["id"] for c in listing if c["name"] == TOP)
    root = [c["name"] for c in listing if any(o["parent"] == parent for o in c["occurrences"])]
    report(sorted(root) == sorted(GROUPS), f"groups: {', '.join(root)}")
    r = run([("inspect.interference", {"bodies": sorted({b["name"] for b in ours}), "skip_within": "occurrence", "budget_s": 900}),
             ("inspect.interference", {"bodies": sorted({b["name"] for b in ours}), "against": sorted({b["name"] for b in ev["bodies"]} - {b["name"] for b in ours}), "budget_s": 900})], "--in", FILE)
    tally, others = Counter(), []
    for x in [y for q in r for y in q["interferences"]]:
        for a, b, why in INTENDED:
            if any(a in p and b in q for p, q in ((x["a"], x["b"]), (x["b"], x["a"]))):
                tally[why] += 1
                break
        else:
            others.append(x)
    for k, v in tally.items():
        print(f"      intended {v}: {k}")
    print(f"      not computed: {[(u['a'], u['b']) for q in r for u in q['unchecked']]}")
    for x in sorted(others, key=lambda x: -x["volume_mm3"]):
        print(f"      to look at: {x['a']} / {x['b']}: {x['volume_mm3']:.3f} mm3")
    report(not others, "no other interpenetration, real boards included")
    print("RESULT:", "all fine" if not err else err)
    return bool(err)


if __name__ == "__main__":
    if "--check" not in sys.argv:
        build()
    sys.exit(check())
