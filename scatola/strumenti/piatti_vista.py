"""Immagini dei piatti visti dall'alto e controllo del 3MF riletto da zero. Si usa da piatti.py."""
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

from piatti_dati import BRIM, FILAMENTI, MARGINE, MODIFICHE, PASSO, PETG, STAMPATI, TUTTI, USCITA, area, gira, leggi_stl, ombra, sagoma


def disegna(piatti, conf, lato, scritte=True):
    """Piatti visti dall'alto, pezzi ombreggiati dal basso in su. Torna i byte del PNG."""
    lx, ly, vietata = area(conf)
    col = math.ceil(math.sqrt(len(piatti)))
    testa, s = (lato // 9 if scritte else 0), lato / lx
    sup = cairo.ImageSurface(cairo.FORMAT_ARGB32, col * lato, math.ceil(len(piatti) / col) * (int(ly * s) + testa))
    c = cairo.Context(sup)
    c.select_font_face("DejaVu Sans")
    for i, (titolo, fil, pezzi) in enumerate(piatti):
        c.save()
        c.translate(i % col * lato, i // col * (int(ly * s) + testa))
        if scritte:
            c.rectangle(0, 0, lato, testa + ly * s)
            c.set_source_rgb(1, 1, 1)
            c.fill()
            c.set_source_rgb(0, 0, 0)
            c.set_font_size(lato / 26)
            c.move_to(lato / 40, testa * .68)
            c.show_text(f"{i + 1}. {titolo}")
            c.new_path()
        c.translate(0, testa + ly * s)
        c.scale(s, -s)                        # da qui in poi millimetri, y in su
        for forma, tinta in ((((1, 1), (lx - 1, 1), (lx - 1, ly - 1), (1, ly - 1)), (.80, .74, .60)), (vietata, (.85, .45, .40))):
            for x, y in forma:
                c.line_to(x, y)
            c.set_source_rgb(*tinta)
            c.fill()
        base = np.array([int(FILAMENTI[fil][1][j:j + 2], 16) / 255 for j in (1, 3, 5)]) * .8 + .1
        for nome, q, x, y in pezzi:
            t = leggi_stl(nome).astype(float)
            if nome in BRIM:                  # corona del brim: tra la sagoma con e quella senza
                fuori = Polygon(sagoma(nome, q) + (x, y))
                for giro in (fuori, fuori.buffer(-BRIM[nome] - .5)):
                    c.new_sub_path()
                    for u, w in giro.exterior.coords:
                        c.line_to(u, w)
                    c.close_path()
                c.set_fill_rule(cairo.FILL_RULE_EVEN_ODD)
                c.set_source_rgb(.95, .6, .2)
                c.fill()
                c.set_fill_rule(cairo.FILL_RULE_WINDING)
            meta_ = (t[:, :, :2].min((0, 1)) + t[:, :, :2].max((0, 1))) / 2
            t[:, :, :2] = gira(t[:, :, :2] - meta_, q) + (x, y)
            nrm = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
            nrm /= np.linalg.norm(nrm, axis=1)[:, None] + 1e-12
            su = nrm[:, 2] > 1e-3
            t, luce = t[su], np.clip(nrm[su] @ (-.35, .45, .82), 0, 1) * .75 + .3
            c.set_line_width(.12)
            for j in np.argsort(t[:, :, 2].mean(1)):
                for u, w, _ in t[j]:
                    c.line_to(u, w)
                c.close_path()
                c.set_source_rgb(*np.minimum(base * luce[j], 1))
                c.fill_preserve()
                c.stroke()
        etichette = []
        for nome, _, x, y in pezzi if scritte else ():
            c.save()
            c.set_font_size(5.5)
            e = c.text_extents(nome)
            # se copre un'altra scritta o un pezzo minuscolo si sposta in su o in giu', con una lineetta verso il pezzo
            minuscolo = np.ptp(sagoma(nome, 0), axis=0).max() < 10
            for salto in sorted(range(-80, 81), key=abs):
                if abs(salto) >= 8 * minuscolo and all(abs(y + salto - b) > 7.6 or abs(x - a) > (e.width + l) / 2 + 3 for a, b, l in etichette):
                    break
            etichette.append((x, y + salto, e.width))
            c.set_source_rgb(.75, 0, .1)
            c.set_line_width(.5)
            c.move_to(x, y)
            c.line_to(x, y + salto)
            c.stroke()
            c.translate(x, y + salto)
            c.scale(1, -1)
            c.rectangle(-e.width / 2 - 1.2, -3.6, e.width + 2.4, 7.2)
            c.set_source_rgba(1, 1, 1, .88)
            c.fill()
            c.move_to(-e.width / 2, 2)
            c.set_source_rgb(.75, 0, .1)
            c.show_text(nome)
            c.new_path()
            c.restore()
        c.restore()
    b = io.BytesIO()
    sup.write_to_png(b)
    return b.getvalue()


# ---------------------------------------------------------------- controllo: rilegge il file, non usa la disposizione
def controlla():
    ns = {"m": "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"}
    dati = lambda e: {x.get("key"): x.get("value") for x in e.findall("metadata")}
    with zipfile.ZipFile(USCITA) as z:
        assert z.testzip() is None
        modello = ElementTree.fromstring(z.read("3D/3dmodel.model"))
        sett = ElementTree.fromstring(z.read("Metadata/model_settings.config"))
        testo = z.read("Metadata/project_settings.config").decode()
        maglie = {n: ElementTree.fromstring(z.read(n)) for n in z.namelist() if n.startswith("3D/Objects/")}
    conf = json.loads(testo)
    assert not re.search(r"apikey|print_host|access_?code|\b\d{1,3}(\.\d{1,3}){3}\b", testo.replace('"1.5.3.5"', ""), re.I), "dati privati"
    assert all(conf[k] == v for k, v in {**MODIFICHE, "layer_height": "0.2", "enable_support": "0"}.items())
    assert all(conf[k] == [v] * len(FILAMENTI) for k, v in PETG.items())
    lx, ly, vietata = area(conf)
    comp = {o.get("id"): o.find(".//m:component", ns) for o in modello.iterfind(".//m:object", ns)}
    posa = {i.get("objectid"): i.get("transform") for i in modello.iterfind(".//m:item", ns)}
    info = {o.get("id"): dati(o) | {"file": dati(o.find("part"))["source_file"]} for o in sett.findall("object")}
    lastre = sett.findall("plate")
    col, conta, usati = math.ceil(math.sqrt(len(lastre))), Counter(), []
    mat = lambda s: np.array([float(x) for x in s.split()]).reshape(4, 3)
    for ip, pl in enumerate(lastre):
        origine, ombre, fil, nomi = np.array([ip % col * lx * PASSO, -(ip // col) * ly * PASSO, 0]), [], set(), Counter()
        for ist in pl.findall("model_instance"):
            ident = dati(ist)["object_id"]
            usati.append(ident)
            o = info[ident]
            nome, c = o["file"][:-4], comp[ident]
            g = maglie[next(v for k, v in c.attrib.items() if k.endswith("path"))[1:]]
            v = np.array([[float(x.get(k)) for k in "xyz"] for x in g.iterfind(".//m:vertex", ns)])
            f = np.array([[int(x.get(k)) for k in ("v1", "v2", "v3")] for x in g.iterfind(".//m:triangle", ns)])
            assert np.array_equal(v[f].astype("<f4"), leggi_stl(nome)), f"{nome}: triangoli diversi dallo STL"
            lati = Counter(map(tuple, np.vstack([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]).tolist()))
            assert all(q == lati.get((b, a)) for (a, b), q in lati.items()), f"{nome}: maglia aperta"
            for s in (c.get("transform"), posa[ident]):
                m = mat(s)
                assert np.allclose(m[:3] @ m[:3].T, np.eye(3)) and np.linalg.det(m[:3]) > 0 and m[2, 2] == 1 and m[3, 2] == 0
                v = v @ m[:3] + m[3]
            assert abs(v[:, 2].min()) < 1e-4, f"{nome}: non tocca il piatto"
            brim = float(o["brim_width"]) if o.get("brim_type") == "outer_only" else 0
            suo = TUTTI[nome]
            assert brim == suo["brim"] and o["sparse_infill_density"] == f"{suo['pieno']}%" and (o.get("enable_support") == "1") == suo["supporti"], nome
            ombre.append((o["name"], ombra((v - origine)[f]).buffer(brim)))
            fil.add(o["extruder"])
            nomi[nome] += 1
        assert len(fil) == 1, "piu' filamenti sullo stesso piatto"
        bordo = min(min(b[0], b[1], lx - b[2], ly - b[3]) for b in (s.bounds for _, s in ombre))
        zona = min(s.distance(Polygon(vietata)) for _, s in ombre)
        vicini = min((a.distance(b), n, m) for (n, a), (m, b) in itertools.combinations(ombre, 2)) if len(ombre) > 1 else None
        assert min(bordo, zona, vicini[0] if vicini else 99) >= MARGINE - 1e-3, (ip + 1, bordo, zona, vicini)
        titolo = dati(pl)["plater_name"]
        print(f"piatto {ip + 1} {titolo!r}, filamento {fil.pop()}: {dict(nomi)}\n    dal bordo {bordo:.1f} mm, dalla zona vietata {zona:.1f}, "
              + (f"tra i pezzi {vicini[0]:.1f} ({vicini[1]} / {vicini[2]})" if vicini else "un pezzo solo"))
        conta.update({} if titolo.startswith("Prove") else nomi)
    assert sorted(usati) == sorted(posa) == sorted(info) == sorted(comp)
    assert conta == {n: d["quanti"] for n, d in STAMPATI.items()}, "quantita' diverse da progetto.md"
    print(f"OK: {len(lastre)} piatti, {len(usati)} oggetti, {USCITA}")
