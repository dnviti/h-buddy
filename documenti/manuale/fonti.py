"""Dati del manuale presi dai file del progetto: scatola/, pcb/, firmware/, prezzi.json e l'integrazione di Home Assistant.

Qui si scrive a mano solo «dove si usa». Se una fonte cambia e qualcosa non torna, un assert ferma la costruzione.
"""
import json
import math
import pathlib
import re
import sys
from collections import Counter

QUI = pathlib.Path(__file__).resolve().parent
RADICE = QUI.parent.parent
sys.dont_write_bytecode = True
sys.path[:0] = [str(QUI), str(RADICE / "scatola/strumenti")]
import immagini as IMM  # noqa: E402
import piatti_dati as PD  # noqa: E402


def leggi(f):
    return (RADICE / f).read_text(encoding="utf-8")


PROGETTO, VERIFICA, PCB, FW, PROTO = (leggi(f) for f in ("scatola/progetto.md", "scatola/verifica_schede.md", "pcb/README.md", "firmware/README.md", "prototipo/README.md"))
PREZZI = json.loads(leggi("documenti/manuale/prezzi.json"))
TEMPI = json.loads(leggi("scatola/stampa/tempi_piatti.json"))
STOFFA = json.loads(leggi("scatola/stoffa/misure.json"))
DISTINTA = json.loads(leggi("scatola/distinta.json"))


def tabella(testo, dopo, inizio="|"):
    """Righe di una tabella Markdown: la prima dopo la frase «dopo» che comincia con «inizio». Torna (testa, righe)."""
    t = testo[testo.index(dopo):]
    t = t[re.search("^" + re.escape(inizio), t, re.M).start():]
    r = [[c.strip() for c in re.split(r"(?<!\\)\|", x.strip()[1:-1])] for x in re.match(r"(?:\|.*(?:\n|$))+", t)[0].splitlines()]
    return r[0], r[2:]


def vir(x, n=2):
    return f"{x:.{n}f}".replace(".", ",")


euro = lambda x: vir(x) + " €"
ore = lambda m: f"{m // 60} h {m % 60:02d} min" if m >= 60 else f"{m} min"

# ---------------------------------------------------------------- piatti, pezzi, filamento
PIATTI = {p["numero"]: p for p in TEMPI["piatti"]}
assert DISTINTA["stampa"]["piatti"] == TEMPI["piatti"], "distinta.json e tempi_piatti.json non coincidono"
MIN_TOT, G_TOT = sum(p["minuti"] for p in PIATTI.values()), sum(p["grammi"] for p in PIATTI.values())
COLORE = {n: {PD.TUTTI[k]["filamento"] for k in p["pezzi"]} for n, p in PIATTI.items()}
assert all(len(c) == 1 for c in COLORE.values())
COLORE = {n: c.pop() for n, c in COLORE.items()}
assert sum((Counter(p["pezzi"]) for n, p in PIATTI.items() if n > 1), Counter()) == Counter({k: v["quanti"] for k, v in PD.STAMPATI.items()})
nome_colore = lambda f: PD.COLORI[f][0].upper() + PD.COLORI[f][1:]


def piatti():
    r = [[str(n), p["nome"].replace(" (stampa prima questo)", ""), "12 pezzi di prova: {tab:prove}" if n == 1 else ", ".join((f"{q} × " if q > 1 else "") + f"`{k}`" for k, q in p["pezzi"].items()),
          nome_colore(COLORE[n]), ore(p["minuti"]), vir(p["grammi"], 0)] for n, p in PIATTI.items()]
    return r + [["", "Totale", "", "", ore(MIN_TOT), vir(G_TOT, 0)]]


assert len(PIATTI[1]["pezzi"]) == 12


def filamento():
    out = []
    for f in PD.COLORI:
        n = [k for k in PIATTI if COLORE[k] == f]
        out.append([nome_colore(f), ", ".join(map(str, n)), vir(sum(PIATTI[k]["grammi"] for k in n), 0) + " g"])
    return out + [["Totale", "", vir(G_TOT, 0) + " g"]]


NOMI = {"cappuccio": ["cappuccio"], "condotto": ["condotto"], "camera, guscio davanti": ["camera_davanti_sinistra", "camera_davanti_destra"], "camera, guscio dietro": ["camera_dietro_sinistra", "camera_dietro_destra"]}
_, _pz = tabella(PROGETTO, "## Pezzi", "| Pezzo")


def pezzi():
    out, visti = [], set()
    for nome, n, faccia, supp, pieno, _, _ in _pz:
        k = NOMI.get(nome, [nome])
        q = sum(PD.STAMPATI[x]["quanti"] for x in k)
        assert all(PD.STAMPATI[x]["pieno"] == int(pieno[:-1]) and PD.STAMPATI[x]["supporti"] == supp.startswith("sì") for x in k), nome
        visti |= set(k)
        dove = sorted({p for p in PIATTI if p > 1 for x in k if x in PIATTI[p]["pezzi"]})
        out.append(["`" + nome.replace("camera, guscio ", "camera_") + "`", str(q) if len(k) == 1 else "1 + 1", faccia.split(";")[0].capitalize().replace("Cassa", "cassa"), "No" if supp == "no" else supp[0].upper() + supp[1:], pieno, ", ".join(map(str, dove))])
    assert visti == set(PD.STAMPATI)
    return out


_, _mat = tabella(PROGETTO, "**Impostazioni comuni:**", "| | PETG")
MATERIALI = [[a[0].upper() + a[1:], b, c.replace("**chiusa**", "**chiusa**")] for a, b, c in _mat]
IMPOSTAZIONI = [["Ugello", "0,4 mm"], ["Strati", vir(float(PD.impostazioni()["layer_height"]), 1) + " mm"], ["Pareti", PD.MODIFICHE["wall_loops"] + ", a larghezza variabile (Arachne)"],
                ["Strati pieni sopra e sotto", f"{PD.MODIFICHE['top_shell_layers']} e {PD.MODIFICHE['bottom_shell_layers']}"], ["Pieno, supporti e bordo di adesione", "Già scelti pezzo per pezzo: {tab:pezzi}"],
                ["Ugello e piatto, PETG", f"{PD.PETG['nozzle_temperature']} °C e {PD.PETG['textured_plate_temp']} °C"], ["Ventola, PETG", f"{PD.PETG['fan_min_speed']}–{PD.PETG['fan_max_speed']}%, {PD.PETG['overhang_fan_speed']}% sui ponti"]]
assert "ugello 0.4, strati 0.2, 4 pareti, 5 strati sopra e sotto" in PROGETTO and PD.MODIFICHE["wall_loops"] == "4" and PD.MODIFICHE["top_shell_layers"] == PD.MODIFICHE["bottom_shell_layers"] == "5"

# ---------------------------------------------------------------- viti
_dove = {"Anello basso su cupola": "anello_basso", "Anello alto su cupola": "anello_alto", "Camere su anello basso": "camere", "Camere su anello alto": "camere", "Scheda comandi su disco": "disco", "Casse su camere": "casse"}
misura = lambda v: v.replace(".", ",").removesuffix(" mm")
GIUNTI_VITI = [(g["giunto"], g["vite"], g["quantita"]) for g in DISTINTA["viti"]["gruppi"]]


def viti():
    r = [[g.replace(" su ", " → "), misura(v), str(n), "{cap:m_" + _dove[g] + "}"] for g, v, n in GIUNTI_VITI]
    return r + [["Totale", "", str(N_VITI), ""]]


N_VITI = sum(n for _, _, n in GIUNTI_VITI)
assert f"In tutto {N_VITI} viti autofilettanti" in PROGETTO and DISTINTA["viti"]["totale"] == N_VITI and DISTINTA["viti"]["inserti"] == 0
PER_MISURA = Counter()
for _, _v, _n in GIUNTI_VITI:
    PER_MISURA[misura(_v)] += _n

# ---------------------------------------------------------------- prezzi
RIGHE, SPED = PREZZI["righe"], PREZZI["spedizioni"]
assert {r["negozio"] for r in RIGHE} == set(SPED)
KG = sum(PREZZI["petg_al_kg"]) / 2
FILO = round(G_TOT / 1000 * KG, 2)
CAMBIO = float(re.search(r"1 \$ = (0,\d+) €", PCB)[1].replace(",", "."))
CINQUE, DUE = int(re.search(r"\*\*(\d+) \$ in tutto", PCB)[1]), int(re.search(r"Montandone solo 2: (\d+) \$", PCB)[1])
A_TESTA = int(re.search(r"(\d+) € per ogni H-Buddy", PCB)[1])
assert round(CINQUE * CAMBIO) == int(re.search(r"circa (\d+) €: ", PCB)[1])
MERCE = round(sum(r["totale"] for r in RIGHE) + FILO, 2)
SPED_LETTA = round(sum(v[0] for v in SPED.values() if v), 2)
sped = lambda v: "non letta" if v is None else euro(v[0]) if v[0] == v[1] else f"{vir(v[0])}–{euro(v[1])}"
CHE = {"ScrewsAndMore": "Viti", "SoundImports": "Due casse", "Otronic": "Alimentatore", "eComponent": "Cavo piatto", "Futura": "Cavetti delle casse", "RS Italia": "Tasto*", "Rijs Textiles": "Stoffa", "Diconfa": "Schiuma*",
       "Reichelt": "Piedini", "Crazy Cat Hobby": "Colla", "Sir Nastri": "Carta vetrata"}


def spesa():
    r = [[n, CHE[n], euro(sum(x["totale"] for x in RIGHE if x["negozio"] == n)), sped(SPED[n])] for n in CHE]
    r.append(["Filamento", f"{vir(G_TOT, 0)} g, a circa {vir(KG)} € al chilo", euro(FILO), "–"])
    return r + [["Totale", "", euro(MERCE), f"{euro(SPED_LETTA)} più quelle non lette"]]


def conto():
    return [["Tutto tranne le schede, con le spedizioni lette", f"{TOT_SENZA} €"], ["Schede: **due coppie montate**, il minimo sensato", f"{round(DUE * CAMBIO)} €"], ["Totale per il primo H-Buddy", f"circa {PRIMO} €"]]


TOT_SENZA, TOT_MEDIA = round(MERCE + SPED_LETTA), round(MERCE + SPED_LETTA + A_TESTA)
PRIMO = round(TOT_SENZA + round(DUE * CAMBIO), -1)


def acquisti(gruppo):
    return [[f"[{r['nome']}]({r['url']})" + ("" if r["sicuro"] else "*"), r["servono"], r.get("dove", ""), r["negozio"], euro(r["totale"])] for r in RIGHE if r["gruppo"] == gruppo]


def acquisti_viti():
    uso = {"v2x6": "Vanno bene così", "v3x10": "Vanno bene così", "v22x95": "Vite da lamiera, un ripiego: **prima provala** sui pezzi di prova. Per le due da 8 mm lima via 1,5 mm", "supplemento": "Se compri altro e superi 15 € non c'è"}
    return [[f"[{r['nome']}]({r['url']})", r["servono"], uso[r["id"]], euro(r["totale"])] for r in RIGHE if r["gruppo"] == "viti"]


# ---------------------------------------------------------------- stoffa e schiuma
_s = STOFFA["stoffa"]
D_STOFFA, D_FORO, D_MIC = round(2 * _s["raggio_taglio"]), round(2 * _s["raggio_foro"]), round(STOFFA["cerchio_microfoni"])
_c, _m = DISTINTA["stoffa"]
TIRO, ALLUNGA, TAGLIETTO, ROSSA, BLU = (_c[k] for k in ("tiro_percento", "allungamento_minimo_percento", "taglietto_mm", "riga_rossa_mm", "riga_blu_mm"))
assert (D_STOFFA, D_FORO, D_MIC, _c["taglietti"], _c["spessore_mm"], _c["spessore_ammesso_mm"]) == (_c["diametro_mm"], _c["foro_mm"], _m["diametro_mm"], 16, 0.6, [0.45, 0.8])
DOVE = {"Guarnizione microfono": "Davanti a ogni microfono, in fondo al cappuccio", "Schiuma appoggio": "Sui due appoggi alti del fondo", "Rondella di schiuma": "Sulle orecchie delle camere", "Guarnizione cassa": "Tra cassa e camera",
        "Guarnizione condotto": "Sul bordo della cassa, verso il condotto", "Guarnizione griglia": "Sul bordo curvo del condotto, verso la cupola"}
FORMA = {"Guarnizione microfono": "Dischetto {a}, foro Ø {f}", "Schiuma appoggio": "Dischetto {a}", "Rondella di schiuma": "Dischetto {a}, foro Ø {f}", "Guarnizione cassa": "Quadrato {a}, foro Ø {f} e 4 fori per le viti",
         "Guarnizione condotto": "Cornice {a}, vuoto 41 × 41 mm", "Guarnizione griglia": "Cornice curva, oppure una striscia larga 2,5 e lunga {striscia} mm"}
assert set(STOFFA["schiume"]) == set(DOVE)
_n = lambda x: vir(x, 1).removesuffix(",0")


def schiume():
    out = []
    for k, v in sorted(STOFFA["schiume"].items(), key=lambda x: x[1]["spessore"]):
        x, y = v["ingombro"]
        a = f"{_n(x)} × {_n(y)} mm" if "Quadrato" in FORMA[k] or "Cornice {a}" in FORMA[k] else f"Ø {_n(x)}"
        out.append(["☐", FORMA[k].format(a=a, f=_n(max(v["fori"], default=0)), striscia=round(STOFFA["striscia_griglia"])), str(v["pezzi"]), _n(v["spessore"]) + " mm", DOVE[k]])
    return out


# ---------------------------------------------------------------- schede: tabelle di pcb/README.md
_pulisci = lambda r: [[c.replace("\\|", "|") for c in x] for x in r]
ORDINE_SCHEDA = _pulisci(tabella(PCB, "### 2. La scheda")[1])
MONTAGGIO = [r for r in _pulisci(tabella(PCB, "### 3. Il montaggio")[1]) if "Remark" not in r[0]]
NOTE_ORDINE = {k: re.search(rf"\| PCBA Remark, {k} \| `(.*?)` \|", PCB)[1] for k in ("principale", "comandi")}
ANTEPRIMA = [[a, b] for a, b in tabella(PCB, "### 4. L'anteprima")[1]]
PCBWAY = [r for r in _pulisci(tabella(PCB, "## Ordinare da PCBWay")[1]) if r[0] != "Note"]
COSTI = tabella(PCB, "## Quanto costa")[1]
SENZA_CORRENTE = [["☐", *r] for r in tabella(PCB, "**A. Senza corrente.**")[1]]
CON_CORRENTE = [["☐", *r] for r in tabella(PCB, "**B. Con corrente limitata.**")[1]]
RISCHI = tabella(PCB, "## Rischi")[1]
IMPRONTE = re.findall(r"^([0-9a-f]{64})  (.+)$", PCB, re.M)
assert len(IMPRONTE) == 2 and len(ANTEPRIMA) > 10 and len(COSTI) == 6 and "assert" not in PCB

# ---------------------------------------------------------------- scatti, stampo
SCATTI = [[a[0].upper() + a[1:], b.replace(".", ","), c.replace(".", ","), d.replace(".", ",")] for a, b, c, d, _ in tabella(PROGETTO, "## Scatti e ganci")[1]]
STAMPO = [[f"`{r[0]}`" if "," not in r[0] else f"`{r[0].replace('camera, guscio ', 'camera_')}`", r[6]] for r in _pz]
SOTTOSQUADRI = [[a[0].upper() + a[1:], b.replace(".", ","), (d[0].upper() + d[1:]).replace("0.05", "0,05") if d != "-" else "Niente"] for a, b, _, d in tabella(PROGETTO, "## Stampo\n")[1]]
GIUNTI = [[a[0].upper() + a[1:], b.replace("2.2", "2,2"), re.sub(r" \(\*\*cambiato\*\*\)", "", c)] for a, b, c in tabella(PROGETTO, "## Giunti")[1]]

# ---------------------------------------------------------------- nomi e numeri usati nel testo
_ha = json.loads(leggi("documenti/manuale/integrazione.json"))
LUCE_MAX = int(re.search(r"SCHEDA_LUCE_MASSIMA = (\d+)", leggi("firmware/schede/s31_smd/scheda.h"))[1])
NUMERI = dict(n_viti=N_VITI, n_piatti=len(PIATTI), ore_tot=ore(MIN_TOT), g_tot=vir(G_TOT, 0), ore_prove=ore(PIATTI[1]["minuti"]), g_prove=vir(PIATTI[1]["grammi"], 0), d_stoffa=D_STOFFA, d_foro=D_FORO, d_mic=D_MIC, tiro=TIRO, allunga=ALLUNGA, taglietto=TAGLIETTO, rossa=ROSSA, blu=BLU, rifila=_m["rifilare_a_mm"],
              merce=euro(MERCE), tot_senza=TOT_SENZA, tot_media=TOT_MEDIA, primo=PRIMO, a_testa=A_TESTA, cinque=CINQUE, cinque_e=round(CINQUE * CAMBIO), due=DUE, due_e=round(DUE * CAMBIO), bobine=PREZZI["bobine_nuove"], letti=PREZZI["letti_il"], luce_max=LUCE_MAX,
              ha_nome=_ha["nome"], ha_abbina=_ha["abbina"], ha_permessi=_ha["permessi"])


def spezza(t, n=82):
    """Una frase lunga su più righe per un riquadro di codice."""
    righe = [""]
    for x in t.split():
        if len(righe[-1]) + len(x) >= n:
            righe.append("")
        righe[-1] = f"{righe[-1]} {x}".strip()
    return righe
