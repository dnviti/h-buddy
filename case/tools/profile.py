"""Profile (radius, height) of a body of the STEP assembly cut by a vertical half-plane. Not run on its own: pattern.py and images.py use it."""
import math
import os


import numpy as np

from common import ASSEMBLY, temp_dir, run


def triangles(body, chord=0.005):
    with temp_dir() as t:
        f = os.path.join(t, "c.stl")
        run([("file.export_stl", {"path": f, "bodies": [body], "chord": chord})], "--in", ASSEMBLY)
        d = np.fromfile(f, np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]), offset=84)
    return d["v"].astype(float)


def section(tri, azimuth):
    """Closed outlines [(r, z), ...] of the section at the given azimuth (degrees from +Y towards +X)."""
    a = math.radians(azimuth)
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
    neighbors = {}
    for x, y in seg:
        neighbors.setdefault(x, []).append(y)
        neighbors.setdefault(y, []).append(x)
    out, seen = [], set()
    for s in neighbors:
        if s in seen:
            continue
        loop, p = [s], s
        seen.add(s)
        while True:
            q = next((v for v in neighbors[p] if v not in seen), None)
            if q is None:
                break
            seen.add(q)
            loop.append(q)
            p = q
        out.append(loop)
    return sorted(out, key=len, reverse=True)
