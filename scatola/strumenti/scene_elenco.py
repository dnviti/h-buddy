# Elenco delle immagini. Continua scene.py, con le stesse variabili.
T = lambda *n: copie(O, *n)
S = lambda *n: [f"{a} ({k})" if k > 1 else a for a, da, a_ in n for k in range(da, a_ + 1)]
V10, V8, V6, V3 = "Vite autofilettante 2.2x10", "Vite autofilettante 2.2x8", "Vite autofilettante 2x6", "Vite autofilettante 3x10"
V_BASSO, V_ALTO, V_CAM, V_SU, V_COM = S((V10, 1, 8)), S((V10, 9, 16)), S((V10, 17, 20)), S((V8, 1, 2)), S((V6, 1, 4))
V_SX, V_DX = S((V3, 1, 4)), S((V3, 5, 8))
CAPP, STOMIC, GUMIC = T("Cappuccio microfono"), T("Stoffa microfono"), T("Guarnizione microfono")
DISCO = ["Disco", "Anello luce", "Tasto", *CAPP]
CASSA = {s: [f"Cassa DMA45-8{k}", f"Membrana cassa{k}"] for s, k in (("sinistra", ""), ("destra", " (2)"))}
CAMERE = [f"Camera {s}, guscio {g}" for s in ("sinistra", "destra") for g in ("davanti", "dietro")]
CONDOTTI, GRIGLIE, GUCOND, GUCASSA = ["Condotto sinistro", "Condotto destro"], T("Guarnizione griglia sinistra", "Guarnizione griglia destra"), T("Guarnizione condotto"), T("Guarnizione cassa")
PIEDINI, APPOGGI, RONDELLE, PASSA = T("Piedino adesivo"), T("Schiuma appoggio"), T("Rondella di schiuma"), ["Passafilo sinistro", "Passafilo destro"]
FUORI = ["Cupola", *DISCO, "Base", "Fondo", "Anello basso", "Anello alto", *PIEDINI]
STOFFE = ["Stoffa cupola", *STOMIC]
TUTTE_CASSE = [*CASSA["sinistra"], *CASSA["destra"]]
AV = Vector((q, q, 0))                                   # davanti alla cassa sinistra
NG = Vector((0.640, 0.768, 0))                           # normale del giunto tra i due gusci, camera sinistra
sposta = lambda v, k: tuple(v * k)

# --- foto
if vuole("chiuso"):
    metti(FUORI + STOFFE)
    foto("chiuso", 28, 27, 620, (0, 0, 41))
if vuole("retro"):
    metti(FUORI + STOFFE + ["Cavo USB-C"])
    foto("retro", 158, 12, 560, (0, 0, 38))
if vuole("sotto"):
    metti(FUORI + STOFFE)
    foto("sotto", 20, -52, 620, (0, 0, 20), 80, tavolo=False)
if vuole("senza_stoffa"):
    metti(FUORI + TUTTE_CASSE + CONDOTTI)
    foto("senza_stoffa", 34, 27, 620, (0, 0, 41))

# --- esploso
if vuole("esploso"):
    X = lambda r, z, s: (s * r * .87, s * r * -.5 * -1, z)         # punto sul fianco, a destra o a sinistra di chi guarda
    for i, (nomi, z, testo, p) in enumerate((
            (["Tasto"], 300, "tasto", (13, 85)), (["Anello luce"], 280, "anello luce", (17, 85)), (["Disco", *STOMIC], 240, "disco", (49, 83)), (CAPP, 218, "4 cappucci con la stoffa", None), (GUMIC, 208, None, None),
            (["Scheda comandi"], 190, "scheda comandi", (39, 80.5)), (V_COM, 172, "4 viti 2 × 6", None), (["Stoffa cupola"], 92, "stoffa della cupola", (80, 55)), (["Cupola"], 18, "cupola", (81, 50)),
            (["Anello alto"], -62, "anello alto", (61, 76)), (V_ALTO, -78, "8 viti 2.2 × 10", None), (["Anello basso"], -66, "anello basso", (80, 34)), (V_BASSO, -82, "8 viti 2.2 × 10", None),
            (["Base"], -228, "base", (83, 24)), (["Scheda principale"], -300, "scheda principale", None), (APPOGGI, -304, None, None), (["Fondo"], -340, "fondo", (70, 2)), (PIEDINI, -354, "4 piedini", None))):
        metti(nomi, d=(0, 0, z))
        punti = {CAPP[0]: (42, 0, 84), V_COM[0]: (-23.3, 23.3, 80), V_ALTO[0]: (41, 41, 74), V_BASSO[0]: (71.1, 16.6, 33), PIEDINI[0]: (47, 34.7, -1), "Scheda principale": (31, -20, 11)}
        if testo:
            s = 1 if i % 2 else -1
            a = math.radians(30 + 90 * s * .96)
            c = punti.get(nomi[0]) or (p[0] * math.sin(a), p[0] * math.cos(a), p[1])
            voce(testo, (c[0], c[1], c[2] + z))
    for s in (1, -1):
        lato = "sinistra" if s > 0 else "destra"
        a, g, z = Vector((s * q, q, 0)), Vector((s * NG.x, NG.y, 0)), -142
        U = lambda v, k: (v.x * k, v.y * k, z)
        metti([f"Condotto {'sinistro' if s > 0 else 'destro'}", f"Guarnizione griglia {lato}"], d=U(a, 74))
        metti(GUCOND[0 if s > 0 else 1], d=U(a, 58))
        metti(CASSA[lato], d=U(a, 36))
        metti(GUCASSA[0 if s > 0 else 1], d=U(a, 20))
        metti(f"Camera {lato}, guscio davanti", d=(0, 0, z))
        metti(f"Camera {lato}, guscio dietro", d=U(g, -26))
    voce("camera: 2 gusci incollati", (-45, 0, -76))
    voce("cassa", (58 + 25, 24 + 25, -118))
    voce("schiuma 3 mm", (-62 - 41, 62 - 34 + 41, -78))
    voce("condotto", (72 + 48, 30 + 48, -100))
    disegno("esploso", 30, 18, 1700, laterale=.5)

# --- sezioni
TAGLIO = [k for k in O if k not in ("Telo", "Cavo USB-C")]
COLSEZ = {"Stoffa cupola": "rosso", "Stoffa microfono": "rosso", "Cupola": "grigio2", "Anello basso": "arancio", "Anello alto": "arancio", "Disco": "chiaro", "Cappuccio microfono": "arancio", "Condotto sinistro": "arancio2", "Condotto destro": "arancio2"}
if vuole("sezione_cassa"):
    sezione(TAGLIO, 45, 0.0, COLSEZ | {"Anello basso": "scuro", "Anello alto": "scuro", "Cappuccio microfono": "grigio2"})
    P = lambda k, z: (q * k, q * k, z)
    for t, k, z in (("griglia", 81, 60), ("condotto", 72, 40), ("schiuma 3 mm", 64, 26), ("cassa", 48, 45), ("camera a tenuta", 8, 69), ("disco e scheda comandi", 25, 87), ("stoffa", -72, 74), ("fondo a baionetta", -20, 1.5), ("scheda principale", -14, 11)):
        voce(t, P(k, z))
    disegno("sezione_cassa", 135, 5, mira=(0, 0, 43), orto=236, dim=(1900, 960))
if vuole("blocco_cupola"):
    az = 112.5
    A = lambda r, z: (r * math.sin(math.radians(az)), r * math.cos(math.radians(az)), z)
    sezione(["Cupola", "Stoffa cupola", "Anello basso", "Base", *V_BASSO], az, 0.0, COLSEZ | {"Base": "scuro", V10: "metallo"})
    for t, r, z in (("cupola", 81, 48), ("stoffa", 83.6, 38), ("anello basso: spinge e stringe", 79, 33), ("vite 2.2 × 10", 72.9, 40), ("base", 82, 25)):
        voce(t, A(r, z))
    disegno("blocco_cupola", az + 90, 4, mira=A(73.5, 37), orto=54, dim=(1700, 1000))
if vuole("blocco_alto"):
    sezione(["Cupola", "Stoffa cupola", "Anello alto", "Disco", *V_ALTO], 90, 0.0, COLSEZ | {V10: "metallo"})
    for t, r, z in (("cupola", 63, 81), ("stoffa", 50.2, 83), ("anello alto: chiude dal basso", 59, 76), ("vite 2.2 × 10", 58, 81), ("disco", 45, 87)):
        voce(t, (r, 0, z))
    disegno("blocco_alto", 180, 4, mira=(56, 0, 80), orto=48, dim=(1700, 1000))

# --- disco da sotto
if vuole("disco_sotto"):
    metti([*DISCO, "Scheda comandi", *V_COM])
    voce("4 viti 2 × 6", (23.3, -23.3, 78.5))
    voce("scheda comandi", (30, 12, 79.9))
    voce("connettore del cavo piatto", (0, -26, 70.4))
    voce("disco", (-47, 0, 78.7))
    disegno("disco_sotto", 160, -48, 1600, laterale=.7)

# --- camera
if vuole("camera_esplosa_1"):
    C = "Camera sinistra, guscio"
    for nomi, v, k, mat in ((["Passafilo sinistro"], NG, -58, None), ([f"{C} dietro"], NG, -36, None), ([f"{C} davanti"], AV, 0, "arancio2"), ([GUCASSA[0]], AV, 20, None), (CASSA["sinistra"], AV, 42, None), (V_SX, AV, 60, "rosso"),
                            ([GUCOND[0]], AV, 78, None), (["Condotto sinistro"], AV, 94, "arancio"), (["Guarnizione griglia sinistra"], AV, 112, None)):
        metti(nomi, mat, d=sposta(v, k))
    W = lambda p, v, k: tuple(Vector(p) + v * k)
    for t, p, v, k in (("passafilo", (21.5, -51, 44), NG, -58), ("guscio dietro", (30, -20, 69), NG, -36), ("guscio davanti", (36, 24, 72), AV, 0), ("guarnizione 2 mm", (45, 40, 68), AV, 20), ("cassa", (50, 26, 67), AV, 42), ("4 viti 3 × 10", (30, 55, 65.5), AV, 60),
                       ("schiuma 3 mm", (62, 29, 68), AV, 78), ("condotto", (60, 40, 70), AV, 94), ("schiuma della griglia", (60, 58, 72), AV, 112)):
        voce(t, W(p, v, k))
    disegno("camera_esplosa_1", 112, 30, 1900)
if vuole("camera_esplosa_2"):                             # il giunto, tagliato in orizzontale: si vede dall'alto
    bpy.ops.mesh.primitive_cube_add(size=400, location=(0, 0, 245))
    cubo = bpy.context.object
    for k, m, d in (("Camera sinistra, guscio davanti", "arancio2", (0, 0, 0)), ("Camera sinistra, guscio dietro", "camera", (0, 0, 0))):
        r = M.booleana(O[k], cubo, "DIFFERENCE", "t_" + k)
        r.data.materials.clear()
        r.data.materials.append(MAT[m])
        for p in r.data.polygons:
            p.material_index = 0
            p.use_smooth = p.use_smooth and p.normal.z < .99
        r.hide_render = False
        r.location = d
        SCENA.append(r)
    bpy.data.objects.remove(cubo)
    voce("guscio davanti, con la gola", (56.9, -1.6, 45))
    voce("guscio dietro, con la linguetta a V", (55.6, -5.6, 45))
    voce("qui va la colla", (57.95, -4.75, 45))
    disegno("camera_esplosa_2", 45, 89.9, mira=(57.0, -3.9, 45), orto=10, dim=(1100, 760))

# --- chiusura del fondo
if vuole("chiusura_fondo_1"):
    metti("Base", "grigio")
    metti("Fondo", "arancio", d=(0, 0, -34), giro=6.3)
    for a in (22, 104, 256, 338):
        r = 60
        freccia((r * math.sin(math.radians(a)), r * math.cos(math.radians(a)), -24), (0, 0, 20))
    voce("denti della base", (67 * math.sin(math.radians(256)), 67 * math.cos(math.radians(256)), 5))
    voce("6 ganci del fondo", (68 * math.sin(math.radians(110)), 68 * math.cos(math.radians(110)), -26))
    disegno("chiusura_fondo_1", 200, 38, laterale=.35, dim2=(1200, 900))
if vuole("chiusura_fondo_2"):
    metti("Base", "grigio", GIU)
    metti("Fondo", "arancio", GIU)
    freccia_tonda(56, -3, 18, -24, GIU)
    voce("lingua a scatto: scatta a fine corsa", (63 * math.sin(math.radians(72)), 63 * math.cos(math.radians(72)), 0), GIU)
    voce("visto da sotto, gira in senso orario", (56 * math.sin(math.radians(-2)), 56 * math.cos(math.radians(-2)), -3), GIU)
    disegno("chiusura_fondo_2", 0, 58, laterale=.35, dim2=(1200, 900))
if vuole("chiusura_fondo_3"):                             # un gancio sul suo dente, dall'interno
    az = 104
    A = lambda r, z, a=az: (r * math.sin(math.radians(a)), r * math.cos(math.radians(a)), z)
    metti("Base", "grigio")
    metti("Fondo", "arancio")
    voce("gancio del fondo", A(66, 5.6, 104))
    voce("dente della base", A(72, 9, 102.3))
    disegno("chiusura_fondo_3", az + 180 + 28, 38, mira=A(68, 7, 104), orto=52, dim=(1200, 900))
if vuole("chiusura_fondo_4"):                             # la lingua e il dente che la ferma, da sotto
    A = lambda r, z, a: (r * math.sin(math.radians(a)), r * math.cos(math.radians(a)), z)
    metti("Base", "grigio", GIU)
    metti("Fondo", "arancio", GIU)
    voce("lingua a scatto", A(62, 0, 69), GIU)
    voce("fessura per il cacciavite piatto", A(66.5, 0, 76), GIU)
    disegno("chiusura_fondo_4", 300, 62, mira=GIU @ Vector(A(63, 0, 68)), orto=62, dim=(1200, 900))

# --- pezzi di prova, come escono dal piatto
if vuole("prove"):
    coppie = [("scatto del disco", "prova_anello_alto", "prova_disco"), ("scatto della base", "prova_anello_basso", "prova_base"), ("gancio del fondo", "prova_base", "prova_fondo"), ("stoffa in basso", "prova_cupola", "prova_anello_basso"),
              ("stoffa del microfono", "prova_microfono", "cappuccio_x1"), ("giunto da incollare", "prova_giunto_linguetta", "prova_giunto_gola"), ("tenuta dell'aria", "prova_tenuta_a", "prova_tenuta_b")]
    tinte = {"prova_cupola": "grigio2", "prova_anello_alto": "scuro", "prova_anello_basso": "arancio", "prova_base": "base", "prova_fondo": "giallo", "prova_disco": "camera", "prova_microfono": "camera", "cappuccio_x1": "grigio2",
             "prova_giunto_linguetta": "camera", "prova_giunto_gola": "camera", "prova_tenuta_a": "grigio", "prova_tenuta_b": "arancio2"}
    posti = {}
    for i, n in enumerate(("prova_anello_alto", "prova_disco", "prova_microfono", "cappuccio_x1", "prova_cupola", "prova_anello_basso", "prova_base", "prova_fondo", "prova_giunto_linguetta", "prova_giunto_gola", "prova_tenuta_a", "prova_tenuta_b")):
        o = M.carica(f"{D['prove']}/{n}.stl", n)
        o.data.materials.append(MAT[tinte[n]])
        liscia(o)
        lo, hi = M.scatola(o)
        c = (lo + hi) / 2
        giro = Matrix.Rotation(math.radians({"prova_cupola": 90, "prova_anello_basso": 90, "prova_base": 90}.get(n, 0)), 4, "Z")
        x, y = (i % 4) * 82 - 123, 78 - (i // 4) * 78
        o.matrix_world = Matrix.Translation((x, y, 0)) @ giro @ Matrix.Translation((-c[0], -c[1], -lo[2]))
        SCENA.append(o)
        voce("#" + n, (x, y - 34, 0))
    disegno("prove", 180, 58, 1700, margine=1.2)

# --- montaggio, nell'ordine verificato
if vuole("m_01"):
    F = GIU
    for nomi, z, mat in (("Disco", 0, "grigio"), ("Anello luce", -22, "anello"), ("Tasto", -40, "chiaro"), (CAPP + STOMIC, -30, None), (GUMIC, -46, None), ("Scheda comandi", -62, None), (V_COM, -88, "rosso")):
        for o in metti(nomi, mat, F, (0, 0, z)):
            if radice(o.name).startswith("Cappuccio"):
                o.data.materials[0] = MAT["arancio"]
    for t, p in (("disco, faccia in giù", (-47, 0, 80)), ("1  anello luce", (-16, 6, 62)), ("2  tasto", (-12, 5, 44)), ("3  cappucci vestiti di stoffa", (41, 0, 53)), ("4  schiume forate", (37, 0, 36.5)), ("5  scheda comandi", (-37, 0, 18)), ("6  quattro viti 2 × 6 in croce", (23.3, -23.3, -8))):
        voce(t, p, F)
    disegno("m_01", 14, 24, 1500, laterale=.5)
if vuole("m_02"):
    C = "Camera sinistra, guscio"
    for nomi, v, k, mat in (([f"{C} davanti"], AV, 0, "grigio"), ([GUCASSA[0]], AV, 16, None), (CASSA["sinistra"], AV, 36, None), (V_SX, AV, 54, "rosso"), ([GUCOND[0]], AV, 72, None), ([f"{C} dietro"], NG, -40, "arancio"), (["Passafilo sinistro"], NG, -58, None)):
        metti(nomi, mat, d=sposta(v, k))
    W = lambda p, v, k: tuple(Vector(p) + v * k)
    for t, p, v, k in (("1  schiuma 2 mm", (45, 40, 68), AV, 16), ("2  cassa col suo cavo", (50, 26, 67), AV, 36), ("3  quattro viti 3 × 10", (30, 55, 65.5), AV, 54), ("4  guscio dietro, colla nella gola", (28, -18, 69.5), NG, -40), ("5  passafilo e silicone", (21.5, -51, 44), NG, -58), ("6  cornice di schiuma 3 mm", (62, 29, 68), AV, 72),
                       ("guscio davanti", (36, 24, 72), AV, 0)):
        voce(t, W(p, v, k))
    disegno("m_02", 115, 30, 1900)
if vuole("m_03"):
    metti("Telo", d=(0, 0, 62))
    metti("Cupola", "grigio")
    metti("Anello alto", "arancio", d=(0, 0, -62))
    metti(V_ALTO, "rosso", d=(0, 0, -84))
    freccia((0, 0, -4), (0, 0, 34))
    for t, p in (("1  anello alto, da sotto", (61, 0, 14)), ("2  stoffa, bordo del foro dentro la bocca", (70, 0, 132)), ("cupola", (80, 0, 55)), ("3  otto viti 2.2 × 10, in croce", (58, 0, -10))):
        voce(t, p)
    disegno("m_03", 24, 16, 1500, laterale=.5)
if vuole("m_04"):
    metti(["Telo"], None, GIU)
    metti("Cupola", "grigio", GIU)
    metti("Anello alto", "grigio2", GIU)
    metti(V_ALTO, "metallo", GIU)
    metti("Condotto sinistro", "arancio", GIU)
    metti("Guarnizione griglia sinistra", "schiuma", GIU)
    metti("Condotto destro", "arancio", GIU, (0, 0, -46))
    metti("Guarnizione griglia destra", "schiuma", GIU, (0, 0, -46))
    freccia((-52, 52, -8), (0, 0, 26), GIU)
    for t, p in (("condotto sinistro incollato", (52, 52, 24)), ("condotto destro", (-46, 46, -23)), ("schiuma 3 mm sul bordo curvo", (-62, 48, 2)), ("DAVANTI", (0, 112, 40))):
        voce(t, p, GIU)
    disegno("m_04", 205, 46, 1700, laterale=.55)
if vuole("m_05"):
    metti(["Stoffa cupola"], None, GIU)
    metti("Cupola", "grigio", GIU)
    metti("Anello alto", "grigio2", GIU)
    metti(CONDOTTI, "grigio2", GIU)
    metti("Anello basso", "arancio", GIU, (0, 0, -34))
    metti(V_BASSO, "rosso", GIU, (0, 0, -58))
    freccia((0, -72, -18), (0, 0, 20), GIU)
    for t, p in (("anello basso: le tacche larghe attorno ai condotti", (62, 46, -4)), ("otto viti 2.2 × 10, in croce", (-67.4, -27.9, -26)), ("stoffa girata dentro l'orlo", (83, 0, 32)), ("DAVANTI", (0, 88, 38))):
        voce(t, p, GIU)
    disegno("m_05", 205, 40, 1700, laterale=.65)
SOTTO = lambda F: (metti(["Stoffa cupola"], None, F), metti("Cupola", "grigio", F), metti(["Anello alto", "Anello basso", *CONDOTTI], "grigio2", F), metti(V_BASSO, "metallo", F))
if vuole("m_06_1"):
    SOTTO(GIU)
    cs = [k for k in CAMERE if "sinistra" in k]
    metti(cs, "arancio", GIU)
    metti(CASSA["sinistra"], None, GIU)
    metti(V_CAM[:2], "rosso", GIU)
    d = (3 * q, -3 * q, -62)
    metti([k for k in CAMERE if "destra" in k], "arancio", GIU, d)
    metti(CASSA["destra"], None, GIU, d)
    metti(GUCOND[1], "schiuma", GIU, d)
    metti(RONDELLE[2:], "schiuma", GIU, (3 * q, -3 * q, -48))
    metti(V_CAM[2:], "rosso", GIU, (3 * q, -3 * q, -76))
    freccia((-30, 0, -34), (0, 0, 24), GIU)
    for t, p in (("camera sinistra al suo posto", (30, 0, 22)), ("camera destra: sale 3 mm arretrata, poi avanti", (-40, 0, -42)), ("rondelle di schiuma sulle orecchie", (-53, 11.5, -19.5)), ("due viti 2.2 × 10 per camera", (-58, 13.6, -50)), ("DAVANTI", (0, 88, 38))):
        voce(t, p, GIU)
    disegno("m_06_1", 200, 40, 1300, laterale=.45)
if vuole("m_06_2"):
    SOTTO(I)
    metti(CAMERE, "arancio")
    metti(V_SU, "rosso", d=(0, 0, 16))
    for x in (36, -36):
        freccia((x, 22, 140), (0, 0, -34))
    voce("prima le due viti 2.2 × 8, dalla bocca", (36, 22, 95))
    voce("DAVANTI", (0, 84, 40))
    disegno("m_06_2", 20, 46, 1100, laterale=.45)
TESTA = [*DISCO, *STOMIC, "Scheda comandi", *V_COM]
if vuole("m_07"):
    SOTTO(I)
    metti(CAMERE, "grigio2")
    metti(V_SU, "metallo")
    for o in metti(TESTA, None, d=(0, 0, 52)):
        if o.name.startswith("Disco"):
            o.data.materials[0] = MAT["arancio"]
    metti("Cavo piatto", "blu", d=(0, 0, 26))
    freccia((-66, 0, 134), (0, 0, -36))
    for t, p in (("disco completo: un verso solo", (48, 0, 138)), ("cavo piatto già innestato, scende dietro le camere", (9, -28, 100)), ("premi sul bordo finché scattano le 6 linguette", (-66, 0, 118)), ("DAVANTI", (0, 84, 40))):
        voce(t, p)
    disegno("m_07", 28, 24, 1500, laterale=.5)
if vuole("m_08"):
    SOTTO(GIU)
    metti(CAMERE, "grigio2", GIU)
    metti(TUTTE_CASSE, None, GIU)
    metti("Base", "arancio", GIU, (0, 0, -52))
    for a in (90, 270):
        freccia((95 * math.sin(math.radians(a)), 0, -30), (0, 0, 34), GIU)
    B = lambda r, a, z: (r * math.sin(math.radians(a)), r * math.cos(math.radians(a)), z)
    for t, p in (("base: premi finché scattano i 5 bracci", (83, 0, -30)), ("nicchia USB-C dietro", (-2, -80, -40)), ("5 finestre nell'anello basso", B(71, 90, 29.2)), ("DAVANTI", (0, 88, 38))):
        voce(t, p, GIU)
    disegno("m_08", 200, 34, 1700, laterale=.6)
if vuole("m_09"):
    metti("Fondo", "grigio")
    metti("Scheda principale", d=(0, 0, 26))
    metti(APPOGGI, "arancio", d=(0, 0, 14))
    freccia((-40, -38, 34), (0, 0, -18))
    freccia((33, -38, 34), (0, 0, -18))
    for t, p in (("scheda principale", (6, -13, 37.5)), ("1  bordo dietro sotto i 2 labbri", (-20, -65, 12.5)), ("2  premi davanti: scattano le 2 linguette ai lati", (-34.5, -30, 13)), ("3  dischetti di schiuma", (50, -20, 40.5)), ("USB-C", (-2.4, -65, 39)), ("lingua del fondo", (60, 19, 3))):
        voce(t, p)
    disegno("m_09", 205, 36, 1500, laterale=.5)
if vuole("m_10"):
    metti(["Stoffa cupola"], None, GIU)
    metti("Base", "grigio", GIU)
    metti("Fondo", "arancio", GIU, giro=6.3)
    metti(PIEDINI, "piede", GIU, giro=6.3)
    freccia_tonda(58, -3, 14, -26, GIU)
    for t, p in (("appoggia il fondo girato di 6 gradi, poi gira in senso orario", (58 * math.sin(math.radians(-6)), 58 * math.cos(math.radians(-6)), -4)), ("la lingua scatta: è chiuso", (63 * math.sin(math.radians(78)), 63 * math.cos(math.radians(78)), 0)),
                 ("4 piedini, per ultimi", (-41.4, 34.7, -2.5)), ("nicchia USB-C", (-2.4, -76, 6)), ("DAVANTI", (0, 80, 6))):
        voce(t, p, GIU)
    disegno("m_10", 180, 52, 1500, laterale=.5)
