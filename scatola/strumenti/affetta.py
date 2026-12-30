#!/usr/bin/env python3
"""Affetta tutti i piatti e ogni pezzo da solo con ElegooSlicer, senza finestre e con impostazioni isolate: tempi, grammi, avvisi e verifica nel G-code. Uso: python3 affetta.py

Scrive stampa/tempi_piatti.json, che serve a distinta.py. Il programma si cerca in ELEGOO_SLICER o in ~/Applications/ElegooSlicer.AppImage.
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

import piatti  # noqa: E402
from comuni import SCATOLA, cartella_provvisoria  # noqa: E402
from piatti_dati import FILAMENTI, PASSO, TUTTI, USCITA, area, impostazioni  # noqa: E402

PROGRAMMA = os.path.expanduser(os.environ.get("ELEGOO_SLICER", "~/Applications/ElegooSlicer.AppImage"))
TEMPI = os.path.join(SCATOLA, "stampa", "tempi_piatti.json")


def programma(tmp):
    """L'AppImage si apre una volta sola in una cartella provvisoria: cosi' non serve FUSE."""
    subprocess.run([PROGRAMMA, "--appimage-extract"], cwd=tmp, stdout=subprocess.DEVNULL, check=True)
    return os.path.join(tmp, "squashfs-root", "AppRun")


def affetta(file, piatto, tmp):
    """Un piatto: (testo del G-code, avvisi)."""
    dati, fuori = os.path.join(tmp, "dati"), os.path.join(tmp, "fuori")
    os.makedirs(dati, exist_ok=True)
    os.makedirs(fuori, exist_ok=True)
    r = subprocess.run(["nice", AVVIO, "--datadir", dati, "--slice", str(piatto), "--outputdir", fuori, file], capture_output=True, text=True, env={**os.environ, "QT_QPA_PLATFORM": "offscreen"})
    esito = json.load(open(os.path.join(fuori, "result.json")))
    assert r.returncode == 0 and esito["return_code"] == 0, (file, piatto, esito, r.stdout[-800:])
    g = os.path.join(fuori, f"plate_{piatto}.gcode")
    testo = open(g).read()
    os.remove(g)
    return testo, [s["warning_message"] for s in esito["sliced_plates"] if s["warning_message"]]


def testata(g):
    t = re.search(r"estimated printing time \(normal mode\) = (.*)", g)[1]
    minuti = sum(int(n) * {"d": 1440, "h": 60, "m": 1, "s": 1 / 60}[u] for n, u in re.findall(r"(\d+)([dhms])", t))
    return round(minuti), float(re.search(r"total filament used \[g\] = ([\d.]+)", g)[1])


def percorsi(g):
    """[(tipo, x, y, z, mm di filamento)] per ogni tratto estruso."""
    out, tipo, x, y, z, rel, e0 = [], "", 0.0, 0.0, 0.0, "M83" in g[:20000], 0.0
    for r in g.splitlines():
        if r.startswith(";TYPE:"):
            tipo = r[6:]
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
                    out.append((tipo, (x + nx) / 2, (y + ny) / 2, z, de))
            x, y = nx, ny
    return out


def oggetti():
    """Per ogni piatto: [(pezzo, centro sul piatto, mezzi lati)], letti dal 3MF."""
    ns = {"m": "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"}
    dati = lambda e: {x.get("key"): x.get("value") for x in e.findall("metadata")}
    with zipfile.ZipFile(USCITA) as z:
        posa = {i.get("objectid"): [float(v) for v in i.get("transform").split()] for i in ElementTree.fromstring(z.read("3D/3dmodel.model")).iterfind(".//m:item", ns)}
        s = ElementTree.fromstring(z.read("Metadata/model_settings.config"))
    nome = {o.get("id"): o.find("part") for o in s.findall("object")}
    nome = {k: dati(v)["source_file"][:-4] for k, v in nome.items()}
    lx, ly, _ = area(impostazioni())
    lastre = s.findall("plate")
    col = int(np.ceil(np.sqrt(len(lastre))))
    return [(dati(p)["plater_name"], [(nome[i], np.array(posa[i][9:11]) - (k % col * lx * PASSO, -(k // col) * ly * PASSO), piatti.sagoma(nome[i], 0 if posa[i][0] else 1)) for i in (dati(m)["object_id"] for m in p.findall("model_instance"))])
            for k, p in enumerate(lastre)]


def verifica(g, pezzi):
    """Filamento per tipo e per oggetto: ogni tratto va all'oggetto con la sagoma piu' vicina."""
    from shapely import contains_xy, distance, points
    from shapely.geometry import Polygon
    p = [t for t in percorsi(g) if t[0] not in ("Custom", "")]
    xy = points(np.array([t[1:3] for t in p]))
    d = np.array([distance(Polygon(s + c), xy) for _, c, s in pezzi])
    chi = d.argmin(0)
    assert len(pezzi) == 1 or d.min(0).max() < 5, f"tratti lontani dai pezzi: {d.min(0).max()}"
    somma, alto = [defaultdict(float) for _ in pezzi], [0.0] * len(pezzi)
    for k, t in zip(chi, p):
        somma[k][t[0]] += t[4]
        if t[0].startswith("Support"):
            alto[k] = max(alto[k], t[3])
    righe = []
    for (nome, _, _), s, h in zip(pezzi, somma, alto):
        tot, u = sum(s.values()), TUTTI[nome]
        rado, supp, bordo = s["Sparse infill"], sum(v for k, v in s.items() if k.startswith("Support")), s["Brim"]
        ok = (rado == 0) == (u["pieno"] == 100) and (supp > 0) == u["supporti"] and (bordo > 0) == bool(u["brim"])
        # un pezzo al 20% puo' essere tutto pareti: allora non ha riempimento rado
        if u["pieno"] == 20 and rado == 0 and (supp > 0) == u["supporti"] and (bordo > 0) == bool(u["brim"]):
            ok = "si', ma e' tutto pareti"
        righe.append((nome, 100 * rado / tot, 100 * supp / tot, h, 100 * bordo / tot, ok))
    return righe


def main():
    piani, out = oggetti(), {"programma": "", "piatti": [], "pezzi": {}}
    tutto_ok = True
    global AVVIO
    with cartella_provvisoria() as tmp:
        AVVIO = programma(tmp)
        print("PIATTI")
        for k, (titolo, pezzi) in enumerate(piani, 1):
            g, avvisi = affetta(USCITA, k, os.path.join(tmp, f"p{k}"))
            out["programma"] = re.search(r"generated by (\S+ \S+)", g)[1]
            minuti, grammi = testata(g)
            print(f"{k}. {titolo}: {minuti // 60} h {minuti % 60:02d} min, {grammi:.1f} g, avvisi: {avvisi or 'nessuno'}")
            for n, rado, supp, h, bordo, ok in verifica(g, pezzi):
                print(f"     {n:26s} rado {rado:5.1f}%  supporti {supp:5.1f}% fino a {h:4.1f} mm  bordo {bordo:4.1f}%  {'come chiesto' if ok is True else ok or 'DIVERSO DA QUANTO CHIESTO'}")
                tutto_ok &= bool(ok)
            out["piatti"].append(dict(numero=k, nome=titolo, minuti=minuti, grammi=grammi, avvisi=avvisi, pezzi=dict(Counter(n for n, *_ in pezzi))))
        conf = impostazioni()
        lx, ly, _ = area(conf)

        def solo(n):
            f = os.path.join(tmp, n + ".3mf")
            piatti.scrivi([(n, TUTTI[n]["filamento"], [(n, 0, lx / 2, ly / 2)])], conf, f)
            g, avvisi = affetta(f, 1, os.path.join(tmp, "s_" + n))
            s = verifica(g, [(n, np.array([lx / 2, ly / 2]), piatti.sagoma(n, 0))])[0]
            return n, *testata(g), avvisi, s

        print("PEZZI DA SOLI")
        for n in TUTTI:                       # le sagome vanno in memoria prima dei fili paralleli
            piatti.sagoma(n, 0)
        with ThreadPoolExecutor(2) as ex:
            for n, minuti, grammi, avvisi, s in ex.map(solo, TUTTI):
                print(f"  {n:26s} {minuti // 60} h {minuti % 60:02d} min  {grammi:6.1f} g  di cui supporti e bordo {grammi * (s[2] + s[4]) / 100:.1f} g  {avvisi or ''}")
                out["pezzi"][n] = dict(minuti=minuti, grammi=grammi, grammi_supporti_e_bordo=round(grammi * (s[2] + s[4]) / 100, 1), avvisi=avvisi)
    t = out["piatti"]
    print(f"TOTALE {sum(p['minuti'] for p in t) / 60:.1f} h, {sum(p['grammi'] for p in t):.0f} g; senza prove {sum(p['minuti'] for p in t[1:]) / 60:.1f} h, {sum(p['grammi'] for p in t[1:]):.0f} g")
    print("ESITO:", "pieno, supporti e bordo diversi pezzo per pezzo come chiesto" if tutto_ok else "qualcosa non torna")
    assert set(FILAMENTI) == {d["filamento"] for d in TUTTI.values()}
    with open(TEMPI, "w") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    return 0 if tutto_ok else 1


if __name__ == "__main__":
    sys.exit(main())
