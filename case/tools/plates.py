#!/usr/bin/env python3
"""Puts all the STLs of print/ into a single multi-plate project for ElegooSlicer.

Usage: python3 plates.py          writes print/h-buddy_plates.3mf and print/plates_preview.png, then checks them
       python3 plates.py --check  only reads back the 3MF already written
The system profiles are read (never written) from ~/.config/ElegooSlicer/system, or from ELEGOO_PROFILES.
"""
import itertools
import json
import math
import sys
import zipfile
from collections import Counter
from xml.sax.saxutils import quoteattr

sys.dont_write_bytecode = True
import numpy as np  # noqa: E402
import shapely  # noqa: E402
from shapely.geometry import MultiPoint, Polygon, box  # noqa: E402

from plates_data import (WHITE, IMAGE, LIGHT, MARGIN, SPACING, TESTS, DARK_PARTS, DARK, FABRIC, ALL, OUTPUT,  # noqa: E402
                         area, rotate, settings, read_stl, silhouette)
from plates_view import check, draw  # noqa: E402

# (plate name, filament, {part: how many}); the dark plates are decided by split_dark()
FIRST = [("Tests (print this first)", DARK, dict.fromkeys(TESTS, 1)),
         ("Dome and mic caps", FABRIC, {"dome": 1, "mic_cap": 4})]
LAST = [("White parts", WHITE, {"top_disc": 1, "button": 1}),
        ("Light ring", LIGHT, {"light_ring": 1}),
        ("Inner parts", DARK, {"chamber_front_left": 1, "chamber_front_right": 1, "chamber_rear_left": 1, "chamber_rear_right": 1, "duct": 2})]


# ---------------------------------------------------------------- layout
DIST = MARGIN + 0.05                          # a hair more, against rounding


def arrange(parts, bed, gap=DIST):
    """[(name, quarters, x, y)] or None if they do not fit. Between two convex silhouettes the forbidden area is exact."""
    lx, ly, excluded = bed
    forbidden = lambda a, b, d: MultiPoint((a[:, None] - b[None]).reshape(-1, 2)).convex_hull.buffer(d, 32)
    placed = []
    for name in sorted(parts, key=lambda n: -np.ptp(silhouette(n, 0), axis=0).prod()):
        best = None
        for q in (0, 1):
            s = silhouette(name, q)
            (ax, ay), (bx, by) = s.min(0), s.max(0)
            if bx - ax > lx - 2 * DIST or by - ay > ly - 2 * DIST:
                continue
            free = box(DIST - ax, DIST - ay, lx - DIST - bx, ly - DIST - by) - forbidden(excluded, s, DIST)
            for *_, x, y, other in placed:
                free -= forbidden(other + (x, y), s, gap)
            for x, y in shapely.get_coordinates(free):
                everything = np.vstack([s + (x, y)] + [a + (u, w) for *_, u, w, a in placed])
                score = (round(everything.max(0).max(), 3), round(everything.max(0).sum(), 3))
                if best is None or score < best[0]:
                    best = (score, (name, q, x, y, s))
        if best is None:
            return None
        placed.append(best[1])
    # group at the center of the plate, if the excluded area allows it
    everything = np.vstack([s + (x, y) for *_, x, y, s in placed])
    d = np.array([lx, ly]) / 2 - (everything.min(0) + everything.max(0)) / 2
    if any(MultiPoint(s + (x, y) + d).convex_hull.distance(Polygon(excluded)) < DIST for *_, x, y, s in placed):
        d = np.zeros(2)
    return [(n, q, round(x + d[0], 3), round(y + d[1], 3)) for n, q, x, y, _ in placed]


def split_dark(bed):
    """The smallest number of plates: tries every order, each part goes on the first plate that accepts it."""
    smallest = None
    for order in itertools.permutations(DARK_PARTS):
        plates = []
        for n in order:
            for p in plates:
                if arrange(p + [n], bed):
                    p.append(n)
                    break
            else:
                plates.append([n])
        if smallest is None or len(plates) < len(smallest):
            smallest = plates
    return [(f"Dark {i} of {len(smallest)} ({', '.join(p).replace('_', ' ')})", DARK, dict.fromkeys(p, 1))
            for i, p in enumerate(smallest, 1)]


# ---------------------------------------------------------------- writing the 3MF
NAMESPACES = ('unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" '
              'xmlns:BambuStudio="http://schemas.bambulab.com/package/2021" '
              'xmlns:p="http://schemas.microsoft.com/3dmanufacturing/production/2015/06" requiredextensions="p"')
XML = '<?xml version="1.0" encoding="UTF-8"?>\n'
REL = "http://schemas.openxmlformats.org/package/2006/relationships"
MODEL = "http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"
meta = lambda k, v: f"<metadata key={quoteattr(k)} value={quoteattr(str(v))}/>\n"


def mesh(t, ident):
    v, i = np.unique(t.reshape(-1, 3), axis=0, return_inverse=True)
    vert = "\n".join('<vertex x="%.9g" y="%.9g" z="%.9g"/>' % tuple(r) for r in v.tolist())
    tri = "\n".join('<triangle v1="%d" v2="%d" v3="%d"/>' % tuple(r) for r in i.reshape(-1, 3).tolist())
    return (f'{XML}<model {NAMESPACES}>\n<metadata name="BambuStudio:3mfVersion">1</metadata>\n<resources>\n'
            f'<object id="{ident}" p:UUID="{ident:08x}-81cb-4c03-9d28-80fed5dfa1dc" type="model"><mesh>\n<vertices>\n{vert}\n'
            f'</vertices>\n<triangles>\n{tri}\n</triangles>\n</mesh></object>\n</resources>\n<build/>\n</model>\n')


def write(plates, conf, output=OUTPUT):
    """plates: [(name, filament, [(part, quarters, x, y)])]"""
    lx, ly, _ = area(conf)
    columns = math.ceil(math.sqrt(len(plates)))   # same grid the slicer uses
    objs, items, sett, plate_xml, rel, file = [], [], [], [], [], {}
    k = 0
    for ip, (title, fil, parts) in enumerate(plates):
        ox, oy = ip % columns * lx * SPACING, -(ip // columns) * ly * SPACING
        how_many, seen, inside = Counter(n for n, *_ in parts), Counter(), []
        for name, q, x, y in parts:
            k += 1
            seen[name] += 1
            part_id, whole, path = 2 * k - 1, 2 * k, f"3D/Objects/{name}_{k}.model"
            label = name + (f" {seen[name]} of {how_many[name]}" if how_many[name] > 1 else "")
            t = read_stl(name)
            file[path] = mesh(t, part_id)
            cx, cy = -(t[:, :, :2].min((0, 1)).astype(float) + t[:, :, :2].max((0, 1))) / 2
            a, b = rotate(np.eye(2), q)
            objs.append(f'<object id="{whole}" p:UUID="{whole:08x}-61cb-4c03-9d28-80fed5dfa1dc" type="model"><components>'
                        f'<component p:path="/{path}" objectid="{part_id}" p:UUID="{whole:08x}-b206-40ff-9872-83e8017abed1" '
                        f'transform="1 0 0 0 1 0 0 0 1 {cx:.9g} {cy:.9g} 0"/></components></object>')
            items.append(f'<item objectid="{whole}" p:UUID="{whole:08x}-b1ec-4553-aec9-835e5b724bb4" transform="{a[0]:g} {a[1]:g} 0 '
                         f'{b[0]:g} {b[1]:g} 0 0 0 1 {ox + x:.6f} {oy + y:.6f} 0" printable="1"/>')
            rel.append(path)
            d = ALL[name]
            own = (meta("brim_type", "outer_only") + meta("brim_width", f"{d['brim']:g}") if d["brim"] else "") + meta("sparse_infill_density", f"{d['infill']}%") + (meta("enable_support", 1) if d["supports"] else "")
            sett.append(f'<object id="{whole}">\n{meta("name", label)}{meta("extruder", fil)}{own}<part id="{part_id}" subtype="normal_part">\n'
                        f'{meta("name", label)}{meta("matrix", f"1 0 0 {cx:.9g} 0 1 0 {cy:.9g} 0 0 1 0 0 0 0 1")}'
                        f'{meta("source_file", name + ".stl")}</part>\n</object>\n')
            inside.append(f'<model_instance>\n{meta("object_id", whole)}{meta("instance_id", 0)}{meta("identify_id", 1000 + k)}</model_instance>\n')
        plate_xml.append(f'<plate>\n{meta("plater_id", ip + 1)}{meta("plater_name", title)}{meta("locked", "false")}'
                         f'{meta("bed_type", conf["curr_bed_type"])}{meta("thumbnail_file", f"Metadata/plate_{ip + 1}.png")}{"".join(inside)}</plate>\n')
        file[f"Metadata/plate_{ip + 1}.png"] = draw([plates[ip]], conf, 512, False)
        file[f"Metadata/plate_{ip + 1}_small.png"] = draw([plates[ip]], conf, 128, False)
    relations = lambda rows: f'{XML}<Relationships xmlns="{REL}">\n' + "\n".join(
        f'<Relationship Target="/{t}" Id="rel-{i}" Type="{x}"/>' for i, (t, x) in enumerate(rows, 1)) + "\n</Relationships>\n"
    cover = "http://schemas.bambulab.com/package/2021/cover-thumbnail-"
    file["_rels/.rels"] = relations([("3D/3dmodel.model", MODEL), ("Metadata/plate_1.png", REL + "/metadata/thumbnail"),
                                     ("Metadata/plate_1.png", cover + "middle"), ("Metadata/plate_1_small.png", cover + "small")])
    file["3D/_rels/3dmodel.model.rels"] = relations([(r, MODEL) for r in rel])
    file["3D/3dmodel.model"] = (
        f'{XML}<model {NAMESPACES}>\n<metadata name="Application">ElegooSlicer-1.5.3.5</metadata>\n<metadata name="OrcaSlicer">2.4.2</metadata>\n'
        f'<metadata name="BambuStudio:3mfVersion">1</metadata>\n<metadata name="Title">H-Buddy</metadata>\n<resources>\n'
        + "\n".join(objs) + "\n</resources>\n<build>\n" + "\n".join(items) + "\n</build>\n</model>\n")
    file["Metadata/model_settings.config"] = f"{XML}<config>\n{''.join(sett)}{''.join(plate_xml)}</config>\n"
    file["Metadata/project_settings.config"] = json.dumps(conf, indent=4, ensure_ascii=False, sort_keys=True)
    types = "".join(f'<Default Extension="{e}" ContentType="{c}"/>' for e, c in (
        ("rels", "application/vnd.openxmlformats-package.relationships+xml"),
        ("model", "application/vnd.ms-package.3dmanufacturing-3dmodel+xml"), ("png", "image/png"), ("config", "text/plain")))
    with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", f'{XML}<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">{types}</Types>')
        for n, d in file.items():
            z.writestr(n, d)


def main():
    if "--check" not in sys.argv:
        conf = settings()
        bed, plates = area(conf), []
        for title, fil, how_many in FIRST + split_dark(bed) + LAST:
            parts = [n for n, q in how_many.items() for _ in range(q)]
            # where there is room the parts stand further apart than the minimum: PETG strings
            placed = arrange(parts, bed, 10) or arrange(parts, bed)
            assert placed, f"the plate {title} is not enough"
            plates.append((title, fil, placed))
        write(plates, conf)
        with open(IMAGE, "wb") as f:
            f.write(draw(plates, conf, 760))
    check()


if __name__ == "__main__":
    main()
