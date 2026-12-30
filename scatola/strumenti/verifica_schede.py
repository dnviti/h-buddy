"""Le due schede vere (pcb/meccanica/*.step) dentro la scatola (step/assieme.step): urti, distanze, movimenti.
Rifa' i numeri di ../verifica_schede.md. Legge soltanto. Circa due minuti.

    python3.14 -m venv /tmp/vs && /tmp/vs/bin/pip install cadquery-ocp manifold3d numpy
    /tmp/vs/bin/python verifica_schede.py
"""
import math
import os
from collections import deque

import manifold3d as m3
import numpy as np
from OCP.BRep import BRep_Tool
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.STEPCAFControl import STEPCAFControl_Reader
from OCP.TCollection import TCollection_ExtendedString
from OCP.TDataStd import TDataStd_Name
from OCP.TDF import TDF_Label
from OCP.TDocStd import TDocStd_Document
from OCP.TopAbs import TopAbs_FACE, TopAbs_REVERSED
from OCP.TopExp import TopExp_Explorer
from OCP.TopLoc import TopLoc_Location
from OCP.TopoDS import TopoDS
from OCP.XCAFDoc import XCAFDoc_DocumentTool, XCAFDoc_ShapeTool as Forme
from OCP.collections import Sequence_TDF_Label

SCATOLA = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MECCANICA = os.path.join(os.path.dirname(SCATOLA), "pcb", "meccanica")
GIRO = -6.3                                  # il fondo sale girato cosi', poi torna a zero


def solido(forma):
    BRepMesh_IncrementalMesh(forma, .02, False, .15, True)
    v, t, giro = [], [], TopExp_Explorer(forma, TopAbs_FACE)
    while giro.More():
        faccia, loc = TopoDS.Face(giro.Current()), TopLoc_Location()
        r = BRep_Tool.Triangulation_s(faccia, loc)
        if r is not None:
            n, tr = len(v), loc.Transformation()
            for i in range(1, r.NbNodes() + 1):
                p = r.Node(i).Transformed(tr)
                v.append((round(p.X(), 6), round(p.Y(), 6), round(p.Z(), 6)))
            for i in range(1, r.NbTriangles() + 1):
                a, b, c = (n + k - 1 for k in r.Triangle(i).Get())
                t.append((a, c, b) if faccia.Orientation() == TopAbs_REVERSED else (a, b, c))
        giro.Next()
    v, inv = np.unique(np.array(v), axis=0, return_inverse=True)
    t = inv.reshape(-1)[np.array(t)]
    t = t[(t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])]
    m = m3.Manifold(m3.Mesh64(v, t.astype(np.uint64)))
    assert m.status() == m3.Error.NoError, m.status()
    return m


def leggi(percorso):
    """{nome del pezzo: solido}; le copie prendono ' (2)', ' (3)'... I corpi di un componente si uniscono."""
    doc = TDocStd_Document(TCollection_ExtendedString("x"))
    lettore = STEPCAFControl_Reader()
    lettore.SetNameMode(True)
    assert int(lettore.ReadFile(percorso)) == 1, percorso
    lettore.Transfer(doc)
    fuori = {}

    def nome(e):
        n = TDataStd_Name()
        return n.Get().ToExtString() if e.FindAttribute(TDataStd_Name.GetID_s(), n) else ""

    def scendi(e, loc, chi):
        rif = TDF_Label()
        if Forme.GetReferredShape_s(e, rif):
            loc = loc.Multiplied(Forme.GetLocation_s(e))
        else:
            rif = e
        if Forme.IsAssembly_s(rif):
            figli = Sequence_TDF_Label()
            Forme.GetComponents_s(rif, figli)
            for i in range(1, figli.Length() + 1):
                n, k = chi or nome(figli.Value(i)), 2
                if not chi:
                    base = n
                    while n in fuori:
                        n, k = f"{base} ({k})", k + 1
                scendi(figli.Value(i), loc, n)
        else:
            m = solido(Forme.GetShape_s(rif).Located(loc))
            fuori[chi] = fuori[chi] + m if chi in fuori else m
    capi = Sequence_TDF_Label()
    XCAFDoc_DocumentTool.ShapeTool_s(doc.Main()).GetFreeShapes(capi)
    for i in range(1, capi.Length() + 1):
        scendi(capi.Value(i), TopLoc_Location(), "")
    return fuori


def scheda(nome, posa):
    """STEP vero in posa; la piastra (1,51 nel file) si porta a 1,6 mm."""
    fuori = {}
    for k, m in leggi(os.path.join(MECCANICA, nome + ".step")).items():
        if k.startswith("=>"):
            k, m = "piastra", m.scale([1, 1, 1.6 / m.bounding_box()[5]])
        fuori[k] = posa(m)
    return fuori


def cubo(x0, x1, y0, y1, z0, z1):
    return m3.Manifold.cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0])


def somma(pezzi):
    return m3.Manifold.batch_boolean(list(pezzi), m3.OpType.Add)


def aria(a, b, cerca=9):
    """Distanza minima in mm; negativa = volume in comune in mm3."""
    v = (a ^ b).volume()
    return -v if v > 1e-3 else a.min_gap(b, cerca)


def corsa(mobile, fermo, verso, passo=.01, massimo=2.5):
    for i in range(1, int(massimo / passo)):
        if (mobile.translate([c * i * passo for c in verso]) ^ fermo).volume() > 1e-4:
            return (i - 1) * passo


def infila(spess, indietro=0., cima=11.9, massimo=60):
    """Sezione y-z, tutto rigido: dal posto finale si cerca una via fuori dai labbri. Rende l'angolo piu' alto, o None."""
    y0, z0, foro, perno, gioco = -64.6, 9.9, 1.35, 1.18, .012
    w = -64.8 - indietro
    ferme = [[(-66.4, 1.3), (w, 1.3), (w, 11.35), (-66.4, 11.35)],
             [(-66.4, 11.35), (w, 11.35), (w + 1.2, 12.55), (w + 1.2, 13.4), (w + .4, 14.2), (-66.2, 14.2)]]
    dure = []
    for y, h in ((-61.1, cima), (-13.1, 11.9)):
        dure += [[(y - perno, 9), (y + perno, 9), (y + perno - .03, h), (y - perno + .03, h)],
                 [(y - 3.05, 1.3), (y + 3.05, 1.3), (y + 3, 9.9), (y - 3, 9.9)]]
    pezzi = [(y0, -61.1 - foro), (-61.1 + foro, -13.1 - foro), (-13.1 + foro, -9.6)]

    def lati(p):
        for (a, b), (c, d) in zip(p, p[1:] + p[:1]):
            n = math.hypot(c - a, d - b)
            yield (d - b) / n, (a - c) / n

    def pronti(ps):
        return [(p, [(n, min(q[0] * n[0] + q[1] * n[1] for q in p), max(q[0] * n[0] + q[1] * n[1] for q in p)) for n in lati(p)]) for p in ps]
    ferme, dure = pronti(ferme), pronti(dure)

    def libero(i, j, k):
        t = math.radians(k * .2)
        c, s = math.cos(t), math.sin(t)

        def tocca(a, b, ostacoli):
            r = [(y0 + i * .02 + (y - y0) * c - z * s, z0 + j * .02 + (y - y0) * s + z * c) for y, z in ((a, 0), (b, 0), (b, spess), (a, spess))]
            for o, facce in ostacoli:
                if any(min(p[0] * n[0] + p[1] * n[1] for p in r) + gioco >= hi or max(p[0] * n[0] + p[1] * n[1] for p in r) - gioco <= lo for n, lo, hi in facce):
                    continue
                if any(min(p[0] * n[0] + p[1] * n[1] for p in o) + gioco >= max(p[0] * n[0] + p[1] * n[1] for p in r) or max(p[0] * n[0] + p[1] * n[1] for p in o) - gioco <= min(p[0] * n[0] + p[1] * n[1] for p in r) for n in ((c, s), (-s, c))):
                    continue
                return True
        return not tocca(y0, -9.6, ferme) and not any(tocca(a, b, dure) for a, b in pezzi)
    via = next(((i, 0, 0) for i in range(20) if libero(i, 0, 0)), None)
    if via is None:
        return None
    prima, coda = {via: None}, deque([via])
    while coda:
        q = coda.popleft()
        if q[0] * .02 - spess * math.sin(math.radians(q[2] * .2)) > 1.3:
            alto = 0
            while q:
                alto, q = max(alto, q[2] * .2), prima[q]
            return alto
        for d in range(6):
            n = list(q)
            n[d // 2] += 1 - 2 * (d % 2)
            n = tuple(n)
            if n not in prima and 0 <= n[2] <= massimo * 5 and abs(n[0]) < 200 and -100 < n[1] < 400 and libero(*n):
                prima[n] = q
                coda.append(n)
    return None


def main():
    A = leggi(os.path.join(SCATOLA, "step", "assieme.step"))
    P = scheda("principale", lambda m: m.translate([-33.8, -64.6, 9.9]))
    C = scheda("comandi", lambda m: m.rotate([180, 0, 0]).translate([0, 0, 81.5]))
    gruppo = lambda *inizi: somma(m for k, m in A.items() if k.startswith(inizi))
    base, fondo, camere = A["Base"], A["Fondo"], gruppo("Camera")
    principale, comandi = somma(P.values()), somma(C.values())

    print("1. FERME: distanza dal pezzo piu' vicino (0 = appoggio, 9 = nove o piu', negativo = urto in mm3)")
    for s, m, chi in (("principale", principale, ("Base", "Fondo", "Camera", "Vite", "Cassa", "Cavo USB")), ("comandi", comandi, ("Disco", "Anello luce", "Anello alto", "Cappuccio", "Camera", "Vite", "Tasto"))):
        for c in chi:
            print(f"   {s} - {c}: {aria(m, gruppo(c)):.2f}")

    print("2. SCHEDA PRINCIPALE SUL FONDO: angolo per infilarla, tutto rigido")
    for testo, dati in (("com'e', 1,6 mm", (1.6,)), ("com'e', labbri flessi di 0,3", (1.6, .3)), ("labbri 0,3 indietro e perni dietro a 10,7", (1.6, .3, 10.7)), ("lo stesso, scheda da 1,76", (1.76, .3, 10.7))):
        a = infila(*dati)
        print(f"   {testo}: " + ("non entra" if a is None else f"entra, {a:.0f} gradi"))

    print("3. FONDO CHE SALE E GIRA")
    sagoma = dict(scheda=principale, **{f"spina 2x5 alta {h}": cubo(-10.01, 8.41, -38.13, -31.07, 21, 11.5 + h) for h in (13, 14.5, 15, 16)})
    bave = dict(dietro=cubo(-30.3, 27.7, -64.9, -64.6, 9.9, 11.5), sinistra=cubo(-34.1, -33.8, -61.1, -13.1, 9.9, 11.5), destra=cubo(31.2, 31.5, -61.1, -13.1, 9.9, 11.5))
    sagoma |= {f"bava 0,3 {k}": m for k, m in bave.items()}
    ostacoli = base + camere
    passi = [(GIRO, z) for z in np.arange(-24, 0, .5)] + [(a, 0) for a in np.linspace(GIRO, 0, 15)]
    for n, m in sagoma.items():
        print(f"   {n}: minimo {min(aria(m.rotate([0, 0, float(a)]).translate([0, 0, float(z)]), ostacoli, 5) for a, z in passi):.2f}")
    for n, m in bave.items():
        print(f"   bava 0,3 {n}, contro il fondo: {aria(m, fondo):.2f}")

    print("4. DISCO CHE SCENDE")
    spina = cubo(-9.21, 9.21, -29.53, -22.47, 66.9, 70.2)
    fermi = A["Anello alto"] + camere + gruppo("Condotto", "Cassa") + somma(m for k, m in A.items() if k.startswith("Vite") and "2x6" not in k)
    print(f"   scheda comandi con la spina: minimo {min(aria((comandi + spina).translate([0, 0, float(z)]), fermi, 5) for z in np.arange(25, -.1, -.5)):.2f}")

    print("5. TASTO")
    pulsante = m3.Manifold.cylinder(4.3, 3.5).translate([0, 0, 81.5])
    print(f"   sale di {corsa(A['Tasto'], A['Anello luce'], (0, 0, 1)):.2f}, scende di {corsa(A['Tasto'], C['piastra'], (0, 0, -1)):.2f} (fermo sulla scheda); aria dal pulsante alto 4,3: {aria(A['Tasto'], pulsante):.2f}")

    print("6. ANTENNA")
    antenna = cubo(-39.8, -33.8, -53.4, -35.4, 11.5, 14.6)
    for c in ("Vite", "Cassa", "Cavo piatto", "Cavo USB"):
        print(f"   {c}: {aria(antenna, gruppo(c), 90):.1f}")

    print("7. SPINA USB-C, gomma infilata fino a y -66, centro x -2,4 z 13,13")
    for l, h, r in ((13.6, 8, 1), (13.6, 8, 3), (13.6, 8, 3.99), (12.4, 7, 2.5)):
        g = m3.CrossSection.square([l - 2 * r, h - 2 * r], True).offset(r, m3.JoinType.Round, 2, 64).extrude(40).rotate([90, 0, 0]).translate([-2.4, -66, 13.13])
        print(f"   {l} x {h}, spigoli {r}: {aria(g, base):.2f}")


if __name__ == "__main__":
    main()
