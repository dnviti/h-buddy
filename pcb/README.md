# H-Buddy: le schede SMD

**H-Buddy** è l'altoparlante di casa. Questa è la versione professionale del circuito: due schede già montate da una fabbrica, al posto della CoreBoard, dei moduli e dei fili del [prototipo da banco](../prototipo/README.md).

**Stato al 30/12/2026: progettate e verificate al computer. Mai costruite, mai provate.** Nessun ordine è stato fatto.

Principale **v1.1** e comandi **v1.0**: tutte e due approvate il 30/12/2026 da un secondo agente AI, che non le aveva disegnate. **Nessun tecnico le ha controllate.**

| Scheda principale, 65 × 55 mm | Scheda comandi, Ø 79 mm (vista da sotto) |
|---|---|
| ![](disegni/principale_3d.png) | ![](disegni/comandi_3d.png) |

- **Principale:** ESP32-S31, alimentazione, due amplificatori, connettori. Ha contorno, fori, USB-C e antenna **negli stessi punti della CoreBoard**: entra al suo posto.
- **Comandi:** quattro microfoni, dodici luci, tasto. Sostituisce i moduli dei microfoni, la luce e il tasto del prototipo.
- **Le unisce** un cavo piatto comune a 10 poli.
- **Stessi GPIO** del prototipo.

## Che cosa cambia rispetto ai moduli

| Cosa | Moduli | SMD | Perché |
|---|---|---|---|
| Modulo ESP32 | WROOM-3 sulla CoreBoard | **WROOM-1-N16R16V** | Stesso chip e stessa memoria, ma [DigiKey ne aveva 2.461](https://nexteverything.io/guides/esp32-s31-vs-esp32-s3-price-availability) il 28/12; il WROOM-3 era a zero |
| Microfoni | IM72D128 | **IM73D122** | Stessa impronta, stessi piedini. Segnale 10 dB più forte e 1 dB di rumore in meno. Regge 122 dB: ne arrivano circa 100. [«Active and preferred»](https://www.infineon.com/part/IM73D122) |
| Canale destro | 300 kΩ | **220 kΩ** | Sul chip nudo 300 kΩ dà 0,83 V, proprio sulla soglia. Con 220 kΩ sono 1,03 V. Sul modulo c'è già un'altra resistenza: lì resta 300 |
| Luce | 1 | 12 in anello | Con un traslatore a 5 V, come chiede la scheda tecnica |
| Alimentazione dei microfoni | 3,3 V comune | regolatore dedicato | Toglie i disturbi di Wi-Fi e luci |
| Ingresso USB | niente | limite a 1,6–1,8 A, blocco del ritorno, protezione dalle scariche | |

**Non c'è un interruttore dei microfoni**, come nel prototipo: il muto lo fa il firmware (tasto tenuto 3 secondi, pagina web, Home Assistant). Per spegnere davvero si stacca il cavo.

## Ordinare da JLCPCB

Sono **due ordini**, uno per scheda. I file stanno in `produzione/principale/` e `produzione/comandi/`.

File approvati dalla revisione del 30/12/2026. Controllali con `sha256sum produzione/*/gerber.zip`: se un numero è diverso, i file sono stati rifatti e vanno rivisti prima di ordinare.

```text
3031429ff1f2c35409d8c75c864a6a79efc8a3d2e5513087e7307880a993746d  principale v1.1
99a4a01c3c5280ea23905cb3c49282db77dc085658e4f4b14b060e97a133a79a  comandi v1.0
```

### 1. Prima il modulo ESP32-S31

JLCPCB lo ha in elenco (C55371224) ma con **zero pezzi**. Due strade:

1. **Global Sourcing (consigliata).** *Parts Manager → Order Parts → Global Sourcing Parts*, cerca `ESP32-S31-WROOM-1-N16R16V`, prendine uno più delle schede da montare. JLCPCB lo compra da un distributore: [9–15 giorni lavorativi](https://jlcpcb.com/features/global-sourcing-parts). Si ordina la scheda solo quando è arrivato.
2. **Lo compri tu e lo spedisci** (*Consigned Parts*). Dogana e IVA cinese li gestiscono loro, ma per pochi pezzi non conviene.

### 2. La scheda

Carica `gerber.zip` e controlla questi campi. Quelli non citati restano come sono.

| Campo | Principale | Comandi |
|---|---|---|
| Layers | **4** | 2 |
| Dimensions | 65 × 55 mm | 79 × 79 mm |
| PCB Qty | 5 | 5 |
| PCB Thickness | 1.6 | 1.6 |
| PCB Color | Green | Green |
| Surface Finish | **ENIG** | **ENIG** |
| Outer / Inner Copper | 1 oz / 0.5 oz | 1 oz |
| Specify Stackup | **JLC04161H-7628** | – |
| Impedance Control | No | – |
| Via Covering | Tented | Tented |
| Min via hole | 0.3 mm | 0.3 mm |
| Mark on PCB | Remove Mark | Remove Mark |

### 3. Il montaggio

| Campo | Valore |
|---|---|
| PCB Assembly | acceso |
| PCBA Type | **Standard** (modulo, luci e connettore piatto non sono ammessi in Economic) |
| Assembly Side | **Top Side** per tutte e due |
| PCBA Qty | 5, oppure 2 per provare |
| Edge Rails / Fiducials | Added by JLCPCB |
| Confirm Parts Placement | **Yes** |
| BOM File · CPL File | `bom_jlcpcb.csv` · `cpl_jlcpcb.csv` |
| PCBA Remark, principale | `The ESP32 module antenna overhangs the LEFT edge by 6 mm and the USB-C overhangs the BOTTOM edge by 1 mm. Please keep the rails clear of both. U1: pin 1 is at the BOTTOM LEFT, antenna outside the LEFT edge. Please confirm U1 orientation and position in writing before assembly.` |
| PCBA Remark, comandi | `MK1-MK4 are bottom-port MEMS microphones: no board wash, no vacuum or cleaning on the port holes. LED1-LED12 are reverse-mount: the lens goes DOWN into the slot.` |

### 4. L'anteprima dei pezzi: da guardare prima di pagare

Le rotazioni vengono dal confronto con le impronte del catalogo JLCPCB, piazzola per piazzola ([i dati non sono compresi](#le-impronte-di-jlcpcb)). **Fa eccezione U1, il modulo:** JLCPCB non ne pubblica l'impronta, quindi non è verificato. Può apparire girato, o spostato di circa 3,8 mm. L'anteprima resta l'ultima verifica. Scheda principale con la USB in basso, comandi con il connettore in alto.

| Pezzi | Dove deve stare il piedino 1 (o il segno) |
|---|---|
| **Principale** | |
| U1 modulo | antenna a **sinistra**, piedino 1 in basso a sinistra |
| U2, U3, U4, U5, U6 | in alto a sinistra |
| D1, LED1 | riga del catodo a sinistra |
| C3 | **+ a sinistra**; la banda nera sul barattolo a destra |
| J1 · J2 | bocca verso il basso · tacca verso il basso |
| J4, J5 | bocca a destra, piedino 1 in basso |
| **Comandi** | |
| MK1 · MK2 · MK3 · MK4 | foro del suono verso il bordo della scheda |
| U1 · U2 | in basso a sinistra · in alto a destra |
| J1 | tacca verso il centro della scheda |
| LED1–LED12 | piedino con lo **spigolo tagliato** (massa) sul triangolino; LED1 in alto a sinistra |

Se un pezzo è girato: *Rotate* nell'anteprima, finché il punto del piedino 1 coincide.

### 5. Le sponde

La principale misura 65 × 55 mm e il montaggio Standard chiede [almeno 70 × 70](https://jlcpcb.com/capabilities/pcb-assembly-capabilities). JLCPCB aggiunge due sponde da 5 mm, e **le schede arrivano con le sponde attaccate**.

- Più semplice: chiedi di toglierle nelle note (`Please remove the edge rails before shipping`). Può costare qualcosa in più.
- Se le togli tu: tieni la scheda vicino al taglio, piega la sponda **verso il basso**, poco per volta. Non fare leva sull'antenna né sulla USB-C. Lima i residui a filo del bordo.

### 6. Il tasto

Sta sull'altra faccia della scheda comandi, quindi **non è nel file di JLCPCB**. Comprane uno per scheda: [Omron B3F-4000](https://jlcpcb.com/partdetail/C87494), 12 × 12, **alto 4,3 mm**. Non prenderne uno più alto: resta premuto contro il cappuccio.
Si infila dalla faccia con scritto «DIETRO» e si salda in 4 punti dall'altra.

## Ordinare da PCBWay

Fanno tutto loro, tasto compreso: per il modulo è la strada più semplice. *PCB Instant Quote* con gli stessi valori della tabella, poi *Assembly Service*:

| Campo | Valore |
|---|---|
| Turnkey or Kitted | Turnkey |
| Board type | Single pieces |
| Assembly Side(s) | Top per la principale, **Both** per i comandi |
| Contains sensitive components | Yes, microfoni MEMS |
| BOM · Centroid | `bom_pcbway.csv` · `cpl_pcbway.csv` |
| Note | le due frasi qui sopra, più `SW1 is through-hole on the bottom side` |

`cpl_pcbway.csv` ha le rotazioni di KiCad, `cpl_jlcpcb.csv` quelle di JLCPCB: **non scambiarli**.

## Quanto costa

Stima per 5 coppie di schede da JLCPCB, dollari, 30/12/2026. `python3 costi.py` la rifà.

| Voce | Principale | Comandi |
|---|---|---|
| 5 schede nude, ENIG | 25 $ | 19 $ |
| Avvio e stampino, montaggio Standard | 34 $ | 34 $ |
| Caricamento, 1,53 $ per tipo di pezzo | 44 $ | 15 $ |
| Saldature | 2 $ | 1 $ |
| Componenti | 66 $ | 59 $ |
| **Totale** | **172 $** | **128 $** |

**300 $ in tutto, circa 281 €: 56 € per ogni H-Buddy.** Montandone solo 2: 223 $.

Cambio del 29/12: 1 $ = 0,938 €. Fuori dalla stima: spedizione, IVA, dogana, sponde, eventuale controllo a raggi X e sovrapprezzo del Global Sourcing. **Fa fede il preventivo sul sito.**

Fonti: [tariffe di montaggio JLCPCB](https://jlcpcb.com/help/article/pcb-assembly-price); prezzi dei pezzi letti su jlcpcb.com; schede nude da [un preventivo per 72 × 56 mm](https://github.com/johnf/esphome-beehive/issues/62); modulo a 8,43 $ da DigiKey.
PCBWay pubblicizza [29 $ di montaggio](https://www.pcbway.com/blog/PCB_Assembly/How_to_Get_29_PCB_Assembly_and_Meet_the_Requirements_e334dbde.html) per ordine, pezzi e schede a parte, con limiti mensili.

**Da comprare a parte, per ogni H-Buddy**

| Pezzo | Nota |
|---|---|
| Cavo piatto 2×5, passo 2,54, femmina-femmina, 15–20 cm | Quello comune dei programmatori AVR. Senza fermo in plastica sopra; spina innestata alta al massimo 14,5 mm dalla scheda |
| 2 cavetti JST-PH a 2 poli, passo 2,0 | Per le casse. **Guarda i numeri, non i colori** |
| 2 casse Dayton DMA45-8, alimentatore USB-C 5 V 3 A | Le stesse del prototipo |

## Collegamenti

| Connettore | Piedini |
|---|---|
| J4 cassa sinistra, J5 cassa destra | 1 = +, 2 = − (di chi ascolta davanti). Nessuno dei due va a massa |
| J2, cavo piatto | Entra in un verso solo |
| J6, servizio | GND, TX, RX, EN, BOOT, 3V3. A 3,3 V: **mai 5 V** |

- **Non collegare il 3V3 di un adattatore a J6** con la USB inserita. Senza USB, da lì la corrente risale anche sui 5 V: per il registro bastano GND, TX e RX.
- **Tieni il cavo piatto lontano dall'antenna**, sul lato opposto della scheda.

## Primo collaudo, a scheda nuda

Niente cavo piatto e casse. Servono un tester e, meglio, un alimentatore da banco. Al primo valore fuori tabella ci si ferma.

**A. Senza corrente.** Tester in ohm, puntale nero su `GND`.

| Punto | Giusto | Sbagliato |
|---|---|---|
| `USB` | oltre 1 kΩ | sotto 100 Ω |
| `5V` | sale e supera 1 kΩ (il condensatore si carica) | fermo sotto 100 Ω |
| `3V3` | oltre 500 Ω | sotto 50 Ω |
| J4 e J5, ogni piedino | non in corto | sotto 10 Ω |

Le soglie sono stime prudenti, non misure: annota i valori della prima scheda buona e usali per le altre.

**B. Con corrente limitata.** 5,0 V, limite **0,2 A**, + su `USB` e − su `GND`.

| Punto | Atteso |
|---|---|
| Corrente | sotto 0,15 A; se va a 0,2 A e la tensione cade, spegni |
| `5V` | 4,9–5,0 V |
| `3V3` | **3,23–3,43 V**. Oltre 3,6 V spegni subito: rovina il modulo |
| LED1 | acceso, debole |
| R23 · R24, dal lato verso l'amplificatore | circa 3,0 V · **0,97–1,09 V** |

**C. Il resto, un pezzo per volta.** Limite a 1 A.

1. Cavo dal computer: deve apparire `/dev/ttyACM0`.
2. Scheda comandi: `3V3` della scheda comandi tra 3,2 e 3,4 V. Solo dopo carica il firmware.
3. **Microfoni.** Spento, cavo piatto inserito: tra `A` della principale e `A` dei comandi il tester segna circa 47 Ω. Lo stesso tra `B` e `B`.
4. Casse per ultime, a volume basso.
5. Un'ora a volume medio: U4, L1 e il modulo devono restare toccabili.

## Caricare il firmware

Dalla sola USB-C, senza adattatori: il chip ha il suo programmatore interno.

```bash
cd ../firmware
./alto carica s31_smd          # firmware normale
./alto carica s31_smd banco    # con i comandi di prova da terminale
```

Se la porta non appare o la scheda è vergine: tieni premuto `BOOT`, premi e lascia `RESET`, lascia `BOOT`.

`s31_smd` è la versione per queste schede: stessi piedini, 12 luci al massimo al 30%, microfoni a −26 dBFS. GPIO45 resta sempre ingresso, perché è unito a GPIO48. **Per ora è solo compilata, mai provata.** I comandi di prova sono in [firmware/README.md](../firmware/README.md).


## Scatola

`meccanica/*.step` sono le schede con i componenti, `meccanica/*.json` le quote. La scatola è descritta in [progetto.md](../scatola/progetto.md).

**Controllo al computer del 30/12/2026** ([verifica_schede.md](../scatola/verifica_schede.md)): per la scatola **le schede si possono ordinare così come sono**, nessun punto chiede di toccare il rame. Niente è stato costruito o provato.

Chi ordina e monta deve sapere:

- **Cavo piatto:** senza fermo in plastica sopra, e la spina innestata non deve salire **più di 14,5 mm dalla scheda**. Con 16 mm urta le camere delle casse.
- **Bave delle sponde:** limale a filo, soprattutto sul bordo della USB-C. Toccano labbri e linguette del fondo.
- **Principale:** la tengono perni, labbri e linguette di plastica del fondo. **Niente viti di metallo**, men che meno vicino all'antenna.
- **Comandi:** si avvita al disco con 4 autofilettanti 2 × 6. I quattro fori sono simmetrici: la scritta «DIETRO» va dalla parte della USB-C, «DAVANTI» verso chi ascolta.
- **Microfoni:** davanti a ognuno, sulla faccia liscia, un anello di schiuma Ø 6,4 con foro Ø 2,5. Lì la scheda è piana in un cerchio di Ø 9. **Mai aria compressa o aspirazione** sui fori.

## Rischi

| Rischio | Che cosa fare |
|---|---|
| **La scheda tecnica del modulo è provvisoria** (v0.5, «pre-release»): piedini, impronta e correnti possono cambiare | Riscaricarla prima di pagare. `controlli.py` confronta impronta e piedini con la v0.5 |
| **GPIO48 è sotto il modulo**, dove la saldatura non si vede | Lo stesso filo arriva anche a GPIO45, sul bordo: se non va, si cambia un numero nel firmware |
| **Livello dei microfoni:** Infineon garantisce 2,3 V, l'ESP32 ne chiede 2,5. Di solito l'uscita arriva quasi a 3,3. Vale anche per il prototipo | Misurare con un oscilloscopio su `A`, `B` e `CLK` alla prima scheda |
| **Quattro microfoni PDM** sull'S31: mai provati | Provare prima il [prototipo da banco](../prototipo/README.md): usa gli stessi piedini |
| **Spina inserita a caldo:** un picco può avvicinarsi ai 7 V che U3 sopporta | Misurarlo con l'oscilloscopio sulla prima scheda |
| **Il muto è solo da programma:** nessun contatto stacca i microfoni | Se serve la certezza, stacca il cavo |
| Prima revisione, nessuna prova radio | Montarne **2**, provarle, poi le altre |
| Non è un prodotto certificato (CE, radio) | Solo uso personale |

## Alternative, senza toccare la scheda

Impronta e piedini confrontati sul catalogo JLCPCB. Scorte del 30/12/2026.

| Pezzo | Montato | Se manca |
|---|---|---|
| Modulo | N16R16V | WROOM-1 **N16R32V** o **N32R16V**. **Mai** WROOM-3, WROOM-1U o ESP32-S3 |
| Microfoni | IM73D122 (7.375) | IM72D128, C5119248 (6.035). Tutti e quattro uguali, e −36 nel firmware |
| Amplificatori | MAX98357AETE+T (28.397) | Nessuna pari. **Non** la versione B |
| Limite di corrente | TPS2553DBVR (21.591) | TPS2553DBVR-1, C111738: dopo un corto va staccata la spina |
| Convertitore | TLV62569DBVR (501.359) | SY8089AAAC, C78988 |
| Protezione USB | USBLC6-2SC6 ST (33.270) | C2827654 o C2687116 |
| Regolatore dei microfoni | ME6211C33M5G-N (114.261) | TP6211C33M5G, C3021094 |
| Luci | SK6812MINI-E (189.486) | SK6812MINI-EA, C5378731: **numeri dei piedini diversi, va girata di 180°** |
| Traslatore | SN74LV1T34DBVR (97.682) | C47117565 |
| Connettori JST | S2B-PH-SM4-TB | CJT C225233 |
| Connettore piatto | BH254VS-10P (17.799) | C54803513 |
| Tasto | B3F-4000 (13.280) | GT-TC152B-H043-L1, C2834994 |

Con un'alternativa la rotazione nel CPL può cambiare: riguarda l'anteprima.

## Stratigrafia e USB

Principale, JLC04161H-7628, 1,6 mm:

| Strato | Spessore | A che cosa serve |
|---|---|---|
| F.Cu | 35 µm | componenti e segnali |
| 7628, εr 4,4 | 0,2104 mm | |
| In1 | 15,2 µm | **massa intera, nessuna pista** |
| anima | 1,065 mm | |
| In2 | 15,2 µm | 5 V e 3,3 V, nessuna pista |
| 7628, εr 4,4 | 0,2104 mm | |
| B.Cu | 35 µm | segnali e massa |

La coppia USB è fatta di due piste da 0,50 mm sullo strato superiore, senza via: **88 Ω** calcolati, contro 90 ± 10%. È USB a 12 Mbit/s su circa 2 cm: non serve pagare il controllo d'impedenza.
La scheda comandi ha 2 strati: segnali sotto, massa sopra.

## File

| Dove | Che cosa |
|---|---|
| `principale/`, `comandi/` | Progetti KiCad 10 |
| `produzione/` | Gerber e foratura, BOM e CPL per i due produttori |
| `disegni/` | Schemi in PDF, viste 3D, Gerber resi, `*_montaggio.pdf` con la sigla di ogni pezzo (cinque tra condensatori e ferriti non l'hanno sulla scheda: non c'era posto) |
| `meccanica/` | STEP e quote |
| `controlli/esito.txt` | Risultato dei controlli; in `controlli/fonti/` i dati presi dalle schede tecniche |
| `libreria/`, `modelli.py` | Simboli, impronte e modelli 3D che la libreria di KiCad non ha; `modelli.py` rifà i modelli con SolidCraft |
| `genera.py` | Rifà tutto. Si ferma se ERC, DRC o un controllo non passa |

**Prima dell'ordine non rigenerare niente:** `genera.py` riscrive i Gerber approvati, e il loro hash non torna più.

```bash
python3 genera.py               # tutto, con le piste salvate
python3 genera.py --sbroglia    # rifà anche le piste: FREEROUTING_JAR=/percorso/freerouting-2.6.0.jar
python3 genera.py --esporta     # Gerber e disegni dalle schede così come sono: il rame non cambia
python3 controlli.py            # solo i controlli
```

I Gerber resi si rifanno solo con `GERBONARA=` seguito da un Python che ha la libreria gerbonara.

**Modelli 3D.** Quelli di microfoni, amplificatori, tasti, presa USB-C e connettori delle casse sono solidi semplici fatti da noi: ingombro, origine e verso sono giusti, i dettagli no, e non sono disegni dei produttori. Gli altri vengono dalla libreria di KiCad (CC BY-SA 4.0, con un'eccezione per i progetti che li usano). Per il modulo è quello dell'ESP32-S3-WROOM-1, che ha le stesse misure.

## Le impronte di JLCPCB

Un controllo confronta il file delle rotazioni di JLCPCB con le impronte del loro catalogo, quello di EasyEDA. Quei dati **non si possono ridistribuire**, quindi qui non ci sono. Senza:

- `controlli.py` segna il controllo «saltato: dati JLCPCB non ridistribuibili», una riga per scheda;
- `genera.py` non riscrive `cpl_jlcpcb.csv`: resta quello approvato, fatto con quei dati. Se cambi i pezzi o le posizioni, quel file non vale più.

Chi ha una copia sua la mette in `controlli/fonti/impronte_jlcpcb.json`, senza pubblicarla:

```json
{"pezzi": {"C0000": {"piazzole": [["1", -1.0, 0.0, 0.8, 0.9], ["2", 1.0, 0.0, 0.8, 0.9]]}}}
```

`C0000` è il codice LCSC del pezzo. Ogni piazzola è `[numero, x, y verso il basso, larghezza, altezza]`, in mm. Serve un codice per ogni riga di `bom_jlcpcb.csv`; possono mancare modulo, resistenze e condensatori.
