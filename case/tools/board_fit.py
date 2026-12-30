"""The two real boards (pcb/mechanical/*.step) inside the case (step/assembly.step): collisions, distances, movements.
Redoes the figures of ../board_fit.md. Read only. About two minutes.

    python3.14 -m venv /tmp/vs && /tmp/vs/bin/pip install cadquery-ocp manifold3d numpy
    /tmp/vs/bin/python board_fit.py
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
from OCP.XCAFDoc import XCAFDoc_DocumentTool, XCAFDoc_ShapeTool as ShapeTool
from OCP.collections import Sequence_TDF_Label

CASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MECHANICAL = os.path.join(os.path.dirname(CASE), "pcb", "mechanical")
TURN = -6.3                                  # the bottom goes up turned like this, then returns to zero


def solid(shape):
    BRepMesh_IncrementalMesh(shape, .02, False, .15, True)
    v, t, walk = [], [], TopExp_Explorer(shape, TopAbs_FACE)
    while walk.More():
        face, loc = TopoDS.Face(walk.Current()), TopLoc_Location()
        r = BRep_Tool.Triangulation_s(face, loc)
        if r is not None:
            n, tr = len(v), loc.Transformation()
            for i in range(1, r.NbNodes() + 1):
                p = r.Node(i).Transformed(tr)
                v.append((round(p.X(), 6), round(p.Y(), 6), round(p.Z(), 6)))
            for i in range(1, r.NbTriangles() + 1):
                a, b, c = (n + k - 1 for k in r.Triangle(i).Get())
                t.append((a, c, b) if face.Orientation() == TopAbs_REVERSED else (a, b, c))
        walk.Next()
    v, inv = np.unique(np.array(v), axis=0, return_inverse=True)
    t = inv.reshape(-1)[np.array(t)]
    t = t[(t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])]
    m = m3.Manifold(m3.Mesh64(v, t.astype(np.uint64)))
    assert m.status() == m3.Error.NoError, m.status()
    return m


def read(path):
    """{part name: solid}; the copies take ' (2)', ' (3)'... The bodies of a component are merged."""
    doc = TDocStd_Document(TCollection_ExtendedString("x"))
    reader = STEPCAFControl_Reader()
    reader.SetNameMode(True)
    assert int(reader.ReadFile(path)) == 1, path
    reader.Transfer(doc)
    out = {}

    def name(e):
        n = TDataStd_Name()
        return n.Get().ToExtString() if e.FindAttribute(TDataStd_Name.GetID_s(), n) else ""

    def descend(e, loc, who):
        ref = TDF_Label()
        if ShapeTool.GetReferredShape_s(e, ref):
            loc = loc.Multiplied(ShapeTool.GetLocation_s(e))
        else:
            ref = e
        if ShapeTool.IsAssembly_s(ref):
            children = Sequence_TDF_Label()
            ShapeTool.GetComponents_s(ref, children)
            for i in range(1, children.Length() + 1):
                n, k = who or name(children.Value(i)), 2
                if not who:
                    base = n
                    while n in out:
                        n, k = f"{base} ({k})", k + 1
                descend(children.Value(i), loc, n)
        else:
            m = solid(ShapeTool.GetShape_s(ref).Located(loc))
            out[who] = out[who] + m if who in out else m
    heads = Sequence_TDF_Label()
    XCAFDoc_DocumentTool.ShapeTool_s(doc.Main()).GetFreeShapes(heads)
    for i in range(1, heads.Length() + 1):
        descend(heads.Value(i), TopLoc_Location(), "")
    return out


def board(name, pose):
    """True STEP in position; the plate (1.51 in the file) is brought to 1.6 mm."""
    out = {}
    for k, m in read(os.path.join(MECHANICAL, name + ".step")).items():
        if k.startswith("=>"):
            k, m = "plate", m.scale([1, 1, 1.6 / m.bounding_box()[5]])
        out[k] = pose(m)
    return out


def cube(x0, x1, y0, y1, z0, z1):
    return m3.Manifold.cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0])


def union(parts):
    return m3.Manifold.batch_boolean(list(parts), m3.OpType.Add)


def clearance(a, b, search=9):
    """Minimum distance in mm; negative = common volume in mm3."""
    v = (a ^ b).volume()
    return -v if v > 1e-3 else a.min_gap(b, search)


def travel(moving, fixed, direction, step=.01, limit=2.5):
    for i in range(1, int(limit / step)):
        if (moving.translate([c * i * step for c in direction]) ^ fixed).volume() > 1e-4:
            return (i - 1) * step


def slide_in(thickness, back=0., top=11.9, limit=60):
    """y-z section, all rigid: from the final place a way out of the lips is searched. Returns the highest angle, or None."""
    y0, z0, hole, peg, play = -64.6, 9.9, 1.35, 1.18, .012
    w = -64.8 - back
    fixed = [[(-66.4, 1.3), (w, 1.3), (w, 11.35), (-66.4, 11.35)],
             [(-66.4, 11.35), (w, 11.35), (w + 1.2, 12.55), (w + 1.2, 13.4), (w + .4, 14.2), (-66.2, 14.2)]]
    hard = []
    for y, h in ((-61.1, top), (-13.1, 11.9)):
        hard += [[(y - peg, 9), (y + peg, 9), (y + peg - .03, h), (y - peg + .03, h)],
                 [(y - 3.05, 1.3), (y + 3.05, 1.3), (y + 3, 9.9), (y - 3, 9.9)]]
    segments = [(y0, -61.1 - hole), (-61.1 + hole, -13.1 - hole), (-13.1 + hole, -9.6)]

    def normals(p):
        for (a, b), (c, d) in zip(p, p[1:] + p[:1]):
            n = math.hypot(c - a, d - b)
            yield (d - b) / n, (a - c) / n

    def prepared(ps):
        return [(p, [(n, min(q[0] * n[0] + q[1] * n[1] for q in p), max(q[0] * n[0] + q[1] * n[1] for q in p)) for n in normals(p)]) for p in ps]
    fixed, hard = prepared(fixed), prepared(hard)

    def free(i, j, k):
        t = math.radians(k * .2)
        c, s = math.cos(t), math.sin(t)

        def touches(a, b, obstacles):
            r = [(y0 + i * .02 + (y - y0) * c - z * s, z0 + j * .02 + (y - y0) * s + z * c) for y, z in ((a, 0), (b, 0), (b, thickness), (a, thickness))]
            for o, faces in obstacles:
                if any(min(p[0] * n[0] + p[1] * n[1] for p in r) + play >= hi or max(p[0] * n[0] + p[1] * n[1] for p in r) - play <= lo for n, lo, hi in faces):
                    continue
                if any(min(p[0] * n[0] + p[1] * n[1] for p in o) + play >= max(p[0] * n[0] + p[1] * n[1] for p in r) or max(p[0] * n[0] + p[1] * n[1] for p in o) - play <= min(p[0] * n[0] + p[1] * n[1] for p in r) for n in ((c, s), (-s, c))):
                    continue
                return True
        return not touches(y0, -9.6, fixed) and not any(touches(a, b, hard) for a, b in segments)
    way = next(((i, 0, 0) for i in range(20) if free(i, 0, 0)), None)
    if way is None:
        return None
    previous, queue = {way: None}, deque([way])
    while queue:
        q = queue.popleft()
        if q[0] * .02 - thickness * math.sin(math.radians(q[2] * .2)) > 1.3:
            high = 0
            while q:
                high, q = max(high, q[2] * .2), previous[q]
            return high
        for d in range(6):
            n = list(q)
            n[d // 2] += 1 - 2 * (d % 2)
            n = tuple(n)
            if n not in previous and 0 <= n[2] <= limit * 5 and abs(n[0]) < 200 and -100 < n[1] < 400 and free(*n):
                previous[n] = q
                queue.append(n)
    return None


def main():
    A = read(os.path.join(CASE, "step", "assembly.step"))
    P = board("main", lambda m: m.translate([-33.8, -64.6, 9.9]))
    C = board("control", lambda m: m.rotate([180, 0, 0]).translate([0, 0, 81.5]))
    # the names inside the STEP assembly are Italian: Base base, Fondo bottom, Camera chamber, Vite screw, Cassa speaker
    group = lambda *starts: union(m for k, m in A.items() if k.startswith(starts))
    base, bottom, chambers = A["Base"], A["Fondo"], group("Camera")
    main_board, control_board = union(P.values()), union(C.values())

    print("1. AT REST: distance from the nearest part (0 = resting on it, 9 = nine or more, negative = collision in mm3)")
    for s, m, who in (("main", main_board, ("Base", "Fondo", "Camera", "Vite", "Cassa", "Cavo USB")), ("control", control_board, ("Disco", "Anello luce", "Anello alto", "Cappuccio", "Camera", "Vite", "Tasto"))):
        for c in who:
            print(f"   {s} - {c}: {clearance(m, group(c)):.2f}")

    print("2. MAIN BOARD ON THE BOTTOM: angle to slide it in, all rigid")
    for text, data in (("as it is, 1.6 mm", (1.6,)), ("as it is, lips bent by 0.3", (1.6, .3)), ("lips 0.3 back and rear pegs at 10.7", (1.6, .3, 10.7)), ("the same, 1.76 board", (1.76, .3, 10.7))):
        a = slide_in(*data)
        print(f"   {text}: " + ("does not go in" if a is None else f"goes in, {a:.0f} degrees"))

    print("3. BOTTOM GOING UP AND TURNING")
    silhouette = dict(board=main_board, **{f"2x5 plug {h} high": cube(-10.01, 8.41, -38.13, -31.07, 21, 11.5 + h) for h in (13, 14.5, 15, 16)})
    burrs = dict(back=cube(-30.3, 27.7, -64.9, -64.6, 9.9, 11.5), left=cube(-34.1, -33.8, -61.1, -13.1, 9.9, 11.5), right=cube(31.2, 31.5, -61.1, -13.1, 9.9, 11.5))
    silhouette |= {f"0.3 burr {k}": m for k, m in burrs.items()}
    obstacles = base + chambers
    steps = [(TURN, z) for z in np.arange(-24, 0, .5)] + [(a, 0) for a in np.linspace(TURN, 0, 15)]
    for n, m in silhouette.items():
        print(f"   {n}: minimum {min(clearance(m.rotate([0, 0, float(a)]).translate([0, 0, float(z)]), obstacles, 5) for a, z in steps):.2f}")
    for n, m in burrs.items():
        print(f"   0.3 burr {n}, against the bottom: {clearance(m, bottom):.2f}")

    print("4. TOP DISC GOING DOWN")
    plug = cube(-9.21, 9.21, -29.53, -22.47, 66.9, 70.2)
    fixed = A["Anello alto"] + chambers + group("Condotto", "Cassa") + union(m for k, m in A.items() if k.startswith("Vite") and "2x6" not in k)
    print(f"   control board with the plug: minimum {min(clearance((control_board + plug).translate([0, 0, float(z)]), fixed, 5) for z in np.arange(25, -.1, -.5)):.2f}")

    print("5. BUTTON")
    switch = m3.Manifold.cylinder(4.3, 3.5).translate([0, 0, 81.5])
    print(f"   goes up {travel(A['Tasto'], A['Anello luce'], (0, 0, 1)):.2f}, goes down {travel(A['Tasto'], C['plate'], (0, 0, -1)):.2f} (stopped on the board); gap from a 4.3 high switch: {clearance(A['Tasto'], switch):.2f}")

    print("6. ANTENNA")
    antenna = cube(-39.8, -33.8, -53.4, -35.4, 11.5, 14.6)
    for c in ("Vite", "Cassa", "Cavo piatto", "Cavo USB"):
        print(f"   {c}: {clearance(antenna, group(c), 90):.1f}")

    print("7. USB-C PLUG, overmould pushed in up to y -66, center x -2.4 z 13.13")
    for l, h, r in ((13.6, 8, 1), (13.6, 8, 3), (13.6, 8, 3.99), (12.4, 7, 2.5)):
        g = m3.CrossSection.square([l - 2 * r, h - 2 * r], True).offset(r, m3.JoinType.Round, 2, 64).extrude(40).rotate([90, 0, 0]).translate([-2.4, -66, 13.13])
        print(f"   {l} x {h}, corners {r}: {clearance(g, base):.2f}")


if __name__ == "__main__":
    main()
