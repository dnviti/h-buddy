#!/usr/bin/env python3
"""Slices all the plates and each part on its own with ElegooSlicer, without windows and with isolated settings: times, grams, warnings and a check in the G-code. Usage: python3 slice.py

Writes print/plate_times.json, which bom.py needs. The program is looked for in ELEGOO_SLICER or in ~/Applications/ElegooSlicer.AppImage.
"""
import json
import os
import re
import subprocess
import sys
import zipfile
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from xml.etree import ElementTree

sys.dont_write_bytecode = True
import numpy as np  # noqa: E402

import plates  # noqa: E402
from common import CASE, temp_dir  # noqa: E402
from plates_data import FILAMENTS, SPACING, ALL, OUTPUT, area, settings  # noqa: E402

PROGRAM = os.path.expanduser(os.environ.get("ELEGOO_SLICER", "~/Applications/ElegooSlicer.AppImage"))
TIMES = os.path.join(CASE, "print", "plate_times.json")


def unpack(tmp):
    """The AppImage is unpacked only once into a temporary folder: this way FUSE is not needed."""
    subprocess.run([PROGRAM, "--appimage-extract"], cwd=tmp, stdout=subprocess.DEVNULL, check=True)
    return os.path.join(tmp, "squashfs-root", "AppRun")


def slice_plate(file, plate, tmp):
    """One plate: (G-code text, warnings)."""
    data, out = os.path.join(tmp, "data"), os.path.join(tmp, "out")
    os.makedirs(data, exist_ok=True)
    os.makedirs(out, exist_ok=True)
    r = subprocess.run(["nice", LAUNCHER, "--datadir", data, "--slice", str(plate), "--outputdir", out, file], capture_output=True, text=True, env={**os.environ, "QT_QPA_PLATFORM": "offscreen"})
    result = json.load(open(os.path.join(out, "result.json")))
    assert r.returncode == 0 and result["return_code"] == 0, (file, plate, result, r.stdout[-800:])
    g = os.path.join(out, f"plate_{plate}.gcode")
    text = open(g).read()
    os.remove(g)
    return text, [s["warning_message"] for s in result["sliced_plates"] if s["warning_message"]]


def header(g):
    t = re.search(r"estimated printing time \(normal mode\) = (.*)", g)[1]
    minutes = sum(int(n) * {"d": 1440, "h": 60, "m": 1, "s": 1 / 60}[u] for n, u in re.findall(r"(\d+)([dhms])", t))
    return round(minutes), float(re.search(r"total filament used \[g\] = ([\d.]+)", g)[1])


def paths(g):
    """[(type, x, y, z, mm of filament)] for each extruded stretch."""
    out, kind, x, y, z, rel, e0 = [], "", 0.0, 0.0, 0.0, "M83" in g[:20000], 0.0
    for r in g.splitlines():
        if r.startswith(";TYPE:"):
            kind = r[6:]
        elif r.startswith("M83"):
            rel = True
        elif r.startswith("M82"):
            rel = False
        elif r.startswith("G92 E"):
            e0 = float(r[5:].split()[0])
        elif r[:3] in ("G1 ", "G0 ", "G2 ", "G3 "):
            v = {p[0]: float(p[1:]) for p in r.split(";")[0].split()[1:] if len(p) > 1 and p[0] in "XYZE"}
            nx, ny, z = v.get("X", x), v.get("Y", y), v.get("Z", z)
            if "E" in v:
                de = v["E"] if rel else v["E"] - e0
                e0 = v["E"]
                if de > 0 and (nx != x or ny != y):
                    out.append((kind, (x + nx) / 2, (y + ny) / 2, z, de))
            x, y = nx, ny
    return out


def objects():
    """For each plate: [(part, center on the plate, half sides)], read from the 3MF."""
    ns = {"m": "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"}
    meta_of = lambda e: {x.get("key"): x.get("value") for x in e.findall("metadata")}
    with zipfile.ZipFile(OUTPUT) as z:
        pose = {i.get("objectid"): [float(v) for v in i.get("transform").split()] for i in ElementTree.fromstring(z.read("3D/3dmodel.model")).iterfind(".//m:item", ns)}
        s = ElementTree.fromstring(z.read("Metadata/model_settings.config"))
    name = {o.get("id"): o.find("part") for o in s.findall("object")}
    name = {k: meta_of(v)["source_file"][:-4] for k, v in name.items()}
    lx, ly, _ = area(settings())
    plate_list = s.findall("plate")
    col = int(np.ceil(np.sqrt(len(plate_list))))
    return [(meta_of(p)["plater_name"], [(name[i], np.array(pose[i][9:11]) - (k % col * lx * SPACING, -(k // col) * ly * SPACING), plates.silhouette(name[i], 0 if pose[i][0] else 1)) for i in (meta_of(m)["object_id"] for m in p.findall("model_instance"))])
            for k, p in enumerate(plate_list)]


def verify(g, parts):
    """Filament by type and by object: each stretch goes to the object with the nearest silhouette."""
    from shapely import contains_xy, distance, points
    from shapely.geometry import Polygon
    p = [t for t in paths(g) if t[0] not in ("Custom", "")]
    xy = points(np.array([t[1:3] for t in p]))
    d = np.array([distance(Polygon(s + c), xy) for _, c, s in parts])
    who = d.argmin(0)
    assert len(parts) == 1 or d.min(0).max() < 5, f"stretches far from the parts: {d.min(0).max()}"
    total, high = [defaultdict(float) for _ in parts], [0.0] * len(parts)
    for k, t in zip(who, p):
        total[k][t[0]] += t[4]
        if t[0].startswith("Support"):
            high[k] = max(high[k], t[3])
    rows = []
    for (name, _, _), s, h in zip(parts, total, high):
        tot, u = sum(s.values()), ALL[name]
        sparse, supp, brim = s["Sparse infill"], sum(v for k, v in s.items() if k.startswith("Support")), s["Brim"]
        ok = (sparse == 0) == (u["infill"] == 100) and (supp > 0) == u["supports"] and (brim > 0) == bool(u["brim"])
        # a part at 20% may be all walls: then it has no sparse infill
        if u["infill"] == 20 and sparse == 0 and (supp > 0) == u["supports"] and (brim > 0) == bool(u["brim"]):
            ok = "yes, but it is all walls"
        rows.append((name, 100 * sparse / tot, 100 * supp / tot, h, 100 * brim / tot, ok))
    return rows


def main():
    layout, out = objects(), {"program": "", "plates": [], "parts": {}}
    all_ok = True
    global LAUNCHER
    with temp_dir() as tmp:
        LAUNCHER = unpack(tmp)
        print("PLATES")
        for k, (title, parts) in enumerate(layout, 1):
            g, warnings = slice_plate(OUTPUT, k, os.path.join(tmp, f"p{k}"))
            out["program"] = re.search(r"generated by (\S+ \S+)", g)[1]
            minutes, grams = header(g)
            print(f"{k}. {title}: {minutes // 60} h {minutes % 60:02d} min, {grams:.1f} g, warnings: {warnings or 'none'}")
            for n, sparse, supp, h, brim, ok in verify(g, parts):
                print(f"     {n:26s} sparse {sparse:5.1f}%  supports {supp:5.1f}% up to {h:4.1f} mm  brim {brim:4.1f}%  {'as requested' if ok is True else ok or 'DIFFERENT FROM WHAT WAS REQUESTED'}")
                all_ok &= bool(ok)
            out["plates"].append(dict(number=k, name=title, minutes=minutes, grams=grams, warnings=warnings, parts=dict(Counter(n for n, *_ in parts))))
        conf = settings()
        lx, ly, _ = area(conf)

        def single(n):
            f = os.path.join(tmp, n + ".3mf")
            plates.write([(n, ALL[n]["filament"], [(n, 0, lx / 2, ly / 2)])], conf, f)
            g, warnings = slice_plate(f, 1, os.path.join(tmp, "s_" + n))
            s = verify(g, [(n, np.array([lx / 2, ly / 2]), plates.silhouette(n, 0))])[0]
            return n, *header(g), warnings, s

        print("SINGLE PARTS")
        for n in ALL:                         # silhouettes are cached before the parallel threads
            plates.silhouette(n, 0)
        with ThreadPoolExecutor(2) as ex:
            for n, minutes, grams, warnings, s in ex.map(single, ALL):
                print(f"  {n:26s} {minutes // 60} h {minutes % 60:02d} min  {grams:6.1f} g  of which supports and brim {grams * (s[2] + s[4]) / 100:.1f} g  {warnings or ''}")
                out["parts"][n] = dict(minutes=minutes, grams=grams, grams_supports_and_brim=round(grams * (s[2] + s[4]) / 100, 1), warnings=warnings)
    t = out["plates"]
    print(f"TOTAL {sum(p['minutes'] for p in t) / 60:.1f} h, {sum(p['grams'] for p in t):.0f} g; without tests {sum(p['minutes'] for p in t[1:]) / 60:.1f} h, {sum(p['grams'] for p in t[1:]):.0f} g")
    print("RESULT:", "infill, supports and brim differ part by part as requested" if all_ok else "something does not add up")
    assert set(FILAMENTS) == {d["filament"] for d in ALL.values()}
    with open(TIMES, "w") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
