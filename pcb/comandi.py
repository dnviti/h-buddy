"""Scheda comandi: disco Ø 79 mm, 2 strati. Quattro microfoni, dodici luci, tasto, cavo verso la scheda principale.

ATTENZIONE AL VERSO. In KiCad la faccia davanti (F.Cu) è quella dei componenti, che nella scatola guarda in GIÙ. Le coordinate di questo
file sono quelle di chi guarda i componenti: x è quindi lo specchio della x di chi guarda l'altoparlante da sopra; y in su = dietro.
I microfoni ascoltano attraverso il foro nella scheda; le luci escono dalle finestre fresate; il solo tasto sta sull'altra faccia.
"""
import math

from comuni import Posa, Schema, Scheda
import pezzi as z

NOME, RAGGIO, STRATI = "comandi", 39.5, 2
R_MIC, R_VITI, R_LUCI, N_LUCI = 35.0, 33.0, 14.2, 12
PORTO = 0.68        # il foro del suono sta a 0,68 mm dall'origine dell'impronta
# visti da sopra: M1 a sinistra (-35; 0), M2 a destra (35; 0), M3 davanti (0; -35), M4 dietro (0; 35)
AZ_MIC = {"MK1": 0, "MK2": 180, "MK3": 270, "MK4": 90}
VITI = [45, 135, 225, 315]


def pol(r, a, dx=0.0, dy=0.0):
    """Punto a raggio r e angolo a, più uno spostamento (dx verso l'esterno, dy in senso antiorario)."""
    c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
    return round((r + dx) * c - dy * s, 4), round((r + dx) * s + dy * c, 4)


POSE = [Posa(r, z.MIC, *pol(R_MIC - PORTO, a), a) for r, a in AZ_MIC.items()]
POSE += [Posa(f"C{i}", z.C1u, *pol(R_MIC - PORTO, a, -1.3, 3.0), a + 180) for i, a in enumerate(AZ_MIC.values(), 1)]
POSE += [Posa(f"LED{i + 1}", z.LUCE, *pol(R_LUCI, 90 + 30 * i), (90 + 30 * i + 180) % 360) for i in range(N_LUCI)]
POSE += [Posa(f"C{i + 11}", z.C100n, *pol(14.9, 105 + 30 * i), (105 + 30 * i) % 360) for i in range(N_LUCI)]
POSE += [Posa(*p) for p in [
    ("J1", z.IDC, 0, 26.0, 90),
    ("U1", z.LDO, 15.6, 22.6, 90), ("C5", z.C1u, 19.0, 21.0, 90), ("C6", z.C22u, 14.6, 27.2, 0), ("C7", z.C22u, -21.6, 11.5, 90), ("C8", z.C22u, 21.6, 11.5, 90),
    ("U2", z.ALZA, -15.6, 22.6, 270), ("C9", z.C100n, -12.6, 19.0, 180), ("R3", z.R470, -16.4, 18.6, 0),
    ("R1", z.R47, 9.6, 34.0, 0), ("R2", z.R47, -9.6, 34.0, 180),
    ("TP1", z.PROVA, 20.0, -14.0, 0), ("TP2", z.PROVA, -20.0, -14.0, 0), ("TP3", z.PROVA, 14.0, -21.0, 0), ("TP4", z.PROVA, -14.0, -21.0, 0),
    ("TP5", z.PROVA, 6.0, -25.0, 0), ("TP6", z.PROVA, -6.0, -25.0, 0),
    ("FID1", z.MIRA, 27.0, -13.5, 0), ("FID2", z.MIRA, -27.0, -13.5, 0), ("FID3", z.MIRA, -29.5, 11.5, 0),
    *((f"H{i}", z.FORO22, *pol(R_VITI, a), 0) for i, a in enumerate(VITI, 1)),
]]
# il tasto è passante e sta sull'altra faccia; l'origine dell'impronta è il piedino 1, il centro è a 6,25 e 2,5
POSE.append(Posa("SW1", z.TASTO, -6.25, -2.5, 0, True))
PROVE = {"TP1": "+5V", "TP2": "GND", "TP3": "3V3_MIC", "TP4": "PDM_CLK", "TP5": "DATI_A", "TP6": "DATI_B"}
P = {p.ref: p.pezzo for p in POSE}
A_MANO_JLC = ("SW1",)       # assemblaggio su una faccia sola: il tasto, che sta sull'altra, si salda a mano
SIGLE = 6.0


def schema(cartella):
    s = Schema(NOME, "H-Buddy - scheda comandi", [
        "4 x IM73D122V01 (PDM), 12 x SK6812MINI-E, tasto", "Componenti sulla faccia che guarda in basso; tasto sulla faccia in alto",
        "Progettata e verificata al computer: mai costruita ne' provata"])

    def due(ref, x, y, a, b, rot=0, **k):
        s.metti(ref, P[ref], x, y, {"1": a, "2": b}, rot, **k)

    s.riquadro("1. Cavo piatto dalla scheda principale", 2, 2, 44, 28, ("Filo per filo: il piedino 1 va al piedino 1.",))
    s.metti("J1", P["J1"], 21, 14, {"1": "+5V", "2": "+5V", "3": "GND", "4": "PDM_CLK", "5": "GND", "6": "MIC_A", "7": "GND", "8": "MIC_B", "9": "TASTO", "10": "LUCE"}, rif=(-3, -9), val=(3, -9), lungo=2, scritte=True)
    s.riquadro("2. Alimentazione pulita dei microfoni", 46, 2, 100, 28, ("U1 toglie dai 3,3 V dei microfoni i disturbi del Wi-Fi e delle luci.",))
    s.metti("U1", P["U1"], 66, 13, {"1": "+5V", "3": "+5V", "2": "GND", "5": "3V3_MIC"}, rif=(-6.5, -8), val=(1.5, -8), scritte=True)
    due("C5", 55, 13, "+5V", "GND"); due("C6", 78, 13, "3V3_MIC", "GND"); due("C7", 86, 13, "+5V", "GND"); due("C8", 93, 13, "+5V", "GND")
    s.bandiera("+5V", 50, 21); s.bandiera("GND", 60, 21)
    s.riquadro("3. Microfoni: due per filo", 2, 30, 100, 62, ("SELECT a massa: dato dopo il fronte di discesa. SELECT a 3,3 V: dopo quello di salita (primo e secondo microfono dello stesso filo).",
                                                          "Viste da sopra: M1 sinistra, M2 destra, M3 davanti, M4 dietro."))
    for i, (m, d, sel) in enumerate((("MK1", "DATI_A", "GND"), ("MK2", "DATI_A", "3V3_MIC"), ("MK3", "DATI_B", "GND"), ("MK4", "DATI_B", "3V3_MIC"))):
        s.metti(m, P[m], 13 + 24 * i, 44, {"1": d, "2": "3V3_MIC", "3": "PDM_CLK", "4": sel, "5": "GND"}, rif=(-7, -7), val=(1.5, -7))
        due(f"C{i + 1}", 22 + 24 * i, 47, "3V3_MIC", "GND")
    due("R1", 20, 56, "DATI_A", "MIC_A", 90, rif=(-1, -2.4), val=(-1, 3.2)); due("R2", 44, 56, "DATI_B", "MIC_B", 90, rif=(-1, -2.4), val=(-1, 3.2))
    s.riquadro("4. Tasto e segnale delle luci da 3,3 a 5 V", 102, 2, 162, 28)
    s.metti("SW1", P["SW1"], 114, 12, {"1": "TASTO", "2": "GND"}, rif=(-3, -4.5), val=(-3, 3.5))
    s.metti("U2", P["U2"], 138, 13, {"2": "LUCE", "3": "GND", "5": "+5V", "4": "LUCE_5V"}, rif=(-6, -8), val=(1, -8)); due("C9", 128, 13, "+5V", "GND"); due("R3", 152, 14, "LUCE_5V", "DL1", 90, rif=(-1, -2.4), val=(-1, 3.2))
    s.riquadro("5. Anello di luce: LED1 dietro, poi in senso orario visto da sopra", 2, 64, 162, 98, ("Al massimo 12 x 36 mA = 0,43 A: il firmware tiene la luminosità bassa.",))
    for i in range(N_LUCI):
        x, y = 12 + 25 * (i % 6), 72 + 14 * (i // 6)
        s.metti(f"LED{i + 1}", P[f"LED{i + 1}"], x, y, {"1": "GND", "2": f"DL{i + 1}", "3": "+5V", "4": f"DL{i + 2}" if i + 1 < N_LUCI else None}, rif=(1.5, -6.6), val=(1.5, 6.6))
        due(f"C{i + 11}", x + 11, y, "+5V", "GND")
    s.riquadro("6. Punti di prova, fori, mire", 102, 30, 162, 62)
    for i, (t, r) in enumerate(PROVE.items()):
        s.metti(t, P[t], 108 + 9 * i, 40, {"1": r}, rif=(1.5, -4.5), val=(1.5, -2.5))
    for i in range(4):
        s.metti(f"H{i + 1}", P[f"H{i + 1}"], 108 + 8 * i, 50, {})
    for i in range(3):
        s.metti(f"FID{i + 1}", P[f"FID{i + 1}"], 142 + 7 * i, 50, {})
    return s.salva(cartella)


CLASSI = [("Default", .2, .2), ("Alimentazione", .2, .4)]
ASSEGNA = [("+5V", "Alimentazione"), ("3V3_MIC", "Alimentazione")]
STRAT = None
REGOLE = {"min_copper_edge_clearance": 0.24, "min_hole_clearance": 0.2}      # le finestre delle luci stanno a 0,247 mm dalle loro piazzole; JLCPCB chiede 0,2


def anello(r, n=72, a0=0, a1=360):
    return [pol(r, a0 + (a1 - a0) * i / n) for i in range(n + 1)]


def scheda(reti, sbroglio=False):
    s = Scheda(NOME, "H-Buddy - scheda comandi", STRATI, 100, 100, POSE, reti)
    s.cerchio(0, 0, RAGGIO)
    s.monta()
    # 5 V: anello interno, sul piedino VDD di ogni luce e sul suo condensatore
    a = anello(9.6)
    s.pista("+5V", "F", 1.0, *a)
    for i in range(N_LUCI):
        for ref, n in ((f"LED{i + 1}", 3), (f"C{i + 11}", 1)):
            p = s.pad(ref, n)
            g = math.degrees(math.atan2(p[1], p[0]))
            s.pista("+5V", "F", .5, p, pol(9.6, g))
    if sbroglio:
        s.niente_vie_nelle_piazzole()
    s.zona("massa sotto", "GND", "F", anello(RAGGIO - .4), 0)
    s.zona("massa sopra", "GND", "B", anello(RAGGIO - .4), 0)
    s.piene(*AZ_MIC, "U1")
    for i, a in enumerate(VITI, 1):
        c = pol(R_VITI, a)
        s.vietata(f"vite {i}", [(c[0] + x, c[1] + y) for x, y in anello(3.5, 24)[:-1]], "FB")
    for m, a in AZ_MIC.items():      # faccia in alto piana attorno al foro: niente via, niente piste
        c = pol(R_MIC, a)
        q = [(c[0] + x, c[1] + y) for x, y in anello(4.5, 24)[:-1]]
        s.vietata(f"foro {m}", q, "FB", piste=False, colate=False)
        s.vietata(f"sopra {m}", q, "B", vie=False, colate=False)
    return s


def cuciture(s):
    from cuci import cuci
    prima = [pol(19.6, 15 + 30 * i) for i in range(12)] + [pol(38.2, 10 * i) for i in range(36)]
    return cuci(s, prima, 5.0, (-38, -38, 38, 38), lambda x, y: math.hypot(x, y) < RAGGIO - 1)


def interno():
    from shapely.geometry import Point
    return Point(100, 100).buffer(RAGGIO - .4)


def serigrafia(s):
    t = s.scritta
    t("LATO COMPONENTI = SOTTO", 0, -21.8 + 0, 1.0); t("comandi v1.0", 0, -23.4, .9); t("H-Buddy", 0, -25.2, 1.2)
    for m, a, x, y in (("M1", 0, 29.2, 0), ("M2", 180, -29.2, 0), ("M3", 270, 4.6, -31.5), ("M4", 90, 4.6, 33.2)):
        t(m, x, y, 1.1)
    for r, n in (("TP1", "5V"), ("TP2", "GND"), ("TP3", "3V3"), ("TP4", "CLK"), ("TP5", "A"), ("TP6", "B")):
        p = next(p for p in POSE if p.ref == r)
        t(n, p.x, p.y + 1.5, .8)
    t("1", -7.0, 20.6, 1.0)
    # faccia in alto: guardandola, x torna quella di chi ascolta
    t("DIETRO", 0, 21, 1.4, retro=True); t("DAVANTI (chi ascolta)", 0, -21, 1.4, retro=True)
    t("H-Buddy comandi v1.0", 0, -24, 1.1, retro=True); t("progettata, mai provata", 0, -26, 1.0, retro=True)
    t("SX", 24, 0, 1.4, retro=True); t("DX", -24, 0, 1.4, retro=True)
