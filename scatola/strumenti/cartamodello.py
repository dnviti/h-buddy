#!/usr/bin/env python3
"""Cartamodello 1:1 della stoffa e delle guarnizioni di schiuma, misurato sui corpi di step/assieme.step: stoffa/*.svg e stoffa/cartamodello_A4.pdf. Uso: python3 cartamodello.py"""
import json
import math
import os
import sys

sys.dont_write_bytecode = True
import cairo  # noqa: E402
import numpy as np  # noqa: E402
import shapely  # noqa: E402

import profilo  # noqa: E402
from comuni import SCATOLA  # noqa: E402

DIR = os.path.join(SCATOLA, "stoffa")
MM = 72 / 25.4
MARGINE = 15.0      # stoffa in piu' oltre il morso, per tirarla con le dita
RISVOLTO = 7.0      # stoffa dei microfoni oltre il cono: si gira sotto e si rifila a 3 mm
TAGLIETTI, LUNGO_TAGLIETTO = 16, 8.0
q = math.sqrt(.5)
# schiuma: nome nell'assieme -> spessore da comprare (progetto.md e note di montaggio); nell'assieme e' disegnata gia' schiacciata
SCHIUME = {"Guarnizione microfono": (2.0, 4), "Guarnizione cassa": (2.0, 2), "Guarnizione condotto": (3.0, 2), "Guarnizione griglia": (3.0, 2), "Schiuma appoggio": (2.0, 2), "Rondella di schiuma": (1.5, 4)}


def lungo(p):
    return sum(math.dist(a, b) for a, b in zip(p, p[1:]))


# ---------------------------------------------------------------- stoffa della cupola
def misure_stoffa():
    """Percorso della stoffa montata, lungo la sua mezzeria, e telo piatto da cui si ottiene tirandola."""
    g = profilo.taglio(profilo.triangoli("Stoffa cupola"), 160)[0]
    sp = 2 * abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(g, g[1:] + g[:1]))) / 2 / lungo(g + g[:1])
    dentro = max(range(len(g)), key=lambda i: g[i][1] if 79.5 < g[i][0] < 81.2 and g[i][1] < 45 else -1)      # fine nel morso dell'anello basso
    bocca = max(range(len(g)), key=lambda i: g[i][0] if g[i][0] < 60 and g[i][1] < 80 else -1)                # fine sotto la bocca
    lati = [g[dentro:] + g[:dentro], None]
    k = (bocca - dentro) % len(g)
    lati = [lati[0][:k + 1], [lati[0][0], *lati[0][:k - 1:-1]]]
    fuori = max(lati, key=lambda l: max(p[0] for p in l))
    orlo = min(range(len(fuori) // 2), key=lambda i: fuori[i][1])
    cresta = max(range(len(fuori)), key=lambda i: fuori[i][1])
    m = lambda p, giro: lungo(p) - sp / 2 * math.radians(giro)            # dalla faccia esterna alla mezzeria
    A, B, C = m(fuori[orlo:cresta + 1], 180), m(fuori[:orlo + 1], 90), m(fuori[cresta:], 180)
    r_cresta, r_orlo, r_fine = fuori[cresta][0], max(p[0] for p in fuori) - sp / 2, fuori[-1][0]
    dal_centro = r_cresta + A                                              # telo teso piatto fino alla cresta, poi lungo la cupola
    # tirando di t in un verso la stoffa si stringe da sola di t^-0.5 nell'altro: sotto quel limite fa pieghe
    minimo = (dal_centro / r_orlo) ** (2 / 3)
    tiro = math.ceil(minimo * 20 + .2) / 20
    d = dict(spessore=sp, cresta_orlo=A, orlo_morso=B, cresta_fine=C, tiro_minimo=minimo, tiro=tiro, raggio_orlo=dal_centro / tiro, raggio_cresta=r_cresta / tiro)
    d["raggio_taglio"] = (dal_centro + B) / tiro + MARGINE
    d["raggio_foro"] = (r_cresta - C) / tiro
    d["giro_orlo"], d["giro_naturale"], d["giro_foro"] = r_orlo / d["raggio_orlo"], tiro ** -.5, r_fine / d["raggio_foro"]
    # dove finiscono i taglietti la stoffa e' intera: quanto e' larga li', da montata?
    resto, p = LUNGO_TAGLIETTO * tiro, fuori[::-1]
    k = next(i for i in range(1, len(p)) if lungo(p[:i + 1]) > resto)
    d["fine_taglietti"], d["giro_massimo"] = p[k], p[k][0] / (d["raggio_foro"] + LUNGO_TAGLIETTO)
    return d


def misure_microfono():
    """Raggio del cerchio: mezzeria della stoffa dal centro del cappuccio fino in fondo al cono, piu' il risvolto."""
    g = profilo.taglio(profilo.triangoli("Stoffa microfono") - np.array([35.0, 0, 0]), 160)[0]
    sp = max(p[1] for p in g) - 88.0                         # la faccia del cappuccio sta a 88
    k = max(range(len(g)), key=lambda i: math.dist(g[i], g[i - 1]) if min(g[i][0], g[i - 1][0]) < .2 else 0)          # il taglio sull'asse non e' contorno
    mezza = (lungo(g + g[:1]) - math.dist(g[k], g[k - 1]) * (max(g[k][0], g[k - 1][0]) < .2) - sp) / 2
    return math.ceil(mezza + RISVOLTO)


# ---------------------------------------------------------------- schiume
def faccia(corpo, asse, lato):
    """Forma del corpo visto lungo 'asse', con 'lato' come orizzontale: poligono con i fori, e quanto e' spesso."""
    t = profilo.triangoli(corpo, 0.01)
    asse, lato = np.array(asse, float), np.array(lato, float)
    su = np.cross(asse, lato)
    p = np.stack([t @ lato, t @ su], -1)
    a = (p[:, 1, 0] - p[:, 0, 0]) * (p[:, 2, 1] - p[:, 0, 1]) - (p[:, 1, 1] - p[:, 0, 1]) * (p[:, 2, 0] - p[:, 0, 0])
    f = shapely.union_all(shapely.polygons(p[abs(a) > 1e-7]).tolist(), grid_size=1e-3)
    f = max(shapely.get_parts(f), key=lambda x: x.area)
    f = shapely.Polygon(f.exterior, [b for b in f.interiors if shapely.Polygon(b).area > .5])
    return f, float(np.ptp(t @ asse))


def griglia_spianata():
    """La cornice curva tra condotto e cupola, stesa in piano: altezza lungo il profilo della cupola, larghezza lungo il giro."""
    t = profilo.triangoli("Guarnizione griglia", 0.01)
    tr, tz = np.hypot(t[..., 0], t[..., 1]), t[..., 2]
    c = np.array([p for p in profilo.taglio(profilo.triangoli("Cupola", 0.01), 160)[0] if p[0] > 60 and 36 < p[1] < 76])
    c = c[c[:, 0] < np.interp(c[:, 1], *np.array(sorted((w, c[abs(c[:, 1] - w) < 1.5, 0].mean()) for w in np.linspace(37, 75, 77))).T)]       # solo la faccia di dentro
    c = c[c[:, 1].argsort()]
    zz = np.linspace(tz.min(), tz.max(), 200)
    rr = np.interp(zz, c[:, 1], c[:, 0])                                   # raggio interno della cupola a ogni quota
    fuori = (np.interp(tz, zz, rr) - tr < .3).all(1)
    p, r, z = t[fuori], tr[fuori], tz[fuori]
    s = np.concatenate([[0], np.cumsum(np.hypot(np.diff(rr), np.diff(zz)))])
    giro = np.arctan2(p[..., 0], p[..., 1]) - math.pi / 4
    x, y = giro * r, np.interp(z, zz, s)
    f = shapely.union_all([shapely.Polygon(v).buffer(.01) for v in np.stack([x, y], -1)])
    f = max(shapely.get_parts(f), key=lambda g: g.area)
    f = shapely.Polygon(f.exterior, [b for b in f.interiors if shapely.Polygon(b).area > 100]).simplify(.05)
    # lunghezza della striscia, se si preferisce tagliarla dritta: mezzeria della cornice
    striscia = (f.exterior.length + f.interiors[0].length) / 2
    spessa = abs(np.einsum("ij,ij->i", t[:, 0], np.cross(t[:, 1], t[:, 2])).sum() / 6) / f.area
    return f, striscia, spessa


class Tela:
    def __init__(self, ctx):
        self.c = ctx

    def penna(self, sp=0.25, tratto=(), col=(0, 0, 0)):
        self.c.set_line_width(sp)
        self.c.set_dash(tratto)
        self.c.set_source_rgb(*col)

    def arco(self, x, y, r, a=0.0, b=360.0):
        self.c.new_sub_path()
        self.c.arc(x, y, r, math.radians(a), math.radians(b))
        self.c.stroke()

    def rett_tonda(self, x, y, w, h, r):
        """Rettangolo ad angoli tondi centrato in x, y."""
        self.c.new_sub_path()
        for sx, sy, a in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
            self.c.arc(x + sx * (w / 2 - r), y + sy * (h / 2 - r), r, math.radians(a), math.radians(a + 90))
        self.c.close_path()
        self.c.stroke()

    def linea(self, *p):
        self.c.move_to(*p[0])
        for q in p[1:]:
            self.c.line_to(*q)
        self.c.stroke()

    def testo(self, x, y, s, h=3.6, centro=False, gira=0.0):
        self.c.save()
        self.c.set_source_rgb(0, 0, 0)
        self.c.select_font_face("DejaVu Sans")
        self.c.set_font_size(h)
        self.c.translate(x, y)
        self.c.rotate(math.radians(gira))
        e = self.c.text_extents(s)
        self.c.move_to(-e.x_advance / 2 if centro else 0, 0)
        self.c.show_text(s)
        self.c.restore()

    def freccia(self, a, b):
        self.linea(a, b)
        for p, q in ((a, b), (b, a)):
            t = math.atan2(q[1] - p[1], q[0] - p[0])
            for s in (-0.45, 0.45):
                self.linea(p, (p[0] + 4 * math.cos(t + s), p[1] + 4 * math.sin(t + s)))

    def righello(self, x, y, s="Controllo: questa riga deve misurare 100 mm. Stampa al 100%, senza «adatta alla pagina»."):
        self.penna(0.3)
        self.linea((x, y), (x + 100, y))
        for i in range(11):
            self.linea((x + i * 10, y), (x + i * 10, y - (3 if i % 5 else 5)))
        self.testo(x, y + 5, s, 3.2)



def poligono(t, f, x, y):
    """Disegna una faccia con i fori, col centro del riquadro in x, y."""
    x0, y0, x1, y1 = f.bounds
    for anello in (f.exterior, *f.interiors):
        t.linea(*[(x + px - (x0 + x1) / 2, y - (py - (y0 + y1) / 2)) for px, py in anello.coords])


num = lambda v, c=0: f"{v:.{c}f}".replace(".", ",")


def pagina_stoffa(t, m):
    """Mezzo cerchio su A4 orizzontale: si taglia la stoffa piegata in due."""
    s = m["stoffa"]
    cx, cy, R = 148.5, 172.0, s["raggio_taglio"]
    t.testo(12, 12, "H-Buddy, stoffa della cupola: mezzo cartamodello, scala 1:1", 5)
    t.testo(12, 18.5, f"Piega la stoffa in due e metti la piega sulla riga in basso. Taglia un cerchio di {num(2 * R)} mm e il foro al centro. Ne serve uno.", 3.5)
    t.testo(12, 24, "Mai provato su stoffa vera: taglia prima una copia di prova.", 3.5)
    t.penna(0.5)
    t.arco(cx, cy, R, 180, 360)
    t.penna(0.35, (6, 2, 1, 2))
    t.linea((cx - R, cy), (cx + R, cy))
    t.testo(cx, cy + 5, "PIEGA DELLA STOFFA", 3.6, True)
    t.penna(0.25, (2, 1.5), (0.75, 0.1, 0.1))
    t.arco(cx, cy, s["raggio_orlo"], 180, 360)
    t.penna(0.25, (2, 1.5), (0.1, 0.3, 0.7))
    t.arco(cx, cy, s["raggio_cresta"], 180, 360)
    t.testo(cx, cy - s["raggio_orlo"] - 1.5, f"riga rossa: segnala col pennarello lavabile. A stoffa tesa arriva sull'orlo basso (Ø {num(2 * s['raggio_orlo'])})", 3, True)
    t.testo(cx, cy - s["raggio_cresta"] - 1.5, f"riga blu: a stoffa tesa arriva sulla cresta (Ø {num(2 * s['raggio_cresta'])})", 3, True)
    t.penna(0.5)
    r = s["raggio_foro"]
    t.arco(cx, cy, r, 180, 360)
    for k in range(TAGLIETTI // 2):
        a = 180 + (k + .5) * 360 / TAGLIETTI
        c, w = math.cos(math.radians(a)), math.sin(math.radians(a))
        t.linea((cx + c * r, cy + w * r), (cx + c * (r + LUNGO_TAGLIETTO), cy + w * (r + LUNGO_TAGLIETTO)))
    for k, riga in enumerate((f"foro Ø {num(2 * r)}", f"con {TAGLIETTI} taglietti", f"da {num(LUNGO_TAGLIETTO)} mm")):
        t.testo(cx, cy - 11 + 4.2 * k, riga, 2.8, True)
    t.penna(0.4)
    t.freccia((cx - 30, cy - 68), (cx + 30, cy - 68))
    t.testo(cx, cy - 70.5, "verso in cui la stoffa si allunga di più", 3.2, True)
    for a in range(180, 361, 45):        # tacche per tirare in croce: otto in tutto
        c, w = math.cos(math.radians(a)), math.sin(math.radians(a))
        t.linea((cx + c * (R - 6), cy + w * (R - 6)), (cx + c * R, cy + w * R))
    t.testo(12, 186, f"Montata è tirata del {num(100 * (s['tiro'] - 1))}%: sul bordo della bocca arriva al {num(100 * (s['giro_massimo'] - 1))}%. Serve una rete che si allunghi di almeno il 60% in tutti i versi.", 3.2)
    t.righello(20, 197)


def pagina_piccoli(t, m):
    f = m["forme"]
    sp = lambda n: num(SCHIUME[n][0], 1).replace(",0", "")
    t.testo(12, 12, "H-Buddy, stoffa dei microfoni e guarnizioni di schiuma, scala 1:1", 5)
    r = m["microfono"]
    t.penna(0.5)
    for i in range(4):
        t.arco(32 + i * 42, 38, r)
    t.testo(12, 63, f"Stoffa dei microfoni: 4 cerchi da {num(2 * r)} mm. Il centro resta in vista. Dopo averli infilati, rifila il risvolto a 3 mm.", 3.4)
    t.testo(188, 22, "Dischetti di schiuma a celle chiuse", 3.6)
    y = 32
    for n, riga in (("Guarnizione microfono", "microfoni: Ø 6,4, foro Ø 2,5"), ("Rondella di schiuma", "orecchie delle camere: Ø 8, foro Ø 5,2"), ("Schiuma appoggio", "appoggi alti del fondo: Ø 9")):
        t.penna(0.5)
        for i in range(SCHIUME[n][1]):
            poligono(t, f[n], 194 + i * 11, y)
        t.testo(238, y - 1, f"{SCHIUME[n][1]} pezzi, spessi {sp(n)} mm", 3.2)
        t.testo(238, y + 3.2, riga, 2.9)
        y += 13
    for k, (n, riga) in enumerate((("Guarnizione cassa", "sotto la flangia delle casse"), ("Guarnizione condotto", "tra cassa e condotto"))):
        x = 38 + k * 112
        t.penna(0.5)
        for i in range(2):
            poligono(t, f[n], x + i * 52, 96)
        t.testo(x - 23, 125, f"Schiuma {sp(n)} mm, 2 pezzi: {riga}", 3.4)
    t.testo(253, 80, "46 × 46 mm", 3.2)
    t.testo(253, 85, "cassa: foro Ø 40,5", 3.2)
    t.testo(253, 90, "condotto: vuoto 41 × 41", 3.2)
    g = f["Guarnizione griglia"]
    t.penna(0.5)
    for i in range(2):
        poligono(t, g, 46 + i * 74, 158)
    t.testo(12, 189, f"Schiuma adesiva {sp('Guarnizione griglia')} mm, 2 cornici: bordo curvo dei condotti, contro la cupola. Oppure una striscia larga 2,5 e lunga {num(m['striscia'])} mm, senza lasciare fessure.", 3.2)
    for k, riga in enumerate(("La schiuma va tutta a celle chiuse.", "Queste cornici chiudono l'aria:", "una fessura si sente nei bassi.")):
        t.testo(166, 150 + 5 * k, riga, 3.4)
    t.righello(166, 178, "Controllo: 100 mm. Stampa al 100%.")


def main():
    m = dict(stoffa=misure_stoffa(), microfono=misure_microfono(), forme={}, schiacciate={})
    vista = {"Guarnizione microfono": ((0, 0, 1), (1, 0, 0)), "Schiuma appoggio": ((0, 0, 1), (1, 0, 0)), "Rondella di schiuma": ((0, 0, 1), (1, 0, 0)), "Guarnizione cassa": ((q, q, 0), (q, -q, 0)), "Guarnizione condotto": ((q, q, 0), (q, -q, 0))}
    for n, (asse, lato) in vista.items():
        m["forme"][n], m["schiacciate"][n] = faccia(n, asse, lato)
    m["forme"]["Guarnizione griglia"], m["striscia"], m["schiacciate"]["Guarnizione griglia"] = griglia_spianata()
    os.makedirs(DIR, exist_ok=True)
    W, H = 297, 210
    pdf = cairo.PDFSurface(os.path.join(DIR, "cartamodello_A4.pdf"), W * MM, H * MM)
    c = cairo.Context(pdf)
    c.scale(MM, MM)
    for f in (pagina_stoffa, pagina_piccoli):
        f(Tela(c), m)
        c.show_page()
    pdf.finish()
    for nome, f in (("stoffa_cupola", pagina_stoffa), ("microfoni_e_guarnizioni", pagina_piccoli)):
        svg = cairo.SVGSurface(os.path.join(DIR, nome + ".svg"), W, H)
        svg.set_document_unit(cairo.SVGUnit.MM)
        f(Tela(cairo.Context(svg)), m)
        svg.finish()
    s = {k: round(v, 3) if isinstance(v, float) else v for k, v in m["stoffa"].items()}
    dati = dict(stoffa=s, cerchio_microfoni=round(2 * m["microfono"], 1), striscia_griglia=round(m["striscia"], 1),
                schiume={n: dict(spessore=SCHIUME[n][0], pezzi=SCHIUME[n][1], montata=round(m["schiacciate"][n], 2), ingombro=[round(f.bounds[2] - f.bounds[0], 1), round(f.bounds[3] - f.bounds[1], 1)],
                                 fori=[round(2 * math.sqrt(shapely.Polygon(i).area / math.pi), 2) for i in f.interiors]) for n, f in m["forme"].items()})
    with open(os.path.join(DIR, "misure.json"), "w") as f:
        json.dump(dati, f, ensure_ascii=False, indent=1)
    print(json.dumps(dati, ensure_ascii=False, indent=1))
    assert s["giro_orlo"] >= s["giro_naturale"], "attorno all'orlo la stoffa farebbe pieghe"


if __name__ == "__main__":
    main()
