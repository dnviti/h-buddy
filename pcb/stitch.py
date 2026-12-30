"""Ground vias added after routing, only where they touch nothing."""
import math

import pcbnew
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

R = 0.3     # via radius


def _polygon(ps):
    return unary_union([Polygon([(pcbnew.ToMM(o.CPoint(i).x), pcbnew.ToMM(o.CPoint(i).y)) for i in range(o.PointCount())]).buffer(0)
                        for o in (ps.Outline(k) for k in range(ps.OutlineCount())) if o.PointCount() > 2])


def stitch(s, first, step, limits, inside=None):
    """first = points to try first; then a grid. Returns how many vias it placed."""
    b, occupied, holes = s.b, [], []
    for f in b.GetFootprints():
        for p in f.Pads():
            ps = pcbnew.SHAPE_POLY_SET()
            p.TransformShapeToPolygon(ps, pcbnew.B_Cu if f.IsFlipped() else pcbnew.F_Cu, 0, 5000, pcbnew.ERROR_OUTSIDE)
            g = _polygon(ps)
            same = p.GetNetname() == "GND"
            occupied.append(g.buffer(R + (.1 if same else .7 if f.GetReference().startswith("FID") else .22)))
            if p.GetDrillSize().x:
                holes.append(Point(pcbnew.ToMM(p.GetPosition().x), pcbnew.ToMM(p.GetPosition().y)).buffer(pcbnew.ToMM(max(p.GetDrillSize().x, p.GetDrillSize().y)) / 2 + .15 + .55))
        for g in f.GraphicalItems():
            if g.GetLayer() == pcbnew.Edge_Cuts:
                q = g.GetBoundingBox()
                holes.append(box(*(pcbnew.ToMM(v) for v in (q.GetLeft(), q.GetTop(), q.GetRight(), q.GetBottom()))).buffer(R + .35))
    ground = []
    for t in b.GetTracks():
        w = pcbnew.ToMM(t.GetWidth(pcbnew.F_Cu) if isinstance(t, pcbnew.PCB_VIA) else t.GetWidth()) / 2
        a, z = (pcbnew.ToMM(t.GetStart().x), pcbnew.ToMM(t.GetStart().y)), (pcbnew.ToMM(t.GetEnd().x), pcbnew.ToMM(t.GetEnd().y))
        g = Point(a) if isinstance(t, pcbnew.PCB_VIA) else LineString([a, z])
        if isinstance(t, pcbnew.PCB_VIA):
            holes.append(g.buffer(.15 + .15 + .55))
            if t.GetNetname() == "GND":
                ground.append(a)
        if t.GetNetname() != "GND":
            occupied.append(g.buffer(w + R + .22))
    for zone in b.Zones():
        g = _polygon(zone.Outline())
        if zone.GetIsRuleArea() and zone.GetDoNotAllowVias():
            occupied.append(g.buffer(R))
        elif not zone.GetIsRuleArea() and zone.GetNetname() != "GND" and zone.IsOnLayer(pcbnew.F_Cu):
            occupied.append(g.buffer(R + .22))
    for d in b.GetDrawings():
        if d.GetLayer() == pcbnew.F_SilkS:
            q = d.GetBoundingBox()
            occupied.append(box(*(pcbnew.ToMM(v) for v in (q.GetLeft(), q.GetTop(), q.GetRight(), q.GetBottom()))))
    full = unary_union(occupied + holes)
    x0, y0, x1, y1 = limits
    grid = [(x0 + i * step / 2, y0 + j * step / 2) for i in range(int((x1 - x0) / step * 2) + 1) for j in range(int((y1 - y0) / step * 2) + 1)]
    n = 0
    for k, (x, y) in enumerate(list(first) + grid):
        v = s.k(x, y)
        p = (pcbnew.ToMM(v.x), pcbnew.ToMM(v.y))
        if full.contains(Point(p)) or (inside and not inside(x, y)) or any(math.dist(p, m) < (1.3 if k < len(first) else step) for m in ground):
            continue
        s.via("GND", x, y, locked=False)
        ground.append(p)
        n += 1
    return n
