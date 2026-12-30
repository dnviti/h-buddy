"""Via di massa aggiunte dopo lo sbroglio, solo dove non toccano niente."""
import math

import pcbnew
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

R = 0.3     # raggio della via


def _poligono(ps):
    return unary_union([Polygon([(pcbnew.ToMM(o.CPoint(i).x), pcbnew.ToMM(o.CPoint(i).y)) for i in range(o.PointCount())]).buffer(0)
                        for o in (ps.Outline(k) for k in range(ps.OutlineCount())) if o.PointCount() > 2])


def cuci(s, prima, passo, limiti, dentro=None):
    """prima = punti da provare per primi; poi una griglia. Restituisce quante via ha messo."""
    b, occ, buchi = s.b, [], []
    for f in b.GetFootprints():
        for p in f.Pads():
            ps = pcbnew.SHAPE_POLY_SET()
            p.TransformShapeToPolygon(ps, pcbnew.B_Cu if f.IsFlipped() else pcbnew.F_Cu, 0, 5000, pcbnew.ERROR_OUTSIDE)
            g = _poligono(ps)
            stesso = p.GetNetname() == "GND"
            occ.append(g.buffer(R + (.1 if stesso else .7 if f.GetReference().startswith("FID") else .22)))
            if p.GetDrillSize().x:
                buchi.append(Point(pcbnew.ToMM(p.GetPosition().x), pcbnew.ToMM(p.GetPosition().y)).buffer(pcbnew.ToMM(max(p.GetDrillSize().x, p.GetDrillSize().y)) / 2 + .15 + .55))
        for g in f.GraphicalItems():
            if g.GetLayer() == pcbnew.Edge_Cuts:
                q = g.GetBoundingBox()
                buchi.append(box(*(pcbnew.ToMM(v) for v in (q.GetLeft(), q.GetTop(), q.GetRight(), q.GetBottom()))).buffer(R + .35))
    massa = []
    for t in b.GetTracks():
        w = pcbnew.ToMM(t.GetWidth(pcbnew.F_Cu) if isinstance(t, pcbnew.PCB_VIA) else t.GetWidth()) / 2
        a, z = (pcbnew.ToMM(t.GetStart().x), pcbnew.ToMM(t.GetStart().y)), (pcbnew.ToMM(t.GetEnd().x), pcbnew.ToMM(t.GetEnd().y))
        g = Point(a) if isinstance(t, pcbnew.PCB_VIA) else LineString([a, z])
        if isinstance(t, pcbnew.PCB_VIA):
            buchi.append(g.buffer(.15 + .15 + .55))
            if t.GetNetname() == "GND":
                massa.append(a)
        if t.GetNetname() != "GND":
            occ.append(g.buffer(w + R + .22))
    for zona in b.Zones():
        g = _poligono(zona.Outline())
        if zona.GetIsRuleArea() and zona.GetDoNotAllowVias():
            occ.append(g.buffer(R))
        elif not zona.GetIsRuleArea() and zona.GetNetname() != "GND" and zona.IsOnLayer(pcbnew.F_Cu):
            occ.append(g.buffer(R + .22))
    for d in b.GetDrawings():
        if d.GetLayer() == pcbnew.F_SilkS:
            q = d.GetBoundingBox()
            occ.append(box(*(pcbnew.ToMM(v) for v in (q.GetLeft(), q.GetTop(), q.GetRight(), q.GetBottom()))))
    pieno = unary_union(occ + buchi)
    x0, y0, x1, y1 = limiti
    griglia = [(x0 + i * passo / 2, y0 + j * passo / 2) for i in range(int((x1 - x0) / passo * 2) + 1) for j in range(int((y1 - y0) / passo * 2) + 1)]
    n = 0
    for k, (x, y) in enumerate(list(prima) + griglia):
        v = s.k(x, y)
        p = (pcbnew.ToMM(v.x), pcbnew.ToMM(v.y))
        if pieno.contains(Point(p)) or (dentro and not dentro(x, y)) or any(math.dist(p, m) < (1.3 if k < len(prima) else passo) for m in massa):
            continue
        s.via("GND", x, y, fissa=False)
        massa.append(p)
        n += 1
    return n
