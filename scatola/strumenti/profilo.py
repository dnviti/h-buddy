"""Profilo (raggio, quota) di un corpo dell'assieme STEP tagliato da un semipiano verticale. Non si lancia da solo: lo usano cartamodello.py e immagini.py."""
import math
import os


import numpy as np

from comuni import ASSIEME, cartella_provvisoria, esegui


def triangoli(corpo, corda=0.005):
    with cartella_provvisoria() as t:
        f = os.path.join(t, "c.stl")
        esegui([("file.export_stl", {"path": f, "bodies": [corpo], "chord": corda})], "--in", ASSIEME)
        d = np.fromfile(f, np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]), offset=84)
    return d["v"].astype(float)


def taglio(tri, azimut):
    """Contorni chiusi [(r, z), ...] della sezione all'azimut dato (gradi da +Y verso +X)."""
    a = math.radians(azimut)
    u, n = np.array([math.sin(a), math.cos(a), 0]), np.array([math.cos(a), -math.sin(a), 0])
    d = tri @ n + 1e-7
    seg = []
    for t, k in zip(tri, d):
        if (k > 0).all() or (k < 0).all():
            continue
        p = []
        for i in range(3):
            j = (i + 1) % 3
            if k[i] * k[j] < 0:
                q = t[i] + (t[j] - t[i]) * k[i] / (k[i] - k[j])
                p.append((round(float(q @ u), 3), round(float(q[2]), 3)))
        if len(p) == 2 and p[0] != p[1] and p[0][0] > 0:
            seg.append(p)
    vicini = {}
    for x, y in seg:
        vicini.setdefault(x, []).append(y)
        vicini.setdefault(y, []).append(x)
    out, visti = [], set()
    for s in vicini:
        if s in visti:
            continue
        giro, p = [s], s
        visti.add(s)
        while True:
            q = next((v for v in vicini[p] if v not in visti), None)
            if q is None:
                break
            visti.add(q)
            giro.append(q)
            p = q
        out.append(giro)
    return sorted(out, key=len, reverse=True)
