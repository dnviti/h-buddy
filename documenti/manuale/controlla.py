#!/usr/bin/env python3
"""Confronta il DOCX e il PDF con le fonti, senza passare dal codice che li ha scritti. Esce con errore se qualcosa non torna.

Uso: python3 controlla.py [--link]     con --link prova anche gli indirizzi web
"""
import hashlib
import json
import pathlib
import re
import subprocess
import sys
import zipfile
from collections import Counter
from xml.etree import ElementTree as ET

sys.dont_write_bytecode = True
QUI = pathlib.Path(__file__).resolve().parent
R = QUI.parent.parent
DOCX, PDF = QUI.parent / "Manuale-H-Buddy.docx", QUI.parent / "Manuale-H-Buddy.pdf"
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
RID = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
z = zipfile.ZipFile(DOCX)
assert z.testzip() is None
doc = ET.fromstring(z.read("word/document.xml"))
rel = {r.get("Id"): r.get("Target") for r in ET.fromstring(z.read("word/_rels/document.xml.rels"))}
testo = lambda e: "".join(t.text or "" for t in e.iter(W + "t")).replace("\u00a0", " ")
corpo = doc.find(W + "body")
tabelle, ultimo = {}, ""
for e in corpo:
    if e.tag == W + "p" and testo(e).strip():
        ultimo = testo(e)
    elif e.tag == W + "tbl":
        tabelle.setdefault(ultimo, [[testo(c) for c in r.findall(W + "tc")] for r in e.findall(W + "tr")])
tutto = testo(corpo)
passi = [testo(p) for p in corpo.iter(W + "p") if p.find(f"{W}pPr/{W}numPr") is not None]
guai = []


def ok(cond, che):
    if not cond:
        guai.append(che)


def tab(parola):
    trovate = [v for k, v in tabelle.items() if re.match(r"Tabella \d+\. " + parola, k)]
    assert len(trovate) == 1, (parola, len(trovate))
    return trovate[0]


leggi = lambda f: (R / f).read_text(encoding="utf-8")
progetto, verifica, pcb, fw, proto = (leggi(f) for f in ("scatola/progetto.md", "scatola/verifica_schede.md", "pcb/README.md", "firmware/README.md", "prototipo/README.md"))
scatola = leggi("scatola/README.md")
distinta, tempi, prezzi = (json.loads(leggi(f)) for f in ("scatola/distinta.json", "scatola/stampa/tempi_piatti.json", "documenti/manuale/prezzi.json"))
num = lambda s: float(re.search(r"\d+(?:,\d+)?", s)[0].replace(",", "."))
minuti = lambda s: sum(int(n) * k for n, k in zip([*re.findall(r"(\d+) h", s), *re.findall(r"(\d+) min", s)], [60, 1] if " h" in s else [1]))
piano = lambda s: re.sub(r"\[([^\]]+)\]\(\S+?\)|[*`]", lambda m: m[1] or "", s).strip()

# 1. piatti: tempi, grammi e pezzi contro tempi_piatti.json, distinta.json e il file 3MF
righe = tab("Piatti, tempi")[1:]
ok(tempi["piatti"] == distinta["stampa"]["piatti"], "tempi_piatti.json e distinta.json")
ok(len(righe) == len(tempi["piatti"]) + 1, "numero dei piatti")
for r, p in zip(righe, tempi["piatti"]):
    ok(r[0] == str(p["numero"]) and minuti(r[4]) == p["minuti"] and int(r[5]) == round(p["grammi"]), f"piatto {p['numero']}: {r}")
    if p["numero"] > 1:
        c = Counter({x.split(" × ")[-1]: int(x.split(" × ")[0]) if " × " in x else 1 for x in r[2].split(", ")})
        ok(c == Counter(p["pezzi"]), f"pezzi del piatto {p['numero']}")
ok(minuti(righe[-1][4]) == distinta["stampa"]["minuti_totali"] and int(righe[-1][5]) == round(distinta["stampa"]["grammi_totali"]), "totale dei piatti")
cfg = zipfile.ZipFile(R / "scatola/stampa/h-buddy_piatti.3mf").read("Metadata/model_settings.config").decode()
nel3mf = Counter(re.sub(r" \d+ di \d+$", "", re.search(r'key="name" value="([^"]+)"', o)[1]) for o in re.findall(r"<object .*?</object>", cfg, re.S))
ok(nel3mf == sum((Counter(p["pezzi"]) for p in tempi["piatti"]), Counter()), "pezzi nel 3MF")
prove = set(re.findall(r"prova_\w+|cappuccio_x1", " ".join(r[1] for r in tab("Quali pezzi vanno insieme")[1:])))
ok(prove == {p["nome"] for p in distinta["prove"]}, f"pezzi di prova {prove}")
# 2. pezzi: quantita', pieno, supporti, piatto
attesi = {}
for p in distinta["pezzi"]:
    n = re.sub(r"_(sinistra|destra)$", "", p["nome"])
    q, *_ = attesi.get(n, (0,))
    attesi[n] = (q + p["quantita"], p["pieno_percento"], p["supporti"] != "no", p["piatto"])
visti = {r[0]: (sum(map(int, r[1].split(" + "))), int(r[4][:-1]), r[3] != "No", int(r[5])) for r in tab("Pezzi da stampare")[1:]}
ok(visti == attesi, f"pezzi: {[(k, visti.get(k), attesi.get(k)) for k in {*visti, *attesi} if visti.get(k) != attesi.get(k)]}")
ok(sum(num(r[2]) for r in tab("Filamento per colore")[1:-1]) == num(tab("Filamento per colore")[-1][2]) == round(distinta["stampa"]["grammi_totali"]), "filamento per colore")
# 3. viti: giunto per giunto, e quelle usate nei passi
v = tab("Dove vanno le viti")[1:]
pulita = lambda s: s.replace(".", ",").replace(" mm", "")
ok([(a, b, int(n)) for a, b, n, _ in v[:-1]] == [(g["giunto"].replace(" su ", " → "), pulita(g["vite"]), g["quantita"]) for g in distinta["viti"]["gruppi"]], "viti per giunto")
ok(int(v[-1][2]) == distinta["viti"]["totale"] and f"In tutto {v[-1][2]} viti autofilettanti" in progetto, "totale delle viti")
da, a = (next(i for i, p in enumerate(passi) if p.startswith(x)) for x in ("Appoggia il disco a faccia in giù", "Capovolgi il disco finito"))
usate = Counter()
for p in passi[da:a]:
    if (m := re.search(r"(\d+|una) vit[ei] da (\d(?:,\d)? × \d+)", p)) and not p.startswith("Hai usato"):
        usate[m[2]] += (1 if m[1] == "una" else int(m[1])) * (2 if m[2] in ("3 × 10", "2,2 × 8") else 1)        # si ripetono per le due camere
ok(usate == Counter({pulita(k): n for k, n in distinta["viti"]["per_misura"].items()}), f"viti nei passi {dict(usate)}")
# 4. stoffa e schiuma
c, mic = distinta["stoffa"]
for x in (f"da {c['diametro_mm']} mm", f"da {c['foro_mm']} mm", f"{c['taglietti']} taglietti da {c['taglietto_mm']} mm", f"{mic['quantita']} cerchi da {mic['diametro_mm']} mm", f"almeno del {c['allungamento_minimo_percento']}%", f"tirata di circa il {c['tiro_percento']}%"):
    ok(x in tutto, "stoffa: " + x)
ok(Counter((int(r[2]), num(r[3])) for r in tab("Pezzi di schiuma")[1:]) == Counter((s["quantita"], s["spessore_mm"]) for s in distinta["schiume"]), "schiume")
ok("feltro" not in tutto.lower(), "il feltro non va comprato")
ok([x.split(",")[0].split(" a ")[0].split(" sul ")[0].split(" sulla ")[0] for x in distinta["ordine_di_montaggio"]][5:7] == ["due camere", "disco"], "ordine di montaggio cambiato nella distinta")
ordine = [tutto.index(x) for x in ("9.1 Il disco dei comandi", "9.2 Le casse nelle camere", "9.4 La stoffa in alto", "9.5 I due condotti", "9.6 La stoffa in basso", "9.7 Le due camere", "9.8 Prova tutto", "9.9 Chiudi il disco", "9.10 La base", "9.11 La scheda principale", "9.12 Chiudi il fondo")]
ok(ordine == sorted(ordine), "ordine del montaggio")
# 5. soldi
eur = lambda s: float(re.search(r"\d+,\d\d(?= €)|\d+(?= €)", s)[0].replace(",", "."))
s = tab("Tutto tranne le schede")[1:]
acq = tab("Dove comprarle")[1:] + tab("Elettronica da comprare")[1:] + tab("Materiali da comprare")[1:]
filo = next(eur(r[2]) for r in s if r[0] == "Filamento")
ok(abs(sum(eur(r[-1]) for r in acq) + filo - eur(s[-1][2])) < .006 and abs(sum(eur(r[2]) for r in s[:-1]) - eur(s[-1][2])) < .006, "somma dei pezzi")
ok(prezzi["petg_al_kg"][0] <= filo / distinta["stampa"]["grammi_totali"] * 1000 <= prezzi["petg_al_kg"][1], "prezzo del filamento")
lette = sum(v_[0] for v_ in prezzi["spedizioni"].values() if v_)
ok(abs(lette - eur(s[-1][3])) < .006 and sum(r[3] == "non letta" for r in s) == sum(v_ is None for v_ in prezzi["spedizioni"].values()), "spedizioni")
cambio, cinque, due = num(re.search(r"1 \$ = [\d,]+", pcb)[0].split("=")[1]), int(re.search(r"\*\*(\d+) \$ in tutto", pcb)[1]), int(re.search(r"Montandone solo 2: (\d+)", pcb)[1])
conto = tab("Il conto del primo")[1:]
ok(round(due * cambio) == eur(conto[1][1]) and round(eur(s[-1][2]) + lette) == eur(conto[0][1]) and abs(eur(conto[2][1]) - eur(conto[0][1]) - eur(conto[1][1])) <= 5, f"conto {conto}")
ok(f"circa {cinque} $, cioè {round(cinque * cambio)} €" in tutto and f"{due} $, cioè {round(due * cambio)} €" in tutto, "prezzo delle schede")
link = {}
for h in doc.iter(W + "hyperlink"):
    if i := h.get(RID + "id"):
        link.setdefault(testo(h), rel[i])
for r in prezzi["righe"]:
    ok(link.get(r["nome"]) == r["url"], f"link {r['nome']}")
    ok(r["sicuro"] or any(x[0] == r["nome"] + "*" for x in acq), f"asterisco mancante: {r['nome']}")
# 6. schede: tutte le tabelle riprese da pcb/README.md, le frasi da copiare e i file veri
dal_readme = {tuple(piano(x) for x in m.strip()[1:-1].split("|")) for m in pcb.splitlines() if m.startswith("|")}
n_schede = 0
for t in ("Campi dell'ordine", "Campi del montaggio", "Dove deve stare", "Montaggio da PCBWay", "Stima per 5 coppie", "Prima prova: nessun corto", "Seconda prova: tensioni"):
    for r in tab(t)[1:]:
        r = tuple(x for x in r if x != "☐")
        n_schede += 1
        ok(r in dal_readme, f"{t}: {r}")
unito = " ".join(testo(p) for p in corpo.iter(W + "p"))
for k in ("principale", "comandi"):
    ok(re.search(rf"PCBA Remark, {k} \| `(.*?)`", pcb)[1] in unito, f"frase da copiare, {k}")
    vero = hashlib.sha256((R / f"pcb/produzione/{k}/gerber.zip").read_bytes()).hexdigest()
    ok(vero in unito and vero in pcb, f"impronta di {k}/gerber.zip")
# 7. numeri di scatola e controllo delle schede
for x, f in (("circa 52 °C", progetto), ("circa 63 °C", progetto), ("37 mm", progetto), ("alti 6 mm", progetto), ("alti 19 mm", progetto), ("0,2–0,3 mm", verifica), ("45–50 gradi", verifica), ("circa 15 gradi", verifica), ("14,6 × 9,0 mm", verifica), ("13,8 × 8,2 mm", verifica),
             ("12,4 × 7,0", verifica), ("1,2 mm più bassi", verifica), ("61 g e 2 h 16", scatola), ("6,9 mm", scatola), ("9,1", scatola), ("0,8 mm", verifica), ("0,85 A", proto), ("76 dB", proto), ("175 €", proto), ("/dev/ttyACM0", pcb), ("11,9", verifica), ("54,4", verifica)):
    ok(x in tutto and x in f, f"numero {x}")
ok("14,5 mm" in tutto and "14,5 ne lasciano" in verifica, "altezza della spina piatta")
for r in tab("Scatti e ganci")[1:]:
    ok(re.search(rf"^\| {re.escape(r[0])} \| .*? \| {re.escape(r[2]).replace(',', '[.,]')} \| {re.escape(r[3]).replace(',', '[.,]')} \|", progetto, re.M | re.I), f"margini {r}")
# 8. che cosa puo' fare: solo stati ammessi, e i divieti restano divieti
stati = {"Fa", "Previsto, da provare", "Previsto più avanti", "Solo con hardware diverso", "Non lo farà"}
cap = [r for t in ("Voce e microfoni", "Comandi di casa", "Privacy, rete e impostazioni", "Musica e suono") for r in tab(t)[1:]]
ok(all(r[1] in stati and len(r[2]) > 5 for r in cap) and len(cap) == 40, f"capacita' {len(cap)}")
stato = {r[0]: r for r in cap}
for x in ("Quello che non hai abilitato", "Protezioni interne degli impianti", "Funzionare da fuori casa", "Fermarlo parlando e basta", "Togliere dai microfoni il suono di una cassa Bluetooth", "Stereo dalle sue casse"):
    ok(stato[x][1] == "Non lo farà", x)
ok(stato["Riconoscere chi parla"][1] == "Previsto più avanti", "riconoscere chi parla")
for x in ("Porta di casa e serrature", "Cancello, garage, tapparelle e allarme", "Scene e script", "Telecamere", "Archivio di casa", "Dati riservati ad alta voce", "Cercare su internet"):
    ok(stato[x][1] == "Previsto, da provare" and not re.search(r"\bmai\b", stato[x][2], re.I), x)
ok(not any(r[1] == "Fa" for r in cap), "una voce e' «Fa» senza prova")
integrazione = json.loads(leggi("documenti/manuale/integrazione.json"))
ok([r[0] for r in tab("Interruttori di ogni H-Buddy")[1:]] == integrazione["interruttori"], "i sei interruttori")
ok(all(x in tutto for x in (integrazione["abbina"], integrazione["permessi"])), "voci del menu di Home Assistant")
for x in ("assistente: mai", "assistente: con conferma", "assistente: senza conferma", "aa:bb:cc:dd:ee:ff", "a portata di voce", "Il muto vince sempre", "non uno stacco elettrico", "stacca il cavo USB-C"):
    ok(x in tutto, x)
# 9. programma: comandi, luci, file
for x in ("./alto prepara", "./alto compila s31_smd", "http://192.168.4.1", "h-buddy-s31_smd.bin"):
    ok(x in fw and x in tutto, f"programma {x}")
ok("./alto carica s31_smd banco" in tutto and "./alto carica s31_smd" in pcb and "$scheda-$voce" in leggi("firmware/alto") and "build/s31_smd-vera/" in tutto, "carica")
for r in tab("Comandi di prova")[1:]:
    ok(f"`{r[1].split(',')[0].split()[0]}" in fw, f"comando di prova {r[1]}")
luci = {re.sub(r"\W+", " ", r[0].lower()).strip() for r in tab("Che cosa dice la luce")[1:]}
for x in ("blu che respira", "arancio lento", "spenta", "rosso tenue fisso", "rosso che lampeggia", "rosso forte", "bianco veloce"):
    ok(x in luci and f"| {x} |" in fw, f"luce {x}")
ok(f"SCHEDA_LUCE_MASSIMA = {int(num(re.search(r'ferma già al ([0-9]+)%', tutto)[1]))};" in leggi("firmware/schede/s31_smd/scheda.h"), "limite della luce")
nomi = leggi("documenti/protocollo.md").split("## 9.")[1]
for x in ("H-Buddy-XXXX", "h-buddy-xxxx.local"):
    ok(x in nomi and x in tutto, f"nome {x}")
# 10. parole della versione vecchia
for x in (r"\binsert[oi]\b", r"\bottone\b", r"\bmillefori\b", r"\bcoperchi\w*", r"\bpont\w+ comandi", r"\bstaff[ae]\b", r"CoreBoard", r"HW-394", r"M[23] ?[×x*] ?\d", r"\bdistanzial\w+", r"MTS-203", r"\bleva laterale", r"«Altoparlante»", r"altro Claude",
          r"\bdocs/", r"\bcad/", r"prototipo-breadboard", r"/tmp", r"esphome", r"IM72D128", r"componenti\.json", r"parametri\.py", r"\{\w+:\w+\}|@@|\*\*"):
    ok(not (m := re.search(x, tutto, re.I)), f"parola vecchia o segno rimasto: {m and tutto[max(0, m.start() - 30):m.end() + 20]!r}")
# 11. file nominati nel testo: devono esistere
mono = {testo(x).strip() for x in corpo.iter(W + "r") if (f := x.find(f"{W}rPr/{W}rFonts")) is not None and "Code" in f.get(W + "ascii", "")}
file = {m[1] for x in mono if (m := re.fullmatch(r"(?:h-buddy/)?((?:scatola|pcb|prototipo|firmware|documenti)/[\w./-]*)", x))} - {"firmware/build/s31_smd-vera/h-buddy-s31_smd.bin"}
for f in file:
    ok((R / f).exists(), f"file inesistente {f}")
ok(len(file) > 8, f"file nominati {file}")
# 12. rimandi, figure, scala 1:1
segni = {b.get(W + "name") for b in doc.iter(W + "bookmarkStart")}
rimandi = [h.get(W + "anchor") for h in doc.iter(W + "hyperlink") if h.get(W + "anchor")]
ok(all(a_ in segni for a_ in rimandi) and len(rimandi) > 60, "rimandi interni")
usate_img = {rel[b.get(RID + "embed")] for b in doc.iter(A + "blip")}
ok(usate_img == {"media/" + n.split("/")[-1] for n in z.namelist() if n.startswith("word/media/")}, "immagini non usate nel DOCX")
ok(all(f'"{p.stem}"' in leggi("documenti/manuale/contenuto.py") for p in (QUI / "img").iterdir()), "immagini non usate in img/")
for p in corpo.iter("{http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing}inline"):
    if "1:1" in p.find("{http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing}docPr").get("descr"):
        larga = int(p.find("{http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing}extent").get("cx")) / 36000
        px = int.from_bytes(z.read("word/" + rel[next(p.iter(A + "blip")).get(RID + "embed")])[16:20], "big")
        ok(abs(larga - px / 300 * 25.4) < .1, f"scala del cartamodello: {larga}")
# 13. PDF: revisione, pagine, indice, caratteri
pagine = subprocess.run(["pdftotext", "-layout", str(PDF), "-"], capture_output=True, text=True, check=True).stdout.replace("\u00a0", " ").split("\f")[:-1]
rev = set(re.findall(r"Revisione (\d+)", "\n".join(pagine)))
ok(len(rev) == 1 and all(f"Revisione {min(rev)} · " in p for p in pagine), f"revisione non su tutte le pagine {rev}")
figure = {int(x.split()[0]) for x in subprocess.run(["pdfimages", "-list", str(PDF)], capture_output=True, text=True, check=True).stdout.splitlines()[2:]}
corte = [i + 1 for i, p in enumerate(pagine) if len(p.split()) <= 30 and i + 1 not in figure]
ok(not corte, f"pagine quasi vuote {corte}")
for i, p in enumerate(pagine):
    r = [x.strip() for x in p.splitlines() if x.strip() and not re.match(r"\s*Pagina \d+ di", x)]
    ok(i < 3 or not re.match(r"\d+(\.\d+)? {1,3}[A-ZÈ]|Tabella \d+\. ", r[-1]), f"titolo solo a fondo pagina {i + 1}: {r[-1]}")
indice = re.findall(r"^\s*(\d+(?:\.\d+)?)\s+(\S.*?)\s*\.{3,}\s*(\d+)\s*$", "\n".join(pagine[1:3]), re.M)
ok(len(indice) > 60, f"indice corto {len(indice)}")
for n, t, p in indice:
    ok(re.search(rf"(?m)^ *{re.escape(n)} +{re.escape(t.split()[0])}", pagine[int(p) - 1]), f"indice: {n} {t} non e' a pagina {p}")
font = subprocess.run(["pdffonts", str(PDF)], capture_output=True, text=True, check=True).stdout.splitlines()[2:]
ok(font and all(re.search(r"\s(yes|no)\s+(yes|no)\s+(yes|no)\s+\d+\s+\d+$", f)[1] == "yes" for f in font), "font non incorporati")
if "--link" in sys.argv:
    for u in sorted(set(link.values())):
        r = subprocess.run(["curl", "-sSL", "-o", "/dev/null", "-m", "25", "-A", "Mozilla/5.0 (X11; Linux x86_64) Firefox/140.0", "-w", "%{http_code}", u], capture_output=True, text=True)
        print(r.stdout or r.stderr.strip(), u)
print(f"{len(tempi['piatti'])} piatti, {len(visti)} pezzi, {sum(usate.values())} viti nei passi, {len(prezzi['righe'])} prezzi, {n_schede} righe dalle schede, {len(file)} file citati, {len(rimandi)} rimandi, {len(link)} link, {len(indice)} voci d'indice, {len(pagine)} pagine, {len(font)} font")
print("\n".join("ERRORE " + g for g in guai) or "tutto torna")
sys.exit(bool(guai))
