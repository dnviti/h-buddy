#!/usr/bin/env python3
"""Writes bom.json: printed parts, screws, foams, fabric and purchases, compared with design.md. Usage: python3 bom.py   (after slice.py and pattern.py)"""
import json
import os
import re
import sys
from collections import Counter

sys.dont_write_bytecode = True
from common import CASE, SCREWS  # noqa: E402
from plates_data import COLORS, PETG, TESTS, PRINTED, stl_file  # noqa: E402

OUTPUT = os.path.join(CASE, "bom.json")
load = lambda *p: json.load(open(os.path.join(CASE, *p), encoding="utf-8"))
USED_FOR = {
    "test_upper_ring": "with test_disc: top disc snap", "test_disc": "with test_upper_ring: top disc snap", "test_base": "inside test_lower_ring: base snap; with test_bottom: hook",
    "test_lower_ring": "with test_base: snap; with test_dome and two 2.2 × 10 screws: fabric", "test_bottom": "inside test_base: turning hook", "test_dome": "with test_lower_ring: the fabric holds",
    "test_mic": "with mic_cap_x1: microphone fabric", "mic_cap_x1": "inside test_mic: microphone fabric", "test_joint_tongue": "to be glued to test_joint_groove",
    "test_joint_groove": "to be glued to test_joint_tongue", "test_seal_a": "with test_seal_b, 3 mm foam and four 3 × 10 screws: air tightness", "test_seal_b": "with test_seal_a: air tightness"}
SCREW_PLACES = {
    "Lower ring to dome": ("from below, crosswise; they pull the fabric", "1.5 mm hex key"), "Upper ring to dome": ("from below, crosswise; they hold the fabric at the mouth", "1.5 mm hex key, shank at least 60 mm"),
    "Chambers to lower ring": ("from below, two per chamber", "1.5 mm hex key"), "Chambers to upper ring": ("from the mouth, one per chamber, before the top disc", "1.5 mm hex key"),
    "Control board to top disc": ("from the component side, crosswise; they press the four microphones", "1.5 mm hex key"), "Speakers to chambers": ("from the front, four per speaker, crosswise", "2 mm hex key")}
FOAM_PLACES = {
    "Mic gasket": "between each mic cap and the control board", "Speaker gasket": "between speaker flange and front shell", "Duct gasket": "between speaker and duct",
    "Grille gasket": "curved edge of the duct, against the dome", "Support foam": "on the two tall rests of the bottom, under the chambers", "Foam washer": "on the chamber ears, under the lower ring"}
FOAM_SIZES = {"Mic gasket": "Ø 6.4 mm, hole Ø 2.5", "Speaker gasket": "46 × 46 mm, hole Ø 40.5, four holes Ø 3.3 at 35.5 spacing", "Duct gasket": "46 × 46 mm outside, 41 × 41 inside",
              "Grille gasket": "shaped frame, on the pattern", "Support foam": "Ø 9 mm", "Foam washer": "Ø 8 mm, hole Ø 5.2"}


def design_table():
    """Rows of the "Parts" table of design.md: {part: (how many, supports, infill, brim)}."""
    t = open(os.path.join(CASE, "design.md"), encoding="utf-8").read()
    t = t[t.index("## Parts"):t.index("*Each part")]
    out = {}
    for row in re.findall(r"^\| (.+) \|$", t, re.M)[1:]:
        name, n, face, supports, infill, *_ = [c.strip() for c in row.split(" | ")]
        entry = (supports.startswith("yes"), int(infill.rstrip("%")), 4.0 if re.search(r"brim[^;]*4 mm", face) else 0.0)
        if name.startswith("chamber"):
            for side in ("left", "right"):
                out[f"chamber_{'front' if 'front' in name else 'rear'}_{side}"] = (1, *entry)
        else:
            out[name] = (int(n.split()[0]), *entry)
    return out


def main():
    times, dims = load("print", "plate_times.json"), load("fabric", "dimensions.json")
    design = design_table()
    assert design == {n: (d["count"], d["supports"], d["infill"], d["brim"]) for n, d in PRINTED.items()}, "parts table differs from design.md"
    plate = {n: p["number"] for p in times["plates"] for n in p["parts"]}

    def part(n, d, **extra):
        t = times["parts"][n]
        return dict(name=n, file=os.path.relpath(stl_file(n), CASE), quantity=d["count"], plate=plate[n], material="PETG", color=COLORS[d["filament"]], infill_percent=d["infill"],
                    supports="from plate only" if d["supports"] else "no", brim_mm=d["brim"], grams_each=t["grams"], minutes_each=t["minutes"], **extra)

    screws = [dict(joint=g, screw=v.replace("Thread-forming screw ", "").replace("x", " × ") + " mm", type="thread-forming for plastic, socket cap head", quantity=n, where=SCREW_PLACES[g][0], tool=SCREW_PLACES[g][1]) for g, (v, _, n) in SCREWS.items()]
    totals = Counter()
    for v in screws:
        totals[v["screw"]] += v["quantity"]
    stated = int(re.search(r"(\d+) thread-forming screws in all", open(os.path.join(CASE, "design.md"), encoding="utf-8").read())[1])
    assert sum(totals.values()) == stated == 34
    s = dims["fabric"]
    data = dict(
        note="Weights and times computed by ElegooSlicer, not measured. Nothing has been printed or assembled yet.",
        print=dict(project="print/h-buddy_plates.3mf", printer="Elegoo Centauri Carbon 2, 0.4 nozzle", program=times["program"], layer_mm=0.2, walls=4, top_bottom_layers=5, wall_generator="Arachne",
                   nozzle_c=int(PETG["nozzle_temperature"]), bed_c=int(PETG["textured_plate_temp"]), fan_percent=[int(PETG["fan_min_speed"]), int(PETG["fan_max_speed"])], bridge_fan_percent=int(PETG["overhang_fan_speed"]),
                   plates=times["plates"], total_minutes=sum(p["minutes"] for p in times["plates"]), total_grams=round(sum(p["grams"] for p in times["plates"]), 1),
                   grams_without_tests=round(sum(p["grams"] for p in times["plates"][1:]), 1), minutes_without_tests=sum(p["minutes"] for p in times["plates"][1:])),
        parts=[part(n, d) for n, d in PRINTED.items()], tests=[part(n, d, used_for=USED_FOR[n]) for n, d in TESTS.items()],
        screws=dict(total=sum(totals.values()), per_size=dict(totals), groups=screws, inserts=0, nuts=0, spare="about ten per size: the test pieces need them too"),
        foams=[dict(name=n, thickness_mm=d["thickness"], mounted_mm=d["mounted"], quantity=d["quantity"], size=FOAM_SIZES[n], where=FOAM_PLACES[n], cells="closed", **({"alternative_strip_mm": [2.5, dims["grille_strip"]]} if n == "Grille gasket" else {}))
               for n, d in dims["foams"].items()],
        fabric=[dict(name="Dome fabric", quantity=1, diameter_mm=round(2 * s["cut_radius"]), hole_mm=round(2 * s["hole_radius"]), slits=16, slit_mm=8, red_line_mm=round(2 * s["rim_radius"]), blue_line_mm=round(2 * s["crest_radius"]),
                     stretch_percent=round(100 * (s["stretch"] - 1)), min_elongation_percent=60, thickness_mm=0.6, allowed_thickness_mm=[0.45, 0.8]),
                dict(name="Microphone fabric", quantity=4, diameter_mm=dims["mic_circle"], trim_to_mm=3)],
        purchases=[dict(name="Dayton Audio DMA45-8 speaker", quantity=2, size="flange 46 × 46 × 3 mm, depth 26.1 mm"),
                   dict(name="Main board v1.2", quantity=1, size="65 × 55 mm"), dict(name="Control board v1.1", quantity=1, size="Ø 79 mm"), dict(name="2 × 5 ribbon cable with two connectors", quantity=1, size="2.54 mm pitch"),
                   dict(name="Adhesive foot", quantity=4, size="Ø 12.7 × 3.5 mm"), dict(name="Rubber or TPU grommet", quantity=2, size="Ø 4.4 mm, hole Ø 2.4, 2.5 long", note="in the STEP assembly but not in design.md; the silicone closes the hole anyway"),
                   dict(name="4-way stretch mesh", quantity=1, size="40 × 30 cm, about 0.6 mm"), dict(name="Closed-cell adhesive foam, 1.5 mm", quantity=1, size="5 × 5 cm offcut"),
                   dict(name="Closed-cell adhesive foam, 2 mm", quantity=1, size="15 × 10 cm offcut"), dict(name="Closed-cell adhesive foam, 3 mm", quantity=1, size="15 × 15 cm sheet"),
                   dict(name="Two-part epoxy glue, slow", quantity=1, size="25 ml", where="chamber joint and ducts"), dict(name="Neutral silicone", quantity=1, size="tube", where="cable hole of the chambers"),
                   dict(name="Two-wire cable with 2-pin JST-PH connector", quantity=2, size="about 15-20 cm each"), dict(name="Polyester wadding", quantity=1, size="1.5-2 g per chamber"),
                   dict(name="USB-C cable and 5 V 3 A power supply", quantity=1, size="plug overmould at most 13.6 × 8 mm")],
        tools=["1.5 mm hex key, shank at least 60 mm", "2 mm hex key", "1.8, 1.9 and 2.6 mm drill bits to turn by hand", "120 grit sandpaper", "scissors, craft knife, compass", "flat screwdriver to reopen the bottom"],
        assembly_order=["complete top disc, on the bench", "two complete chambers, on the bench", "upper ring and fabric on the dome", "two ducts", "lower ring", "two chambers", "top disc snapped in", "base snapped on", "main board on the bottom", "bottom turned and feet"],
        before_the_disc="Test all the electronics: once the top disc has snapped in, with the chambers fitted, there is no verified way to remove it.")
    with open(OUTPUT, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    print(f"{len(data['parts'])} parts ({sum(p['quantity'] for p in data['parts'])} prints), {len(data['tests'])} tests, screws {dict(totals)}, foams {sum(x['quantity'] for x in data['foams'])}, all matching the table in design.md")


if __name__ == "__main__":
    main()
