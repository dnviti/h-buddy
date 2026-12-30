"""Scheda principale, 65 × 55 mm, 4 strati: alimentazione, ESP32-S31, amplificatori, connettori.

Stesso contorno, stessi 4 fori, stessa USB-C e stessa antenna della ESP32-S31-Function-CoreBoard-1: entra al suo posto nella scatola.
x a destra, y in su, origine nell'angolo in basso a sinistra; USB-C in basso (dietro nella scatola), antenna a sinistra.
"""
import pcbnew

from comuni import Posa, Schema, Scheda, stratigrafia
import pezzi as z

NOME, W, H, STRATI = "principale", 65.0, 55.0, 4
FORI = [(3.5, 3.5), (61.5, 3.5), (3.5, 51.5), (61.5, 51.5)]
USB_X, SPORGENZA = 31.4, 1.0
MOD = (6.75, 20.2)      # centro del modulo; l'antenna sporge di 6 mm a sinistra

POSE = [Posa(*p) for p in [
    ("U1", z.MODULO, *MOD, 90),
    # USB-C, protezioni, limite di corrente
    ("J1", z.USB, USB_X, 3.65 - SPORGENZA, 0), ("U2", z.ESD, 26.0, 9.75, 0), ("R1", z.R5k1, 27.6, 13.0, 0), ("R2", z.R5k1, 34.6, 9.6, 90),
    ("R10", z.R22, 21.95, 8.8, 180), ("R11", z.R22, 21.95, 10.7, 180),
    ("D1", z.TVS, 40.6, 2.4, 0), ("C1", z.C1u, 39.2, 5.4, 0), ("U3", z.FUSIBILE, 40.6, 9.3, 0), ("R3", z.R15k, 44.4, 8.35, 0),
    ("C3", z.C220u, 49.9, 4.2, 0),
    # convertitore 3,3 V
    ("U4", z.BUCK, 49.27, 14.6, 0), ("L1", z.BOBINA, 44.6, 14.0, 180), ("C4", z.C22u, 53.87, 13.2, 90), ("C5", z.C100n, 52.11, 14.43, 90),
    ("C6", z.C22u, 40.0, 14.2, 90), ("C7", z.C22u, 37.6, 14.2, 90), ("R4", z.R100k, 49.6, 18.2, 180), ("R5", z.R22k, 49.6, 20.0, 180),
    # contorno del modulo
    ("C9", z.C100n, 2.55, 8.45, 270), ("C8", z.C22u, 5.4, 8.3, 270), ("R6", z.R10k, 8.0, 8.5, 90), ("C10", z.C1u, 9.7, 8.5, 90),
    ("R20", z.R470, 11.4, 8.5, 90), ("R21", z.R10k, 13.1, 8.5, 90), ("R22", z.R470, 14.8, 8.5, 90),
    ("R9", z.R10k, 22.3, 20.5, 0), ("R16", z.R47, 22.3, 23.3, 0), ("R8", z.R10k, 21.25, 27.6, 90), ("R7", z.R10k, 19.6, 32.2, 90),
    ("R14", z.R47, 14.5, 32.2, 90), ("R15", z.R47, 12.8, 32.2, 90),
    ("R13", z.R47, 11.1, 32.2, 90), ("R12", z.R470, 5.3, 32.4, 90),
    ("SW1", z.TASTINO, 33.0, 48.6, 0), ("SW2", z.TASTINO, 41.4, 48.6, 0), ("J6", z.UART, 17.5, 48.0, 90),
    ("R27", z.R100k, 38.0, 22.3, 0),
    ("LED1", z.LED, 26.6, 16.4, 0), ("R26", z.R5k1, 26.6, 18.4, 0),
    # amplificatori e casse
    ("U5", z.AMPLI, 48.4, 41.6, 0), ("U6", z.AMPLI, 48.4, 30.0, 0),
    ("FB1", z.FERRITE, 52.55, 40.6, 0), ("FB2", z.FERRITE, 52.55, 42.6, 0), ("FB3", z.FERRITE, 52.55, 29.0, 0), ("FB4", z.FERRITE, 52.55, 31.0, 0),
    ("C15", z.C220p, 53.3, 38.6, 180), ("C16", z.C220p, 53.3, 44.6, 180), ("C17", z.C220p, 53.3, 27.0, 180), ("C18", z.C220p, 53.3, 33.0, 180),
    ("C12", z.C100n, 49.3, 38.2, 0), ("C11", z.C22u, 49.0, 36.3, 0), ("C14", z.C100n, 49.3, 26.6, 0), ("C13", z.C22u, 49.0, 24.7, 0),
    ("R23", z.R10k, 45.0, 38.6, 90), ("R24", z.R220k, 45.6, 26.2, 90), ("R25", z.R0, 47.8, 46.0, 0),
    ("J4", z.PH2, 60.0, 41.6, 90), ("J5", z.PH2, 60.0, 30.6, 90),
    # cavo verso la scheda comandi
    ("J2", z.IDC, 33.0, 30.0, 90),
    *((f"H{i}", z.FORO27, *f, 0) for i, f in enumerate(FORI, 1)),
    ("FID1", z.MIRA, 8.6, 52.6, 0), ("FID2", z.MIRA, 56.6, 52.6, 0), ("FID3", z.MIRA, 57.4, 2.2, 0),
    ("TP1", z.PROVA, 11.0, 38.6, 0), ("TP2", z.PROVA, 14.4, 38.6, 0), ("TP3", z.PROVA, 17.8, 38.6, 0),
    ("TP6", z.PROVA, 28.0, 38.6, 0), ("TP7", z.PROVA, 31.4, 38.6, 0), ("TP8", z.PROVA, 34.8, 38.6, 0),
    ("TP9", z.PROVA, 38.2, 38.6, 0), ("TP10", z.PROVA, 41.6, 38.6, 0), ("TP11", z.PROVA, 36.9, 9.9, 0), ("TP12", z.PROVA, 53.6, 17.4, 0),
]]
PROVE = {"TP1": "PDM_CLK", "TP2": "MIC_A", "TP3": "MIC_B", "TP6": "BCLK", "TP7": "WS", "TP8": "AMP_DIN",
         "TP9": "GND", "TP10": "+3V3", "TP11": "VBUS", "TP12": "+5V"}
NOMI_PROVE = {"PDM_CLK": "CLK", "MIC_A": "A", "MIC_B": "B", "BCLK": "BCK", "WS": "WS", "AMP_DIN": "DIN", "GND": "GND",
              "+3V3": "3V3", "VBUS": "USB", "+5V": "5V"}

# piedino del modulo -> rete (numeri della tabella 3-1 della scheda tecnica)
MODULO = {"1": "GND", "2": "+3V3", "3": "EN", "40": "GND", "41": "GND",
          "13": "USB_DM", "14": "USB_DP",                      # GPIO33, GPIO34: USB Serial/JTAG
          "27": "BOOT", "26": "IO60", "22": "IO37",            # piedini di avvio
          "37": "TX0", "36": "RX0",
          "33": "PDM_CLK_ESP", "30": "MIC_A", "28": "MIC_B",   # GPIO47, 44, 42
          "56": "BCLK_ESP", "31": "BCLK_ESP",                  # GPIO48 e, di riserva sul bordo, GPIO45
          "32": "WS_ESP", "23": "DIN_ESP",                     # GPIO46, 38
          "5": "TASTO_ESP", "9": "LUCE_ESP"}                   # GPIO3, 1
P = {p.ref: p.pezzo for p in POSE}


def schema(cartella):
    s = Schema(NOME, "H-Buddy - scheda principale", [
        "ESP32-S31-WROOM-1-N16R16V, 2 x MAX98357A, USB-C 5 V 3 A", "Scheda tecnica del modulo: v0.5, pre-release (dati provvisori)",
        "Progettata e verificata al computer: mai costruita ne' provata"])

    def due(ref, x, y, a, b, rot=0, **k):
        s.metti(ref, P[ref], x, y, {"1": a, "2": b}, rot, **k)

    s.riquadro("1. USB-C, protezioni e limite di corrente", 2, 2, 72, 40,
               ("CC1 e CC2 a massa con 5,1 kohm: qualunque caricatore USB-C dà 5 V.", "U3 limita a 1,6-1,8 A, parte dolce e non lascia tornare corrente verso la presa."))
    s.metti("J1", P["J1"], 11, 17, {"A1": "GND", "A4": "VBUS", "A5": "CC1", "B5": "CC2", "A6": "USB_DP_C", "B6": "USB_DP_C", "A7": "USB_DM_C", "B7": "USB_DM_C", "SH": "GND",
                                  "A9": "VBUS", "B4": "VBUS", "B9": "VBUS", "A12": "GND", "B1": "GND", "B12": "GND"}, rif=(-15, -21), val=(-15, -18.5))
    due("R1", 25, 13, "CC1", "GND"); due("R2", 31, 13, "CC2", "GND")
    s.metti("U2", P["U2"], 28, 25, {"1": "USB_DP_C", "6": "USB_DP_C", "3": "USB_DM_C", "4": "USB_DM_C", "2": "GND", "5": "VBUS"}, rif=(3.5, -7.5), val=(3.5, -5.3))
    due("R11", 42, 20, "USB_DP_C", "USB_DP", 90, rif=(-1, -2.6), val=(-1, 3.4)); due("R10", 42, 26, "USB_DM_C", "USB_DM", 90, rif=(-1, -2.6), val=(-1, 3.4))
    s.metti("D1", P["D1"], 40, 10, {"1": "VBUS", "2": "GND"}, 270, rif=(3, -1), val=(3, 1.2)); due("C1", 47, 10, "VBUS", "GND")
    s.metti("U3", P["U3"], 58, 12, {"1": "VBUS", "3": "VBUS", "2": "GND", "4": None, "5": "ILIM", "6": "+5V"}, rif=(-9.5, -9), val=(-3, -9))
    due("R3", 67, 21, "ILIM", "GND"); due("C3", 58, 24, "+5V", "GND")
    s.bandiera("VBUS", 48, 21); s.bandiera("GND", 48, 28); s.bandiera("+3V3", 48, 25)

    s.riquadro("2. Da 5 V a 3,3 V, 2 A", 74, 2, 126, 40, ("Vout = 0,6 x (1 + 100/22) = 3,33 V", "Picco del modulo in trasmissione: 375 mA (scheda tecnica, dato provvisorio)."))
    s.metti("U4", P["U4"], 90, 14, {"4": "+5V", "1": "+5V", "2": "GND", "3": "SW", "5": "FB"}, rif=(-6, -7.5), val=(-1, -7.5))
    due("C4", 79, 14, "+5V", "GND"); due("C5", 83, 23, "+5V", "GND")
    due("L1", 102, 13, "SW", "+3V3", 90, rif=(-1, -2.4), val=(-4, 3.2)); due("R4", 100, 22, "+3V3", "FB"); due("R5", 106, 22, "FB", "GND")
    due("C6", 112, 13, "+3V3", "GND"); due("C7", 119, 13, "+3V3", "GND"); due("R26", 113, 23, "+3V3", "LED_A"); s.metti("LED1", P["LED1"], 120, 24, {"2": "LED_A", "1": "GND"}, 90, rif=(9.5, -1), val=(9.5, 1.2))

    s.riquadro("3. Modulo ESP32-S31", 2, 42, 72, 114, (
        "GPIO48 (56) sta sotto la pancia del modulo: GPIO45 (31, sul bordo) porta lo stesso filo ed è la riserva.",
        "Il firmware usa UNO dei due e lascia l'altro come ingresso. GPIO36: tirato su dentro il modulo, non collegato."))
    m = s.metti("U1", P["U1"], 38, 76, MODULO, rif=(-15, -47.3), val=(3, -47.3))
    due("R6", 6, 52, "+3V3", "EN"); due("C10", 12, 52, "EN", "GND"); s.metti("SW1", P["SW1"], 9, 62, {"1": "EN", "2": "GND"}, rif=(-3, -4.5), val=(-8, 3.5))
    due("R7", 6, 73, "+3V3", "BOOT"); due("R8", 12, 73, "+3V3", "IO60"); due("R9", 18, 73, "+3V3", "IO37")
    s.metti("SW2", P["SW2"], 9, 82, {"1": "BOOT", "2": "GND"}, rif=(-3, -4.5), val=(-8, 3.5))
    due("C8", 6, 92, "+3V3", "GND"); due("C9", 12, 92, "+3V3", "GND"); due("R12", 10, 102, "TX0", "TX", 90, rif=(-1, -2.6), val=(-1, 3.4))
    s.metti("J6", P["J6"], 64, 102, {"1": "GND", "2": "TX", "3": "RX0", "4": "EN", "5": "BOOT", "6": "+3V3"}, rif=(-2, -9), val=(-2, 12), scritte=True)

    s.riquadro("4. Segnali audio e comandi", 74, 42, 116, 80, ("Resistenze in serie vicino al modulo: fronti puliti e meno disturbi radio.",))
    for i, (r, a, b) in enumerate((("R13", "PDM_CLK_ESP", "PDM_CLK"), ("R14", "BCLK_ESP", "BCLK"), ("R15", "WS_ESP", "WS"), ("R16", "DIN_ESP", "AMP_DIN"),
                                   ("R20", "TASTO", "TASTO_ESP"), ("R22", "LUCE_ESP", "LUCE"))):
        due(r, 88, 48 + 4.5 * i, a, b, 90, rif=(-1, -2.3), val=(-1, 3.2))
    due("R21", 104, 50, "+3V3", "TASTO_ESP"); due("R27", 104, 64, "LUCE", "GND")

    s.riquadro("5. Cavo piatto verso la scheda comandi", 118, 42, 162, 80, (
        "Filo per filo: il piedino 1 va al piedino 1. Cavo 2x5, passo 2,54, femmina-femmina, 15-20 cm.",
        "MIC_A e MIC_B vanno dritti ai GPIO44 e 42: le resistenze in serie da 47 ohm sono accanto ai microfoni."))
    s.metti("J2", P["J2"], 138, 59, {"1": "+5V", "2": "+5V", "3": "GND", "4": "PDM_CLK", "5": "GND", "6": "MIC_A", "7": "GND", "8": "MIC_B", "9": "TASTO", "10": "LUCE"}, rif=(-3, -9), val=(3, -9), lungo=2, scritte=True)

    s.riquadro("6. Amplificatori: 0,8 W per cassa a fondo scala con R25 montata (6 dB)", 74, 82, 162, 103, ())
    for u, x, sd, op, on, fa, fb, ca, cb, c1, c2, j in (("U5", 86, "SD_SX", "SX_P", "SX_N", "FB1", "FB2", "C15", "C16", "C11", "C12", "J4"),
                                                       ("U6", 131, "SD_DX", "DX_P", "DX_N", "FB3", "FB4", "C17", "C18", "C13", "C14", "J5")):
        s.metti(u, P[u], x, 91, {"1": "AMP_DIN", "16": "BCLK", "14": "WS", "4": sd, "2": "GUADAGNO", "7": "+5V", "8": "+5V", "3": "GND", "11": "GND", "15": "GND", "17": "GND", "9": op, "10": on}, rif=(-9.5, -11), val=(2, -11))
        due(fa, x + 11.5, 87, op, op + "_F", 90, rif=(-1.5, -3.6), val=(9, -3.6)); due(fb, x + 11.5, 91, on, on + "_F", 90, rif=(-1.5, -3.6), val=(9, -3.6))
        due(ca, x + 19, 90, op + "_F", "GND", rif=(1.6, -1), val=(1.6, 1.2)); due(cb, x + 24, 90, on + "_F", "GND", rif=(1.6, -1), val=(1.6, 1.2))
        s.metti(j, P[j], x + 29, 98, {"1": op + "_F", "2": on + "_F", "MP": "GND"}, rif=(-2, -4), val=(-14, 6))
        due(c1, x + 11, 98, "+5V", "GND"); due(c2, x + 16, 98, "+5V", "GND")
    s.riquadro("7. Canale e guadagno", 74, 104, 102, 116, ())
    due("R23", 79, 110, "+3V3", "SD_SX"); due("R24", 87, 110, "+3V3", "SD_DX"); due("R25", 96, 110, "+5V", "GUADAGNO")
    s.riquadro("8. Punti di prova, fori, mire", 128, 2, 162, 40)
    for i, (t, r) in enumerate(PROVE.items()):
        s.metti(t, P[t], 134 + 10 * (i % 3), 8 + 7 * (i // 3), {"1": r}, rif=(1.5, -4.5), val=(1.5, -2.5))
    for i in range(4):
        s.metti(f"H{i + 1}", P[f"H{i + 1}"], 132 + 7 * i, 36, {}, val=(2.2, 1.2))
    for i in range(3):
        s.metti(f"FID{i + 1}", P[f"FID{i + 1}"], 132 + 7 * i, 38.5, {}, val=(2.2, 1.2))
    return s.salva(cartella)


CLASSI = [("Default", .2, .2), ("Alimentazione", .2, .5), ("Casse", .2, .6), ("USB", .2, .5)]
ASSEGNA = [("VBUS", "Alimentazione"), ("+5V", "Alimentazione"), ("+3V3", "Alimentazione"), ("SW", "Alimentazione"),
           *((f"{c}_{p}{f}", "Casse") for c in ("SX", "DX") for p in "PN" for f in ("", "_F")),
           ("USB_DP*", "USB"), ("USB_DM*", "USB")]
# JLCPCB, 4 strati, 1,6 mm, «JLC04161H-7628»
STRAT = stratigrafia([
    ("F.Mask", "Top Solder Mask", 0.01524, "", 0), ("F.Cu", "copper", 0.035, "", 0), ("dielectric 1", "prepreg", 0.2104, "7628", 4.4), ("In1.Cu", "copper", 0.0152, "", 0),
    ("dielectric 2", "core", 1.065, "FR4", 4.6), ("In2.Cu", "copper", 0.0152, "", 0), ("dielectric 3", "prepreg", 0.2104, "7628", 4.4), ("B.Cu", "copper", 0.035, "", 0),
    ("B.Mask", "Bottom Solder Mask", 0.01524, "", 0)])


def scheda(reti, sbroglio=False):
    s = Scheda(NOME, "H-Buddy - scheda principale", STRATI, 100, 120, POSE, reti)
    s.rettangolo_tondo(W, H, 3.5)
    s.monta()
    # USB: D- e D+ su F.Cu, sopra la massa continua di In1, senza via
    y0, y1, y2 = 7.95, 8.8, 10.7
    pad = s.pad
    dm = [pad("J1", "B7"), pad("J1", "A7")]
    dp = [pad("J1", "A6"), pad("J1", "B6")]
    s.pista("USB_DM_C", "F", .2, dm[0], (dm[0][0], y0)); s.pista("USB_DM_C", "F", .2, dm[1], (dm[1][0], y0), (dm[0][0], y0), (dm[0][0] - .85, y1))
    s.pista("USB_DM_C", "F", .5, (dm[0][0] - .85, y1), pad("U2", "4"))
    s.pista("USB_DP_C", "F", .2, dp[0], (dp[0][0], 5.55), (dp[1][0], 5.55), dp[1], (dp[1][0], y2 - .5), (dp[1][0] - .5, y2))
    s.pista("USB_DP_C", "F", .5, (dp[1][0] - .5, y2), pad("U2", "6"))
    s.pista("USB_DP_C", "F", .5, pad("U2", "6"), pad("U2", "1"), pad("R11", "1"))
    s.pista("USB_DM_C", "F", .5, pad("U2", "4"), pad("U2", "3"), pad("R10", "1"))
    a, b = pad("U1", "14"), pad("U1", "13")
    s.pista("USB_DP", "F", .5, pad("R11", "2"), (a[0] + .3, y2), a)
    s.pista("USB_DM", "F", .5, pad("R10", "2"), (b[0] + .6, y1), (b[0], y1 + .6), b)
    for n, m in (("A1", 0), ("A12", 2)):        # massa della presa: dritta sulle linguette del guscio
        g, t = pad("J1", n), [p for p in s.fp["J1"].Pads() if p.GetNumber() == "SH"][m]
        s.pista("GND", "F", .5, g, (g[0] + (.35 if m else -.35), g[1] - .9), s.da_k(t.GetPosition()))
    # VBUS: le due coppie di contatti unite sotto il corpo della presa, poi verso TVS, C1 e U3
    v1, v2 = pad("J1", "A4")[0], pad("J1", "A9")[0]
    for x, g in ((v1, 1), (v2, -1)):        # passano tra la piazzola accanto e il foro del perno
        s.pista("VBUS", "F", .25, (x + .13 * g, 6.3), (x + .13 * g, 5.95), (x + .29 * g, 5.6), (x + .29 * g, 4.5))
    s.pista("VBUS", "F", .8, (v1 + .29, 4.5), (v2 - .29, 4.5))
    s.zona("VBUS", "VBUS", "F", [(33.62, 6.2), (34.2, 6.2), (34.2, 7.75), (36.4, 7.75), (37.6, 6.6), (37.6, 1.2), (40.1, 1.2), (40.1, 11.0), (35.6, 11.0), (35.6, 8.7), (33.62, 8.0)], 5, piena=True)
    s.zona("5V uscita", "+5V", "F", [(41.0, 9.7), (45.6, 9.7), (45.6, 5.5), (46.4, 2.6), (49.4, 2.6), (49.4, 5.8), (47.2, 5.8), (47.2, 10.4), (51.4, 10.4), (51.4, 10.4), (54.7, 10.4), (54.7, 12.95), (52.9, 12.95), (52.9, 14.3),
                                       (50.0, 14.3), (50.0, 12.9), (49.0, 12.2), (43.0, 12.2), (43.0, 11.4), (41.0, 10.9)], 4, piena=True)
    s.pista("+5V", "F", .6, s.pad("U3", 6), (42.9, 10.35)); s.pista("+5V", "F", 1.0, (42.9, 10.35), (46.6, 10.35)); s.pista("+5V", "F", 1.2, (46.6, 10.25), (46.6, 5.4), s.pad("C3", 1))
    s.pista("VBUS", "F", .5, s.pad("U2", 5), (29.4, 9.75)); s.via("VBUS", 29.4, 9.75); s.pista("VBUS", "B", .5, (29.4, 9.75), (29.4, 4.5)); s.via("VBUS", 29.4, 4.5)
    # dorsale dei 5 V fino al convertitore, prima dello sbroglio: nessun segnale la può tagliare
    s.pista("+5V", "F", 1.0, (46.6, 10.35), (47.6, 11.0), (53.2, 11.0), (54.1, 11.0)); s.pista("+5V", "F", .8, (53.87, 11.0), s.pad("C4", 1))
    s.pista("+5V", "F", .7, (52.11, 11.0), s.pad("C5", 1), s.pad("U4", 4))
    s.pista("GND", "F", .4, s.pad("U4", 2), (49.27, 14.6)); s.via("GND", 49.27, 14.6)
    s.zona("SW", "SW", "F", [(45.3, 12.1), (46.9, 12.1), (47.5, 13.1), (49.1, 13.1), (49.1, 14.1), (47.0, 14.1), (47.0, 15.9), (45.3, 15.9)], 6, piena=True)
    s.zona("3V3 uscita", "+3V3", "F", [(36.6, 11.6), (42.2, 11.6), (42.2, 12.1), (43.9, 12.1), (43.9, 15.9), (42.2, 15.9), (42.2, 13.8), (36.6, 13.8)], 6, piena=True)
    for x, y in ((41.5, 12.2), (41.5, 13.2), (42.3, 16.6), (43.2, 16.6), (36.0, 12.4), (36.0, 13.3)):
        s.via("+3V3", x, y)
    s.pista("+3V3", "F", .8, (42.3, 16.6), (42.8, 15.5)); s.pista("+3V3", "F", .8, (43.2, 16.6), (43.1, 15.5)); s.pista("+3V3", "F", .8, (36.0, 12.4), (37.6, 12.6)); s.pista("+3V3", "F", .8, (36.0, 13.3), (37.6, 13.3))
    for x, y in ((46.4, 8.0), (46.4, 9.0), (46.4, 7.0), (54.1, 11.0), (53.2, 11.0)):
        s.via("+5V", x, y)
    # alimentazione del modulo: quattro via accanto a C8 e C9
    s.zona("3V3 modulo", "+3V3", "F", [(1.9, 8.7), (3.2, 8.7), (3.9, 8.6), (6.3, 8.6), (6.3, 10.2), (3.25, 10.4), (3.25, 12.1), (2.3, 12.1), (2.3, 10.4), (1.9, 10.2)], 6, piena=True)
    for x, y in ((3.8, 9.75), (3.8, 8.95), (1.35, 9.4)):
        s.via("+3V3", x, y)
    s.pista("+3V3", "F", .6, (1.35, 9.4), (2.3, 9.3))
    # massa del modulo: via tra le piazzole, mai dentro
    cx, cy = MOD[0] - 12.75 + 15.21, MOD[1] - 1.5       # centro della pancia, con il modulo girato di 90 gradi
    for i in (-.7, .7):
        for j in (-1.4, 0, 1.4):
            s.via("GND", cx + i, cy + j)
            s.via("GND", cx + j, cy + i) if abs(j) > 1 else None
        s.pista("GND", "F", .3, (cx + i, cy - 1.4), (cx + i, cy + 1.4))
    for j in (-1.4, 0, 1.4):
        s.pista("GND", "F", .5, (cx - 1.4, cy + j), (cx + 1.4, cy + j))
    # masse della potenza unite al piano senza raggi termici
    s.piene("C1", "C3", "C4", "C5", "C6", "C7", "C8", "C9", "D1", "U3", "U4", "C11", "C13", "U5", "U6")
    for u in ("U5", "U6"):
        for x in (-.4, .4):         # nella piazzola termica, fra le due finestre della pasta
            o = s.da_k(s.fp[u].GetPosition()); s.via("GND", o[0] + x, o[1])
        for n in (3, 11, 15):
            p, o = s.pad(u, n), s.da_k(s.fp[u].GetPosition())
            s.pista("GND", "F", .25, p, (p[0], o[1] + .5) if n == 15 else (o[0] + (.5 if n == 11 else -.5), p[1]))
    s.pista("GND", "F", .5, s.pad("C5", 2), (53.45, 15.35), s.pad("C4", 2), (54.3, 15.35))
    for x in (53.45, 54.3):
        s.via("GND", x, 15.35)
    for u, fp, fn, r in (("U5", "FB1", "FB2", "SX"), ("U6", "FB3", "FB4", "DX")):      # uscite degli amplificatori: corte, prima dello sbroglio
        p, n = s.pad(u, 9), s.pad(u, 10)
        s.pista(f"{r}_P", "F", .3, p, (p[0] + 1.0, p[1] - .1)); s.pista(f"{r}_P", "F", .5, (p[0] + 1.0, p[1] - .1), s.pad(fp, 1))
        s.pista(f"{r}_N", "F", .3, n, (n[0] + .7, n[1]), (n[0] + 1.0, n[1] + .25)); s.pista(f"{r}_N", "F", .5, (n[0] + 1.0, n[1] + .25), s.pad(fn, 1))
    for p in s.fp["J1"].Pads():
        if p.GetNumber() in ("A1", "A12", "B1", "B12"):
            p.SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_FULL)
    s.pista("GND", "F", .3, s.pad("U3", 2), (40.55, 9.3)); s.via("GND", 40.55, 9.3)
    s.pista("GND", "F", .3, s.pad("R3", 2), (45.1, 7.1)); s.via("GND", 45.1, 7.1)
    piano = [(.3, .3), (W - .3, .3), (W - .3, H - .3), (.3, H - .3)]
    if sbroglio:
        s.niente_vie_nelle_piazzole()
    s.zona("GND", "GND", "1" if sbroglio else "F1B", piano, 0)     # allo sbroglio solo il piano interno: ogni massa riceve la sua via
    s.zona("3V3", "+3V3", "2", [(.3, .3), (44.2, .3), (44.2, 16.0), (50.9, 16.0), (50.9, 19.2), (46.3, 19.2), (46.3, H - .3), (.3, H - .3)], 1)
    s.zona("5V", "+5V", "2", [(44.6, .3), (W - .3, .3), (W - .3, H - .3), (46.7, H - .3), (46.7, 36.2), (26.2, 36.2), (26.2, 23.4), (43.6, 23.4), (43.6, 27.0), (46.7, 27.0), (46.7, 19.6), (51.3, 19.6), (51.3, 15.6), (44.6, 15.6)], 2)
    for i, (x, y) in enumerate(FORI):
        s.vietata(f"foro {i + 1}", [(x + 3.1 * a, y + 3.1 * b) for a, b in ((-1, -.42), (-.42, -1), (.42, -1), (1, -.42), (1, .42), (.42, 1), (-.42, 1), (-1, .42))], "F12B")
    return s


def cuciture(s):
    """Via di massa messe dopo lo sbroglio, dove c'è posto: accanto all'antenna, attorno ai bordi, vicino agli amplificatori."""
    from cuci import cuci
    return cuci(s, [(.9, y) for y in (12.6, 14.5, 16.5, 18.5, 20.5, 22.5, 24.5, 26.5, 28.2)], 2.4, (.9, .9, W - .9, H - .9), lambda x, y: min(x, W - x) + min(y, H - y) > 3)


def interno():
    """Dove può stare la serigrafia, in coordinate KiCad."""
    from shapely.geometry import box
    return box(100.4, 120.4 - H, 99.6 + W, 119.6)


def serigrafia(s):
    t = s.scritta
    t("H-Buddy", 24.6, 44.1, 1.5); t("principale v1.1", 24.6, 42.4, .9)
    t("RESET", 33.0, 44.9, 1.0); t("BOOT", 41.4, 44.9, 1.0)
    for x, n in zip((11.15, 13.69, 16.23, 18.77, 21.31, 23.85), ("GND", "TX", "RX", "EN", "BT", "3V3")):
        t(n, x, 52.0, .8)
    t("CASSA SX", 53.4, 47.4, .9); t("CASSA DX", 51.0, 34.6, .9)
    t("+", 55.6, 36.8, 1.2); t("-", 55.6, 46.2, 1.2); t("+", 55.6, 25.8, 1.2); t("-", 55.6, 35.4, 1.2)
    t("CAVO COMANDI", 33.0, 36.4, .9); t("1", 26.0, 24.3, 1.0)
    for r, n in PROVE.items():
        x, y = next((p.x, p.y) for p in POSE if p.ref == r)
        t(NOMI_PROVE[n], x, y + (1.5 if r not in ("TP11",) else 1.4), .8)
    t("USB-C 5V 3A", 31.4, 10.5, 1.0, retro=True); t("H-Buddy principale v1.1", 34, 27.5, 1.2, retro=True)
    t("progettata, mai provata", 34, 25.3, 1.0, retro=True); t("ANTENNA: niente metallo entro 15 mm", 3.0, 27.5, .9, rot=90, retro=True)
