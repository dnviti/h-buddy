#!/usr/bin/env python3
"""Versione ESP32-S31. Genera schema.svg, millefori.svg e componenti.json da un solo elenco di collegamenti.

Prima di disegnare controlla che ogni rete unisca sulla basetta tutti e soli i suoi piedini.
Uso: python3 prototipo/genera.py
"""
import html
import json
import pathlib

QUI = pathlib.Path(__file__).resolve().parent
P, COLONNE, RIGHE = 2.54, 27, 22
LARGA, ALTA = 80.0, 60.0
X0, Y0 = (LARGA - (COLONNE - 1) * P) / 2, (ALTA - (RIGHE - 1) * P) / 2

# rete: (colore, descrizione, piedini, percorsi sul lato saldature)
RETI = {
    "5V": ("#d62828", "5 V dalla CoreBoard", ["H1.39", "H1.40", "U2.VIN", "U2.SD", "U2.GAIN", "U3.VIN", "U3.GAIN", "C1.+", "C2.+", "D1.A"],
           ["W02-W03", "W03-Y03-Y08", "Y08-Z08-Z14", "Z14-Z15-X15-X14", "X14-W14", "W14-W17-J17-J18", "J18-H18-H14", "H16-E16-E14", "E14-E05-D05"]),
    "GND": ("#222222", "massa", ["H1.33", "H1.34", "H1.37", "H1.38", "U2.GND", "U3.GND", "C1.-", "C2.-", "J1.2", "J2.2", "J3.2", "J4.2", "J6.2"],
           ["T02-T03", "T02-T01-V01-V02", "V02-V03", "V01-AA01-AA08", "AA08-AA13-Y13-Y14", "Y14-Y16-M16-M18-L18", "L18-L19-G19-G14", "G17-A17-A07-B07", "Y13-Y11-S11-S09-R09", "R09-P09", "P09-N09", "N09-L09"]),
    "3V3": ("#f77f00", "3,3 V", ["H1.35", "H1.36", "J1.1", "J2.1", "J3.1", "J4.1", "R7.1"],
           ["U02-U03", "U03-U05-W05-W10-R10", "R10-P10", "P10-N10", "N10-L10", "L10-F10-F08"]),
    "CLK_ESP": ("#7fb7c4", "clock dei microfoni, prima di R1", ["H1.13", "R1.1"], ["J02-J01-C01-C06-G06-G05"]),
    "CLK_MIC": ("#1864ab", "clock dei quattro microfoni", ["R1.2", "J1.3", "J2.3", "J3.3", "J4.3"],
           ["G09-G08-L08", "L08-N08", "N08-P08", "P08-R08"]),
    "BCLK_ESP": ("#8fd3a5", "clock delle casse, prima di R2", ["H1.14", "R2.1"], ["J03-J05"]),
    "BCLK": ("#1d7a8c", "clock delle casse", ["R2.2", "U2.BCLK", "U3.BCLK"], ["J09-J13-C13-C14", "J13-U13-U14"]),
    "WS": ("#2a9d4b", "canale delle casse", ["H1.16", "U2.LRC", "U3.LRC"], ["K03-K14-T14", "K11-B11-B14"]),
    "MIC_A": ("#7b2cbf", "dati dei microfoni 1 e 2", ["H1.18", "J1.4", "J2.4"], ["L03-L07", "L07-N07"]),
    "MIC_B": ("#b5179e", "dati dei microfoni 3 e 4", ["H1.20", "J3.4", "J4.4"], ["M03-M05-P05-P07", "P07-R07"]),
    "AMP_DIN": ("#00a6c8", "suono verso gli amplificatori", ["H1.22", "U2.DIN", "U3.DIN"], ["N03-N04-X04-X13-V13-V14", "V14-V15-D15-D14"]),
    "SD_DX": ("#8d6e33", "scelta del canale destro", ["R7.2", "U3.SD"], ["F12-F14"]),
    "TASTO": ("#6a994e", "tasto parla / ferma", ["H1.10", "J6.1"], ["H03-H04-B04-B06"]),
    "LUCE_ESP": ("#b5838d", "comando della luce", ["H1.12", "R6.1"], ["I03-I05"]),
    "LUCE": ("#6d597a", "comando della luce, dopo R6", ["R6.2", "J6.3"], ["I09-I07-D07-D08-B08"]),
    "5V_LUCE": ("#ff5d3b", "alimentazione della luce", ["D1.K", "J6.4"], ["D09-B09"]),
}
# J2 della CoreBoard: numero del piedino -> nome (schema ufficiale V1.0, foglio 2)
J2 = {1: "GND", 2: "GND", 3: "58 TX0", 4: "59 RX0", 5: "61 BOOT", 6: "60", 7: "2", 8: "GND", 9: "0", 10: "3", 11: "49", 12: "1", 13: "47", 14: "48",
      15: "45", 16: "46", 17: "43", 18: "44", 19: "40", 20: "42", 21: "39", 22: "38", 23: "37", 24: "36", 25: "35", 26: "20", 27: "21", 28: "22",
      29: "23", 30: "24", 31: "25", 32: "4", 33: "GND", 34: "GND", 35: "3V3", 36: "3V3", 37: "GND", 38: "GND", 39: "5V", 40: "5V"}
AMP = "LRC BCLK DIN GAIN SD GND VIN".split()


def nome(c, r):
    return (chr(65 + c) if c < 26 else "A" + chr(39 + c)) + f"{r:02d}"


def foro(s):
    lettere, r = s[:-2], int(s[-2:])
    return (ord(lettere) - 65 if len(lettere) == 1 else 26 + ord(lettere[1]) - 65), r


def xy(c, r):
    return X0 + c * P, Y0 + (r - 1) * P


FORI = {f"H1.{n}": (3 + (n - 1) // 2, 2 if n % 2 else 3) for n in J2}
for i, n in enumerate(AMP):
    FORI["U3." + n], FORI["U2." + n] = (1 + i, 14), (19 + i, 14)
for i in range(4):
    for j in range(4):
        FORI[f"J{j + 1}.{i + 1}"] = (11 + 2 * j, 10 - i)
    FORI[f"J6.{i + 1}"] = (1, 6 + i)
for r, c, y in (("R1", 6, 5), ("R6", 8, 5), ("R2", 9, 5)):
    FORI[r + ".1"], FORI[r + ".2"] = (c, y), (c, y + 4)
FORI |= {"R7.1": (5, 8), "R7.2": (5, 12), "D1.A": (3, 5), "D1.K": (3, 9),
         "C1.+": (24, 8), "C1.-": (26, 8), "C2.+": (9, 18), "C2.-": (11, 18)}
VALORI = {"R1": "47 Ω", "R2": "47 Ω", "R6": "330 Ω", "R7": "300 k", "D1": "1N4007"}


def controlla():
    assert len(set(FORI.values())) == len(FORI), "due piedini nello stesso foro"
    usati = [p for r in RETI.values() for p in r[2]]
    assert len(usati) == len(set(usati)), "piedino in due reti"
    tipo = {v: k for k, v in FORI.items()}
    lati, nodi, giunte = {}, {}, {}
    for rete, (_, _, piedini, percorsi) in RETI.items():
        grafo = {}
        for perc in percorsi:
            ang = [foro(s) for s in perc.split("-")]
            for e in (ang[0], ang[-1]):
                giunte.setdefault(e, set()).add(rete)
            for a, b in zip(ang, ang[1:]):
                assert (a[0] == b[0]) != (a[1] == b[1]), perc
                d = ((b[0] > a[0]) - (b[0] < a[0]), (b[1] > a[1]) - (b[1] < a[1]))
                while a != b:
                    n = (a[0] + d[0], a[1] + d[1])
                    assert 0 <= n[0] < COLONNE and 1 <= n[1] <= RIGHE
                    k = frozenset((a, n))
                    assert lati.setdefault(k, rete) == rete, f"fili sovrapposti {perc}"
                    grafo.setdefault(a, set()).add(n)
                    grafo.setdefault(n, set()).add(a)
                    for q in (a, n):
                        nodi.setdefault(q, set()).add(rete)
                        assert q not in tipo or tipo[q] in piedini, f"{rete} passa su {tipo.get(q)}"
                    a = n
        visti, coda = set(), [FORI[piedini[0]]]
        while coda:
            q = coda.pop()
            if q not in visti:
                visti.add(q)
                coda += grafo.get(q, ())
        assert {FORI[p] for p in piedini} <= visti, f"{rete} incompleta"
    incroci = [q for q, r in nodi.items() if len(r) > 1]
    assert all(len(nodi[q]) == 2 and q not in giunte for q in incroci), "saldatura sopra un incrocio"
    return incroci


INCROCI = controlla()


class Svg:
    def __init__(self, w, h):
        self.w, self.h, self.o = w, h, []

    def rett(self, x, y, w, h, **k):
        self.o.append(f'<rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" {self.a(k)}/>')

    def cerchio(self, x, y, r, **k):
        self.o.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{r:.2f}" {self.a(k)}/>')

    def linea(self, pts, colore, sp, **k):
        p = " ".join(f"{x:.2f},{y:.2f}" for x, y in pts)
        self.o.append(f'<polyline points="{p}" fill="none" stroke="{colore}" stroke-width="{sp}" stroke-linejoin="round" '
                      f'stroke-linecap="round" {self.a(k)}/>')

    def testo(self, x, y, t, sz=3.2, colore="#1c2733", anc="start", peso="normal", alone=False):
        base = f'<text x="{x:.2f}" y="{y:.2f}" font-size="{sz}" text-anchor="{anc}" font-weight="{peso}"'
        if alone:
            self.o.append(f'{base} fill="#fff" stroke="#fff" stroke-width="{sz * .35:.2f}" stroke-linejoin="round">{html.escape(t)}</text>')
        self.o.append(f'{base} fill="{colore}">{html.escape(t)}</text>')

    @staticmethod
    def a(k):
        return " ".join(f'{n.replace("_", "-")}="{v}"' for n, v in k.items())

    def salva(self, nome_file, mm=True):
        u = "mm" if mm else ""
        (QUI / nome_file).write_text(
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}{u}" height="{self.h}{u}" viewBox="0 0 {self.w} {self.h}" '
            f'font-family="DejaVu Sans, Arial, sans-serif"><rect width="100%" height="100%" fill="#ffffff"/>\n'
            + "\n".join(self.o) + "\n</svg>\n", encoding="utf-8")


# ---------------------------------------------------------------- millefori
S = 2.4  # ingrandimento rispetto al vero


def basetta(g, ox, oy, sotto):
    def pt(x, y):
        return ox + ((LARGA - x) if sotto else x) * S, oy + (ALTA - y) * S

    def fo(q):
        return pt(*xy(*q))

    def corpo(x0, y0, x1, y1, etichetta="", dy=6, **k):
        (ax, ay), (bx, by) = pt(x0, y1), pt(x1, y0)
        g.rett(min(ax, bx), ay, abs(bx - ax), by - ay, **k)
        if etichetta:
            g.testo((ax + bx) / 2, ay + dy, etichetta, 3.6, anc="middle", peso="bold", alone=True)

    g.rett(ox, oy, LARGA * S, ALTA * S, rx=2, fill="#e3efe5", stroke="#3c7a50", stroke_width=.7)
    nomi = []
    if not sotto:
        corpo(11.9, 3.2, 65.6, 11.1, fill="#33415c", fill_opacity=.25, stroke="#33415c", stroke_width=.6, rx=1)
        for x0, t in ((8.2, "U3 · cassa DESTRA"), (54.0, "U2 · cassa SINISTRA")):
            corpo(x0, 34.1, x0 + 17.8, 53.5, fill="#3a86ff", fill_opacity=.18, stroke="#0353a4", stroke_width=.5, rx=1)
            g.testo(*pt(x0 + 8.9, 43.2), t, 3.1, anc="middle", peso="bold", alone=True)
            for dx, segno in ((7.1, "−"), (10.6, "+")):
                g.cerchio(*pt(x0 + dx, 49), 2.6, fill="#fff", stroke="#0353a4", stroke_width=.6)
                g.testo(pt(x0 + dx, 49)[0], pt(x0 + dx, 49)[1] + 1.4, segno, 4, anc="middle", peso="bold")
        for ref, t in (("J1", "M1"), ("J2", "M2"), ("J3", "M3"), ("J4", "M4"), ("J6", "J6")):
            q = [FORI[k] for k in FORI if k.startswith(ref + ".")]
            (x0, y0), (x1, y1) = xy(*min(q)), xy(*max(q))
            corpo(x0 - 1.4, y0 - 1.4, x1 + 1.4, y1 + 1.4, fill="#ffffff", stroke="#555", stroke_width=.5, rx=1)
            nomi.append((*pt(x0, y1 + 2), t))
        for ref, y0, y1 in (("C1", -13.2, 1), ("C2", -1, 11.6)):
            x, y = xy(FORI[ref + ".+"][0] + 1, FORI[ref + ".+"][1])
            corpo(x - 4.1, y + y0, x + 4.1, y + y1, ref + " coricato", 14, fill="#7fa7d8", fill_opacity=.5, stroke="#224", stroke_width=.5, rx=2)
        for ref in ("R1", "R2", "R6", "R7", "D1"):
            a, b = [FORI[k] for k in FORI if k.startswith(ref + ".")]
            (x1, y1), (x2, y2) = xy(*a), xy(*b)
            g.linea([pt(x1, y1), pt(x2, y2)], "#666", .7)
            mx, my = (x1 + x2) / 2, (y1 + y2) / 2
            if ref == "D1":
                corpo(mx - 1.1, my - 2.6, mx + 1.1, my + 2.6, fill="#30343b")
                corpo(mx - 1.1, my + 1.5, mx + 1.1, my + 2.1, fill="#ffffff")
            else:
                corpo(mx - 1.1, my - 3.1, mx + 1.1, my + 3.1, fill="#e6c79c", stroke="#7a5b2b", stroke_width=.3)
            g.testo(pt(mx, my)[0], pt(mx, my)[1] + 1.1, ref, 2.7, "#fff" if ref == "D1" else "#1c2733", "middle", "bold")
    occ = {v: k for k, v in FORI.items()}
    for c in range(COLONNE):
        for r in range(1, RIGHE + 1):
            x, y = fo((c, r))
            if (c, r) not in occ and not (not sotto and any(a <= c <= b and u <= r <= v for a, b, u, v in COPERTI)):
                g.cerchio(x, y, .85, fill="#c9b27a", stroke="none")
                g.cerchio(x, y, .5, fill="#ffffff")
    for x, y, t in nomi:
        g.testo(x, y, t, 2.9, anc="middle", peso="bold", alone=True)
    rete_di = {p: k for k, v in RETI.items() for p in v[2]}
    if sotto:
        for largo in (True, False):
            for k, (col, _, _, percorsi) in RETI.items():
                sp = 1.7 if k in ("5V", "GND") else 1.15
                for perc in percorsi:
                    g.linea([fo(foro(s)) for s in perc.split("-")], "#ffffff" if largo else col, sp + 1 if largo else sp, opacity=.9 if largo else 1)
        for col, _, _, percorsi in RETI.values():
            for perc in percorsi:
                for s in (perc.split("-")[0], perc.split("-")[-1]):
                    g.cerchio(*fo(foro(s)), 1.35, fill=col, stroke="#fff", stroke_width=.3)
    for q, p in occ.items():
        x, y = fo(q)
        ref, pin = p.split(".")
        col = RETI[rete_di[p]][0] if p in rete_di else "#9aa5b1"
        g.cerchio(x, y, 1.9 if p in rete_di or ref != "H1" else 1.5, fill=col, stroke="#ffffff", stroke_width=.35)
        g.cerchio(x, y, .7, fill="#ffffff")
        if ref == "H1":
            if p in rete_di or pin in ("1", "2"):
                g.testo(x, y + (5 if q[1] == 2 else -2.6), pin, 2.2, "#111", "middle", "bold", True)
        elif ref in ("U2", "U3"):
            g.testo(x, y + 4.7, pin, 1.95, "#111", "middle", "bold", True)
        elif sotto and ref[0] in "RDC":
            g.testo(x, y + (4.4 if pin in ("1", "A") else -2.6), f"{ref}.{pin}", 2, "#111", "middle", alone=True)
        elif sotto:
            g.testo(x + 2.4, y - 1.4, f"{ref}.{pin}", 2, "#111", alone=True)
        elif ref[0] == "J":
            g.testo(x + 3.6, y + .9, pin, 2.4, "#111", alone=True)
        elif ref[0] == "C":
            g.testo(x, y - 2.4, pin.replace("-", "−"), 3.4, "#111", "middle", "bold", True)
    for c in range(COLONNE):
        x, _ = fo((c, 1))
        g.testo(x, oy - 1.8, nome(c, 1)[:-2], 3, "#445", "middle")
        g.testo(x, oy + ALTA * S + 4, nome(c, 1)[:-2], 3, "#445", "middle")
    for r in range(1, RIGHE + 1):
        _, y = fo((0, r))
        g.testo(ox - 2, y + 1, f"{r:02d}", 3, "#445", "end")
        g.testo(ox + LARGA * S + 2, y + 1, f"{r:02d}", 3, "#445")


# fori nascosti dalle parti nella vista dall'alto: colonne e righe comprese
COPERTI = [(1, 7, 15, 20), (19, 25, 15, 20), (24, 26, 3, 7), (9, 11, 19, 22), (3, 3, 6, 8), (5, 5, 9, 11), (6, 6, 6, 8), (8, 9, 6, 8)]


def disposizione(g, ox, oy, k):
    """Le due schede viste da sopra, davanti in alto."""
    def pt(x, y):
        return ox + x * k, oy + (62 - y) * k

    def ret(x0, y0, x1, y1, t="", sz=3, **a):
        px, py = pt(x0, y1)
        g.rett(px, py, (x1 - x0) * k, (y1 - y0) * k, **a)
        if t:
            g.testo(px + (x1 - x0) * k / 2, py + (y1 - y0) * k / 2 + 1, t, sz, anc="middle", peso="bold")
    ret(0, 0, 80, 60, "MILLEFORI", 4, rx=1, fill="#e3efe5", stroke="#3c7a50", stroke_width=.6)
    ret(8.2, 34.1, 26, 53.5, "U3", fill="#d5e4ff", stroke="#0353a4", stroke_width=.4)
    ret(54, 34.1, 71.8, 53.5, "U2", fill="#d5e4ff", stroke="#0353a4", stroke_width=.4)
    cx, cy = 6.2, -58
    ret(cx, cy, cx + 65, cy + 55, rx=2, fill="#d9dee8", stroke="#33415c", stroke_width=.6)
    ret(cx - 6, cy + 9.2, cx, cy + 31.2, fill="#f4a261", stroke="#c4681f", stroke_width=.4)
    ret(cx, cy + 9.2, cx + 24, cy + 31.2, "ESP32-S31", 2.8, fill="#f3f5f8", stroke="#33415c", stroke_width=.4)
    ret(cx + 49.3, cy + 19.9, cx + 68.5, cy + 36.5, "RETE", 2.8, fill="#b8c0cc", stroke="#4a5568", stroke_width=.4)
    ret(cx + 45.7, cy + 11.8, cx + 70, cy + 18.5, "USB-A", 2.6, fill="#b8c0cc", stroke="#4a5568", stroke_width=.4)
    ret(cx + 26.9, cy - 1, cx + 35.8, cy + 7.5, "UART", 2.4, fill="#8fd3a5", stroke="#1b6b33", stroke_width=.6)
    ret(cx + 39.2, cy - 1, cx + 48.2, cy + 7.5, "DBG", 2.4, fill="#b8c0cc", stroke="#4a5568", stroke_width=.4)
    ret(cx + 6.3, cy + 49.5, cx + 58.7, 11.1, "cavo piatto 2×20", 3, fill="#6b7a99", fill_opacity=.45, stroke="#33415c", stroke_width=.4)
    g.testo(pt(cx - 6, 0)[0], pt(0, cy + 6)[1], "antenna", 2.8, "#c4681f")
    g.testo(pt(40, 0)[0], pt(0, 63.5)[1], "DAVANTI", 3.2, "#445", "middle", "bold")
    g.testo(pt(cx + 31, 0)[0], pt(0, cy - 5)[1], "DIETRO · alimentatore qui", 3.2, "#1b6b33", "middle", "bold")


def millefori():
    g = Svg(430, 372)
    g.testo(12, 12, "H-Buddy (ESP32-S31): millefori 6 × 8 cm, 27 × 22 fori, passo 2,54 mm", 7, peso="bold")
    g.testo(12, 19, "Disegno in scala 2,4 : 1. Lettere = colonne, numeri = righe da dietro verso davanti. Il foro A01 è lo stesso nelle due viste.", 4)
    g.testo(14, 31, "1 · LATO COMPONENTI (davanti in alto)", 5.5, peso="bold")
    basetta(g, 14, 40, False)
    g.testo(222, 31, "2 · LATO SALDATURE (specchiato: la basetta girata come un libro)", 5.5, peso="bold")
    basetta(g, 224, 40, True)
    y = 203
    g.testo(14, y, "3 · FILI, da foro a foro (fili isolati; si saldano ai capi e nelle giunte segnate)", 5.5, peso="bold")
    y += 7
    for i, (k, (col, desc, _, perc)) in enumerate(RETI.items()):
        yy = y + i * 6
        t = " · ".join(perc)
        g.linea([(14, yy - 1.2), (22, yy - 1.2)], col, 1.8 if k in ("5V", "GND") else 1.2)
        g.testo(24, yy, k, 3.5, peso="bold")
        g.testo(47, yy, desc, 3.2)
        meta = t if len(t) < 125 else t[:t.rfind(" · ", 0, 125)]
        g.testo(111, yy, meta, 2.95)
        if meta != t:
            y += 4.6
            g.testo(111, yy + 4.6, t[len(meta) + 3:], 2.95)
    fine = y + len(RETI) * 6
    g.testo(318, 203, "4 · LE DUE SCHEDE", 5.5, peso="bold")
    disposizione(g, 322, 210, .85)
    x, y = 316, 0
    kx, ky = 24, fine + 14
    g.testo(14, fine + 8, "5 · BASETTA COMANDI (uguale a prima)", 5.5, peso="bold")

    def pc(a, b):
        return kx + a * 1.5, ky + (30 - b) * 1.5
    g.rett(kx, ky, 35 * 1.5, 30 * 1.5, rx=1, fill="#e3efe5", stroke="#3c7a50", stroke_width=.6)
    for yy in (2.2, 27.8):
        g.cerchio(*pc(2.2, yy), 1.5, fill="#fff", stroke="#c9b27a", stroke_width=.8)
    ax, ay = pc(13.76, 22.27)
    g.rett(ax, ay, 18, 18, rx=1, fill="#fff", stroke="#333", stroke_width=.6)
    g.testo(*pc(19.76, 15.6), "TASTO", 3.2, anc="middle", peso="bold")
    g.cerchio(*pc(7.06, 16.27), 7.5, fill="#fff", stroke="#6d597a", stroke_width=.7)
    g.testo(*pc(7.06, 15.6), "LUCE", 3, anc="middle", peso="bold")
    for t, i in (("Mezza PY-3cmx7cm, 35 × 30 mm, lato componenti.", 0), ("J6.1 → foro D05 del tasto", 1), ("J6.2 → foro I07 del tasto e GND della luce", 2),
                 ("J6.3 → DIN della luce", 3), ("J6.4 → 5V della luce", 4)):
        g.testo(84, ky + 8 + i * 6, t, 3.5)
    for i, t in enumerate((f"Fili che si scavalcano senza toccarsi: {len(INCROCI)} punti.",
                           "Pallino pieno a metà basetta = giunta tra fili della stessa rete, saldata in un foro libero.",
                           "Fili 5V e GND: 0,2 mm² o più; gli altri AWG30.",
                           "M1–M4 sono i cavetti J1–J4. Connettore H1: i numeri sono quelli di J2 sulla CoreBoard. I piedini grigi non si collegano.")):
        g.testo(200, ky + 8 + i * 6, t, 3.5)
    g.linea([(200, ky + 36), (200 + 20 * S, ky + 36)], "#111", 1)
    g.testo(200 + 20 * S + 3, ky + 37.2, "20 mm veri (viste 1 e 2)", 3.5)
    g.h = round(ky + 52)
    g.salva("millefori.svg")


# ---------------------------------------------------------------- schema
def schema():
    g = Svg(1500, 1050)
    g.testo(40, 45, "H-Buddy (ESP32-S31): schema dei collegamenti", 26, peso="bold")
    g.testo(40, 72, "Stesso colore e stesso nome = stesso filo. 5V, 3V3 e GND sono segnati con un'etichetta invece che con una linea.", 15)
    pos, fatti = {}, set()

    def targa(x, y, rete):
        g.rett(x - 26, y - 10, 52, 20, rx=4, fill=RETI[rete][0])
        g.testo(x, y + 5, rete, 13, "#fff", "middle", "bold")

    def etichetta(x, y, rete, verso):
        g.linea([(x, y), (x + verso * 14, y)], RETI[rete][0], 3)
        targa(x + verso * 40, y, rete)

    def blocco(x, y, w, h, titolo, sotto="", colore="#eef2f7"):
        g.rett(x, y, w, h, rx=8, fill=colore, stroke="#33415c", stroke_width=1.8)
        g.testo(x + w / 2, y + 22, titolo, 16, anc="middle", peso="bold")
        if sotto:
            g.testo(x + w / 2, y + 40, sotto, 12, "#445", "middle")

    def piedino(x, y, verso, testo, *chiavi):
        g.cerchio(x, y, 4, fill="#33415c")
        g.testo(x - verso * 9, y + 5, testo, 13, anc="end" if verso > 0 else "start")
        for c in chiavi:
            pos[c] = (x, y)
        rete = next((k for k, v in RETI.items() if chiavi[0] in v[2]), None)
        if rete in ("5V", "GND", "3V3"):
            etichetta(x, y, rete, verso)

    def filo(rete, a, b, corsia):
        (x1, y1), (x2, y2) = pos[a], pos[b]
        assert a in RETI[rete][2] and b in RETI[rete][2], (rete, a, b)
        fatti.update((a, b))
        g.linea([(x1, y1), (corsia, y1), (corsia, y2), (x2, y2)], RETI[rete][0], 3)

    def comp(x, y, ref, a, b, targa_sx=None, targa_dx=None):
        g.rett(x - 30, y - 10, 60, 20, rx=3, fill="#f3dcb5", stroke="#7a5b2b", stroke_width=1.5)
        g.testo(x, y + 5, VALORI[ref], 12, anc="middle", peso="bold")
        g.testo(x, y - 14, ref, 13, anc="middle", peso="bold")
        pos[a], pos[b] = (x - 30, y), (x + 30, y)
        for t, v, px in ((targa_sx, -1, x - 30), (targa_dx, 1, x + 30)):
            if t:
                g.linea([(px, y), (px + v * 8, y), (px + v * 8, y + 20)], RETI[t][0], 3)
                targa(px + v * 8, y + 28, t)

    ex, ey, ew, eh = 700, 110, 210, 800
    blocco(ex, ey, ew, eh, "CoreBoard ESP32-S31", "connettore J2, cavo piatto", "#dfe7f3")
    for n, y in ((13, 210), (18, 400), (20, 500), (10, 770), (12, 830)):
        piedino(ex, y, -1, f"GPIO{J2[n]} · {n}", f"H1.{n}")
    for ns, y in (((39, 40), 200), ((35, 36), 230), ((33, 34, 37, 38), 260)):
        piedino(ex + ew, y, 1, f"{J2[ns[0]]} · {', '.join(map(str, ns))}", *(f"H1.{n}" for n in ns))
    for n, y in ((14, 420), (16, 460), (22, 500)):
        piedino(ex + ew, y, 1, f"GPIO{J2[n]} · {n}", f"H1.{n}")
    g.rett(ex + 60, ey + eh - 14, 90, 34, rx=6, fill="#8fd3a5", stroke="#1b6b33", stroke_width=1.6)
    g.testo(ex + 105, ey + eh + 8, "USB-C", 14, anc="middle", peso="bold")
    g.testo(ex + 105, ey + eh + 42, "presa «USB-UART», 5 V 3 A", 14, anc="middle")
    for j, (t, lr) in enumerate((("M1 · sinistra", "S unito a G"), ("M2 · destra", "S unito a V"), ("M3 · davanti", "S unito a G"), ("M4 · dietro", "S unito a V"))):
        y = 100 + j * 155
        blocco(60, y, 220, 147, t, f"IM72D128V01 · fili J{j + 1}", "#e8f5ec")
        for i, d in enumerate(("V", "G", "C, clock", "D, dati")):
            piedino(280, y + 58 + i * 24, 1, f"{i + 1} · {d}", f"J{j + 1}.{i + 1}")
        g.testo(70, y + 100, lr, 12, "#a33", "start", "bold")
    blocco(60, 748, 220, 150, "TASTO E LUCE", "fili J6", "#fff4e0")
    for n, d, y in ((1, "tasto", 806), (3, "luce, dati", 830), (4, "luce, 5 V", 854), (2, "massa comune", 878)):
        piedino(280, y, 1, f"{n} · {d}", f"J6.{n}")
    for ref, y, t in (("U2", 130, "U2 · AMPLIFICATORE SINISTRO"), ("U3", 570, "U3 · AMPLIFICATORE DESTRO")):
        blocco(1140, y, 250, 285, t, "MAX98357A", "#e5efff")
        for i, n in enumerate(AMP):
            piedino(1140, y + 75 + i * 30, -1, n, f"{ref}.{n}")
        g.linea([(1390, y + 120), (1426, y + 120)], "#c1121f", 4)
        g.linea([(1390, y + 160), (1426, y + 160)], "#222", 4)
        g.testo(1378, y + 126, "+", 18, anc="end")
        g.testo(1378, y + 165, "−", 18, anc="end")
        g.linea([(1426, y + 108), (1442, y + 108), (1464, y + 78), (1464, y + 202), (1442, y + 172), (1426, y + 172), (1426, y + 108)], "#33415c", 2.5)
        g.testo(1445, y + 228, "DMA45-8", 12, anc="middle")
        g.testo(1445, y + 244, "8 Ω", 12, anc="middle")
    comp(600, 210, "R1", "R1.2", "R1.1")
    filo("CLK_ESP", "R1.1", "H1.13", 660)
    for j in (1, 2, 3, 4):
        filo("CLK_MIC", "R1.2", f"J{j}.3", 380)
    for j in (1, 2):
        filo("MIC_A", f"J{j}.4", "H1.18", 430)
    for j in (3, 4):
        filo("MIC_B", f"J{j}.4", "H1.20", 460)
    filo("TASTO", "J6.1", "H1.10", 490)
    comp(600, 830, "R6", "R6.2", "R6.1")
    filo("LUCE_ESP", "R6.1", "H1.12", 650)
    filo("LUCE", "J6.3", "R6.2", 515)
    comp(400, 854, "D1", "D1.K", "D1.A", targa_dx="5V")
    g.linea([(375, 844), (375, 864)], "#333", 3)
    filo("5V_LUCE", "J6.4", "D1.K", 350)
    comp(975, 420, "R2", "R2.1", "R2.2")
    filo("BCLK_ESP", "H1.14", "R2.1", 928)
    for ref in ("U2", "U3"):
        filo("BCLK", "R2.2", f"{ref}.BCLK", 1022)
        filo("WS", "H1.16", f"{ref}.LRC", 1044)
        filo("AMP_DIN", "H1.22", f"{ref}.DIN", 1000)
    comp(1040, 765, "R7", "R7.1", "R7.2", targa_sx="3V3")
    filo("SD_DX", "R7.2", "U3.SD", 1090)
    g.testo(1265, 910, "C1 e C2 · 470 µF 16 V, uno per amplificatore", 14, anc="middle", peso="bold")
    for i, c in enumerate(("C1", "C2")):
        y = 940 + i * 45
        g.linea([(1258, y - 15), (1258, y + 15)], "#333", 4)
        g.linea([(1272, y - 15), (1272, y + 15)], "#333", 4)
        g.testo(1249, y - 8, "+", 14, anc="end")
        pos[c + ".+"], pos[c + ".-"] = (1258, y), (1272, y)
        etichetta(1258, y, "5V", -1)
        etichetta(1272, y, "GND", 1)
    for rete, x, y in (("CLK_MIC", 460, 204), ("CLK_ESP", 636, 180), ("MIC_A", 560, 394), ("MIC_B", 560, 494), 
                       ("TASTO", 540, 764), ("LUCE_ESP", 634, 860), ("LUCE", 440, 824), ("5V_LUCE", 296, 848),
                       ("BCLK_ESP", 914, 443), ("WS", 1006, 478), ("AMP_DIN", 930, 520), ("BCLK", 1026, 560), ("SD_DX", 1076, 759)):
        g.testo(x, y, rete.replace("_", " "), 12, RETI[rete][0], "start", "bold", True)
    g.testo(1090, 1030, "GAIN unito a 5V = 6 dB: non distorce nemmeno al massimo.", 13)
    g.salva("schema.svg", mm=False)
    alim = {p for k in ("5V", "GND", "3V3") for p in RETI[k][2]}
    mancanti = [p for v in RETI.values() for p in v[2] if p not in pos or (p not in alim and p not in fatti)]
    assert not mancanti, mancanti


# ---------------------------------------------------------------- misure per la scatola
def componenti():
    def f(p):
        x, y = xy(*FORI[p])
        return {"foro": nome(*FORI[p]), "x": round(x, 2), "y": round(y, 2)}
    D, C = "da misurare", "confermato"
    vecchio = json.loads((QUI / "pezzi_comuni.json").read_text(encoding="utf-8"))
    core = "https://dl.espressif.com/schematics/esp32-s31-function-coreboard-1-dimensions.pdf (Espressif, scala verificata su 65,00)"
    foto = "stima dalle foto ufficiali: https://docs.espressif.com/projects/esp-dev-kits/en/latest/esp32s31/esp32-s31-function-coreboard-1/user_guide.html"
    ux, uy = xy(1, 14)
    dx, _ = xy(19, 14)
    amp = lambda x: [round(x - 1.28, 1), round(uy - 2.2, 1), round(x + 16.52, 1), round(uy + 17.2, 1), 5.5]
    c1x, c1y = xy(25, 8)
    c2x, c2y = xy(10, 18)
    mic = "https://community.infineon.com/t5/Knowledge-Base-Articles/FAQs-XENSIV-MEMS-microphone-flex-kit/ta-p/1035567"
    chip = "https://www.infineon.com/assets/row/public/documents/24/49/infineon-im72d128-datasheet-en.pdf"
    dati = {
        "unita": "mm",
        "versione": "ESP32-S31 con quattro microfoni PDM, senza interruttore, 30/12/2026. Banco di prova: la scatola è per le schede SMD di pcb/",
        "nota": "«confermato» = quota da disegno del produttore, scheda del venditore o passo dei fori. «da misurare» = ricavata da foto, "
                "da pezzi simili o stimata: va verificata col calibro prima di stampare.",
        "da_misurare_prima_di_stampare": [
            "CoreBoard: altezza e sporgenza di RJ45 e USB-A, sporgenza della USB-C, diametro dei 4 fori",
            "Cavo piatto innestato su J2 e sulla millefori: altezza con la piega",
            "Cavo USB-C: larghezza e altezza della parte in gomma",
            "Casse: spessore della flangia, profondità dietro la flangia, ingombro delle linguette",
            "Strisciolina del microfono: posizione del foro del suono, spessore, altezza con i fili saldati",
            "Tasto: altezza totale con il cappuccio sopra la basetta comandi",
            "Millefori 6×8: lati veri, diametro e posizione dei 4 fori d'angolo",
        ],
        "coreboard": {
            "nome": "ESP32-S31-Function-CoreBoard-1", "quantita": 1, "stato": C, "fonte": core,
            "origine": "angolo in basso a sinistra del disegno, USB-C in basso, componenti in su; x a destra, y verso J2",
            "larghezza": 65.0, "altezza": 55.0, "spessore": 1.6, "spessore_stato": D, "raggio_angoli": 3.5, "raggio_stato": D,
            "fori": {"diametro": 2.7, "stato_diametro": D, "centri": [[3.5, 3.5], [61.5, 3.5], [3.5, 51.5], [61.5, 51.5]]},
            "usb_c": {"usata": "UART", "prese": {"UART": 31.4, "DBG": 43.7}, "larghezza": 8.94, "altezza": 3.2, "sporgenza": 1.0, "sporgenza_max": 2.0,
                      "z_centro": 1.6, "z_riferimento": "sopra la faccia superiore della scheda", "sfogo_per_il_cavo": [14.0, 8.4], "stato": D,
                      "nota": "si usa solo UART: alimenta e programma. Le due spine insieme non entrano"},
            "parti_formato": "[x0, y0, x1, y1, altezza sopra la faccia superiore]", "parti_stato": "x e y dal disegno; altezze e sporgenze da misurare", "parti_fonte_altezze": foto,
            "parti": {
                "RJ45": [49.3, 19.9, 68.5, 36.5, 13.5], "USB_A": [45.7, 11.8, 70.0, 18.5, 14.0],
                "USB_C_UART": [26.9, -1.0, 35.8, 7.5, 3.2], "USB_C_DBG": [39.2, -1.0, 48.2, 7.5, 3.2],
                "J2_piedini": [6.3, 49.5, 58.7, 54.6, 8.5], "J2_con_cavo_innestato": [4.0, 48.0, 61.0, 55.5, 14.0],
                "modulo_ESP32": [-6.0, 9.2, 24.0, 31.2, 3.5], "trasformatore_rete": [38.0, 20.0, 48.5, 35.2, 6.5],
                "J5_ponticello": [6.4, 0.5, 11.6, 3.5, 9.0], "J9_presa_cassa": [-0.5, 38.0, 5.5, 47.2, 5.0], "pulsanti": [18.0, 38.0, 23.0, 46.5, 2.5],
            },
            "sporgenza_massima_x": 73.0,
            "sotto": {"ingombro": 2.5, "stato": D},
            "antenna": [-6.0, 9.2, 0.0, 31.2], "antenna_distanza_da_metallo": 15,
            "fonte_antenna": "https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32s31/pcb-layout-design.html",
        },
        "posizioni": {
            "descrizione": "CoreBoard dietro e millefori davanti, in piano, componenti in su",
            "distanza_tra_le_schede": 3.0,
            "origine_coreboard_nella_millefori": [6.2, -58.0],
            "cavo_piatto": "2×20 femmina-femmina, 10-15 cm, si ripiega sopra la CoreBoard lontano dall'antenna",
        },
        "millefori_principale": {
            "quantita": 1, "stato": D, "fonte": "https://www.otronic.it/it/piastra-sperimentale-per-prototipazione-6x8cm-verde",
            "larghezza": LARGA, "altezza": ALTA, "spessore": 1.6, "fori": [COLONNE, RIGHE], "passo": P,
            "origine": "angolo dietro a sinistra, lato componenti; x a destra, y verso il davanti", "primo_foro_A01": [round(X0, 2), round(Y0, 2)],
            "fori_angolo": {"diametro": 2.0, "centri": [[2.2, 2.2], [77.8, 2.2], [2.2, 57.8], [77.8, 57.8]], "nota": "posizione presa dalla PY-3cmx7cm dello stesso tipo"},
            "ingombro_sotto": 3.0,
            "parti_formato": "[x0, y0, x1, y1, altezza sopra la faccia componenti]",
            "parti": {
                "H1_con_cavo_innestato": [11.0, 3.0, 66.3, 11.5, 11.0],
                "resistenze_dietro": [20.7, 12.0, 31.4, 25.2, 3.0], "R7": [18.4, 19.8, 20.7, 32.6, 3.0], "D1": [13.2, 12.5, 16.0, 24.6, 3.0],
                "U3_amplificatore_destro": amp(ux), "U2_amplificatore_sinistro": amp(dx),
                "C1_coricato": [round(c1x - 4.1, 1), round(c1y - 13.2, 1), round(c1x + 4.1, 1), round(c1y + 1, 1), 9.0],
                "C2_coricato": [round(c2x - 4.1, 1), round(c2y - 1, 1), round(c2x + 4.1, 1), round(min(c2y + 13.2, 60), 1), 9.0],
                "fili_microfoni": [33.4, 17.1, 51.7, 27.7, 6.0], "fili_comandi": [8.0, 14.5, 11.0, 25.0, 6.0],
            },
            "altezza_massima": {"meta_dietro": 11.0, "meta_davanti": 9.0},
            "uscita_fili_casse": {"destra_U3": [round(ux + 7.4, 1), round(uy + 12.7, 1)], "sinistra_U2": [round(dx + 7.4, 1), round(uy + 12.7, 1)],
                                  "nota": "destra e sinistra di chi ascolta davanti: la cassa sinistra è quella verso +x"},
            "fili_saldati": {j: f(j + ".1") for j in ("J1", "J2", "J3", "J4", "J6")},
        },
        "cavi": {"microfoni": "4 mazzetti da 4 fili Ø 1,0 con connettore volante JST-PH", "sezione_mazzetto": [5.4, 2.0], "connettore_volante": [13.0, 8.0, 6.0],
                 "connettore_stato": D, "lunghezza_totale": 150, "lunghezza_massima_microfoni": 150, "fonte_lunghezza": mic},
        "cassa": vecchio["cassa"],
        "microfono": {
            "nome": "IM72D128V01 su strisciolina Infineon", "kit": "KIT_IM72D128V01_FLEX", "quantita": 4, "scorta": 1, "stato": D, "fonte": mic, "fonte_chip": chip,
            "alternativa": "KIT_IM73D122V01_FLEX: stessa striscia, stessi fili",
            "origine": "angolo in basso a sinistra visto dal lato del chip, contatti a sinistra, microfono a destra",
            "nota": "25,0 × 4,5 è quota Infineon; il corpo è quota della scheda tecnica; il resto è misurato sulla foto ufficiale in scala, ±0,3",
            "lati": [25.0, 4.5], "raggio_angoli": 0.0, "spessore": 1.5, "spessore_striscia": 0.25, "spessore_con_fili_saldati": 2.5, "spessori_stato": D,
            "corpo": {"lati": [4.0, 3.0], "altezza": 1.2, "centro": [22.7, 2.25]},
            "foro_del_suono": [23.3, 2.25], "foro_diametro": 0.8, "foro_lato": "faccia SENZA chip",
            "piazzole": {"lato": "faccia col chip", "misura": [1.9, 0.6], "centri": {"V": [13.7, 3.5], "S": [13.7, 2.2], "G": [13.7, 0.9], "D": [16.1, 2.85], "C": [16.1, 1.6]}},
            "fori_perno": {"diametro": 1.0, "centri": [[6.4, 2.2], [11.5, 2.2]]},
            "coda_contatti": {"x": [0.0, 4.5], "uso": "nessuno: si può piegare, non tagliare"},
            "posizioni": {
                "origine": "centro del disco; x a destra per chi ascolta davanti, y verso il dietro; sono i centri dei fori del suono",
                "disposizione": "quadrato a croce", "raggio": 35.0, "passo": 49.5, "passo_opposti": 70.0,
                "M1": {"x": -35.0, "y": 0.0, "dove": "sinistra", "linea": "A", "SELECT": "GND"},
                "M2": {"x": 35.0, "y": 0.0, "dove": "destra", "linea": "A", "SELECT": "VDD"},
                "M3": {"x": 0.0, "y": -35.0, "dove": "davanti", "linea": "B", "SELECT": "GND"},
                "M4": {"x": 0.0, "y": 35.0, "dove": "dietro", "linea": "B", "SELECT": "VDD"},
            },
        },
        "circuito": {
            "nota": "reti e piedini scritti da prototipo/genera.py; H1.n è il piedino n di J2 sulla CoreBoard",
            "reti": {k: v[2] for k, v in RETI.items()}, "valori": VALORI,
            "gpio": {k: int(J2[n]) for k, n in (("PDM_CLK", 13), ("MIC_A", 18), ("MIC_B", 20), ("BCLK", 14), ("WS", 16), ("AMP_DIN", 22), ("TASTO", 10), ("LUCE", 12))},
        },
        "amplificatore": vecchio["amplificatore"] | {"montaggio": "saldato sulla millefori con 7 piedini, SENZA morsetto: i fili delle casse si saldano nei due fori",
                                                     "altezza_montato": 5.5},
        "basetta_comandi": vecchio["basetta_comandi"],
        "acustica": vecchio["acustica"] | {
            "distanza_microfoni": {"valore": 49.5, "minimo": 40, "massimo": 65, "disposizione": "quadrato a croce, tra vicini"},
            "distanza_microfoni_sinistro_destro": {"valore": 70.0, "nota": "opposti: per la coppia da due microfoni usare due vicini"}},
    }
    dati["amplificatore"].pop("altezza_con_morsetto", None)
    (QUI / "componenti.json").write_text(json.dumps(dati, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    componenti()
    millefori()
    schema()
    print(f"{len(RETI)} reti, {sum(len(v[2]) for v in RETI.values())} piedini, {sum(len(v[3]) for v in RETI.values())} fili, {len(INCROCI)} incroci")
