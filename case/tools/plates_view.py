"""Pictures of the plates seen from above and check of the 3MF read back from scratch. Used by plates.py."""
import io
import itertools
import json
import math
import re
import zipfile
from collections import Counter
from xml.etree import ElementTree

import cairo
import numpy as np
from shapely.geometry import Polygon

from plates_data import BRIM, FILAMENTS, MARGIN, OVERRIDES, SPACING, PETG, PRINTED, ALL, OUTPUT, area, rotate, read_stl, outline, silhouette


def draw(plates, conf, side, captions=True):
    """Plates seen from above, parts shaded from bottom to top. Returns the PNG bytes."""
    lx, ly, excluded = area(conf)
    col = math.ceil(math.sqrt(len(plates)))
    head, s = (side // 9 if captions else 0), side / lx
    sup = cairo.ImageSurface(cairo.FORMAT_ARGB32, col * side, math.ceil(len(plates) / col) * (int(ly * s) + head))
    c = cairo.Context(sup)
    c.select_font_face("DejaVu Sans")
    for i, (title, fil, parts) in enumerate(plates):
        c.save()
        c.translate(i % col * side, i // col * (int(ly * s) + head))
        if captions:
            c.rectangle(0, 0, side, head + ly * s)
            c.set_source_rgb(1, 1, 1)
            c.fill()
            c.set_source_rgb(0, 0, 0)
            c.set_font_size(side / 26)
            c.move_to(side / 40, head * .68)
            c.show_text(f"{i + 1}. {title}")
            c.new_path()
        c.translate(0, head + ly * s)
        c.scale(s, -s)                        # from here on millimeters, y up
        for shape, tint in ((((1, 1), (lx - 1, 1), (lx - 1, ly - 1), (1, ly - 1)), (.80, .74, .60)), (excluded, (.85, .45, .40))):
            for x, y in shape:
                c.line_to(x, y)
            c.set_source_rgb(*tint)
            c.fill()
        base = np.array([int(FILAMENTS[fil][1][j:j + 2], 16) / 255 for j in (1, 3, 5)]) * .8 + .1
        for name, q, x, y in parts:
            t = read_stl(name).astype(float)
            if name in BRIM:                  # brim ring: between the silhouette with it and the one without
                outer = Polygon(silhouette(name, q) + (x, y))
                for ring in (outer, outer.buffer(-BRIM[name] - .5)):
                    c.new_sub_path()
                    for u, w in ring.exterior.coords:
                        c.line_to(u, w)
                    c.close_path()
                c.set_fill_rule(cairo.FILL_RULE_EVEN_ODD)
                c.set_source_rgb(.95, .6, .2)
                c.fill()
                c.set_fill_rule(cairo.FILL_RULE_WINDING)
            mid = (t[:, :, :2].min((0, 1)) + t[:, :, :2].max((0, 1))) / 2
            t[:, :, :2] = rotate(t[:, :, :2] - mid, q) + (x, y)
            nrm = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
            nrm /= np.linalg.norm(nrm, axis=1)[:, None] + 1e-12
            up = nrm[:, 2] > 1e-3
            t, light = t[up], np.clip(nrm[up] @ (-.35, .45, .82), 0, 1) * .75 + .3
            c.set_line_width(.12)
            for j in np.argsort(t[:, :, 2].mean(1)):
                for u, w, _ in t[j]:
                    c.line_to(u, w)
                c.close_path()
                c.set_source_rgb(*np.minimum(base * light[j], 1))
                c.fill_preserve()
                c.stroke()
        labels = []
        for name, _, x, y in parts if captions else ():
            c.save()
            c.set_font_size(5.5)
            e = c.text_extents(name)
            # if it covers another label or a tiny part it moves up or down, with a leader line to the part
            tiny = np.ptp(silhouette(name, 0), axis=0).max() < 10
            for shift in sorted(range(-80, 81), key=abs):
                if abs(shift) >= 8 * tiny and all(abs(y + shift - b) > 7.6 or abs(x - a) > (e.width + l) / 2 + 3 for a, b, l in labels):
                    break
            labels.append((x, y + shift, e.width))
            c.set_source_rgb(.75, 0, .1)
            c.set_line_width(.5)
            c.move_to(x, y)
            c.line_to(x, y + shift)
            c.stroke()
            c.translate(x, y + shift)
            c.scale(1, -1)
            c.rectangle(-e.width / 2 - 1.2, -3.6, e.width + 2.4, 7.2)
            c.set_source_rgba(1, 1, 1, .88)
            c.fill()
            c.move_to(-e.width / 2, 2)
            c.set_source_rgb(.75, 0, .1)
            c.show_text(name)
            c.new_path()
            c.restore()
        c.restore()
    b = io.BytesIO()
    sup.write_to_png(b)
    return b.getvalue()


# ---------------------------------------------------------------- check: reads the file back, does not use the layout
def check():
    ns = {"m": "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"}
    meta_of = lambda e: {x.get("key"): x.get("value") for x in e.findall("metadata")}
    with zipfile.ZipFile(OUTPUT) as z:
        assert z.testzip() is None
        model = ElementTree.fromstring(z.read("3D/3dmodel.model"))
        sett = ElementTree.fromstring(z.read("Metadata/model_settings.config"))
        text = z.read("Metadata/project_settings.config").decode()
        meshes = {n: ElementTree.fromstring(z.read(n)) for n in z.namelist() if n.startswith("3D/Objects/")}
    conf = json.loads(text)
    assert not re.search(r"apikey|print_host|access_?code|\b\d{1,3}(\.\d{1,3}){3}\b", text.replace('"1.5.3.5"', ""), re.I), "private data"
    assert all(conf[k] == v for k, v in {**OVERRIDES, "layer_height": "0.2", "enable_support": "0"}.items())
    assert all(conf[k] == [v] * len(FILAMENTS) for k, v in PETG.items())
    lx, ly, excluded = area(conf)
    comp = {o.get("id"): o.find(".//m:component", ns) for o in model.iterfind(".//m:object", ns)}
    pose = {i.get("objectid"): i.get("transform") for i in model.iterfind(".//m:item", ns)}
    info = {o.get("id"): meta_of(o) | {"file": meta_of(o.find("part"))["source_file"]} for o in sett.findall("object")}
    plates = sett.findall("plate")
    col, count, used = math.ceil(math.sqrt(len(plates))), Counter(), []
    mat = lambda s: np.array([float(x) for x in s.split()]).reshape(4, 3)
    for ip, pl in enumerate(plates):
        origin, outlines, fil, names = np.array([ip % col * lx * SPACING, -(ip // col) * ly * SPACING, 0]), [], set(), Counter()
        for inst in pl.findall("model_instance"):
            ident = meta_of(inst)["object_id"]
            used.append(ident)
            o = info[ident]
            name, c = o["file"][:-4], comp[ident]
            g = meshes[next(v for k, v in c.attrib.items() if k.endswith("path"))[1:]]
            v = np.array([[float(x.get(k)) for k in "xyz"] for x in g.iterfind(".//m:vertex", ns)])
            f = np.array([[int(x.get(k)) for k in ("v1", "v2", "v3")] for x in g.iterfind(".//m:triangle", ns)])
            assert np.array_equal(v[f].astype("<f4"), read_stl(name)), f"{name}: triangles differ from the STL"
            edges = Counter(map(tuple, np.vstack([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]).tolist()))
            assert all(q == edges.get((b, a)) for (a, b), q in edges.items()), f"{name}: open mesh"
            for s in (c.get("transform"), pose[ident]):
                m = mat(s)
                assert np.allclose(m[:3] @ m[:3].T, np.eye(3)) and np.linalg.det(m[:3]) > 0 and m[2, 2] == 1 and m[3, 2] == 0
                v = v @ m[:3] + m[3]
            assert abs(v[:, 2].min()) < 1e-4, f"{name}: does not touch the plate"
            brim = float(o["brim_width"]) if o.get("brim_type") == "outer_only" else 0
            own = ALL[name]
            assert brim == own["brim"] and o["sparse_infill_density"] == f"{own['infill']}%" and (o.get("enable_support") == "1") == own["supports"], name
            outlines.append((o["name"], outline((v - origin)[f]).buffer(brim)))
            fil.add(o["extruder"])
            names[name] += 1
        assert len(fil) == 1, "more than one filament on the same plate"
        edge = min(min(b[0], b[1], lx - b[2], ly - b[3]) for b in (s.bounds for _, s in outlines))
        zone = min(s.distance(Polygon(excluded)) for _, s in outlines)
        closest = min((a.distance(b), n, m) for (n, a), (m, b) in itertools.combinations(outlines, 2)) if len(outlines) > 1 else None
        assert min(edge, zone, closest[0] if closest else 99) >= MARGIN - 1e-3, (ip + 1, edge, zone, closest)
        title = meta_of(pl)["plater_name"]
        print(f"plate {ip + 1} {title!r}, filament {fil.pop()}: {dict(names)}\n    from the edge {edge:.1f} mm, from the excluded area {zone:.1f}, "
              + (f"between parts {closest[0]:.1f} ({closest[1]} / {closest[2]})" if closest else "one part only"))
        count.update({} if title.startswith("Tests") else names)
    assert sorted(used) == sorted(pose) == sorted(info) == sorted(comp)
    assert count == {n: d["count"] for n, d in PRINTED.items()}, "quantities differ from design.md"
    print(f"OK: {len(plates)} plates, {len(used)} objects, {OUTPUT}")
