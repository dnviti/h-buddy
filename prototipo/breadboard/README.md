# H-Buddy: prototipo su breadboard

Il banco di prova di H-Buddy: serve a provare quattro microfoni, la cancellazione dell'eco e il Bluetooth **prima** di ordinare le [schede SMD](../../pcb/README.md).
Usa gli stessi GPIO delle schede SMD, quindi quello che impari qui vale anche dopo. Non ha una scatola.

Stato al 30/12/2026: **progetto, niente è stato montato.** I collegamenti sono controllati da uno script contro `componenti.json`. I comandi di prova sono compilati ma mai usati su una scheda.

## In breve

- Basta **una breadboard da 830 punti**.
- Si monta in **cinque blocchi**, con una prova dopo ognuno. Se una prova non torna, fermati lì.
- Qualche saldatura serve: i fili dei microfoni, i piedini degli amplificatori e la luce.
- Il volume resta **basso**: i contatti della breadboard non sono fatti per la corrente piena.
- Nella versione finale si riusano solo le casse e l'alimentatore.

![Prototipo completo](disegni/breadboard.svg)

## Che cosa serve

I pezzi principali e i prezzi sono nell'[elenco del prototipo](../README.md): non vanno comprati due volte.

| Pezzo | Quanti |
|---|---|
| CoreBoard ESP32-S31 | 1 |
| Kit microfoni Infineon IM72D128V01 (5 strisce) | 1 |
| Amplificatore MAX98357A | 2 |
| Cassa DMA45-8 | 2 |
| Tasto 12 × 12, luce WS2812B | 1 per tipo |
| Cavetti JST-PH a 4 fili, in coppia | 5 |
| Condensatori 470 µF 16 V | 2 |
| Resistenze: 2 da 47 Ω, 1 da 330 Ω, 1 da 300 kΩ | 4 |
| Diodo 1N4007 | 1 |
| Alimentatore USB-C 5 V 3 A | 1 |
| Connettore maschio 40 poli, da spezzare | 2 |
| [Cavetti femmina-maschio da 10 cm](https://www.otronic.it/it/cavi-jumper-dupont-40-pezzi-male-female-ponticelli-da-10cm-per-breadboard), 1,70 € | 40 |
| [Ponticelli rigidi, 140 pezzi](https://www.robotstore.it/Confezione-ponticelli-per-breadboard-Kit-da-140-pezzi), 2,90 € | 1 |
| Breadboard 830 punti | 1 |

Per i ponticelli: circa 4,60 € più spedizione. Se ti manca la breadboard, [una nuova costa 2,39 €](https://www.otronic.it/it/breadboard-830-fori-per-prototipazione).

Servono anche tester, saldatore a punta fine e cartoncino.

## Come si leggono i fori

- `f23` = riga f, colonna 23. I cinque fori a–e di una colonna sono uniti tra loro, e così f–j.
- `S+` e `S-` = linee di alimentazione **sopra**. `G+` e `G-` = quelle **sotto**. Il numero dice solo a quale colonna sei vicino: va bene qualunque foro della stessa linea.
- **Segui i segni + e − stampati sulla tua breadboard:** l'ordine delle due linee può essere diverso dal disegno.
- `J2.13` = piedino 13 del connettore J2 della CoreBoard.
- **Sopra corrono i 3,3 V, sotto i 5 V.** Non scambiarli mai: 5 V sui microfoni li rompe.
- I fili che partono da `J2` sono cavetti femmina-maschio; gli altri sono ponticelli, con la lunghezza comprese le punte. I colori valgono per i cavetti.
- Se la riga colorata è interrotta a metà, fai un ponte: su molte breadboard le due metà non sono unite.

## Prima: i pezzi da saldare

**Microfoni.** Ogni striscia ha cinque piazzole con le lettere stampate. Infineon prevede di saldarci i fili direttamente.

1. Copri il foro del suono, sul lato senza chip, con un pezzetto di nastro di carta. Lo togli alla fine.
2. Su **M1 e M3** unisci `S` a `G`. Su **M2 e M4** unisci `S` a `V`. Scrivi subito il nome sulla striscia.
3. Salda mezzo cavetto JST a 4 fili: filo 1 a `V`, 2 a `G`, 3 a `C`, 4 a `D`. Stagno poco, un paio di secondi per punto.
4. Controlla con il tester che `V`, `D`, `C` e `G` non si tocchino. Ferma i fili con una goccia di colla.
5. All'altra metà del cavetto salda 4 piedini maschi, nello stesso ordine. Dal microfono ai piedini **non più di 15 cm**.

**Luce.** Con il cavetto a 4 fili: 3 a `DIN`, 4 a `5V`, 2 a `GND`. Il filo 1 resta libero. In fondo, 3 piedini nell'ordine DIN, 5V, GND.

**Amplificatori.** Salda i 7 piedini sotto la schedina e i due fili della cassa nei fori `+` e `−`. Niente morsetto.

## Il programma di prova

Dal computer, nella cartella `firmware`: `./alto carica s31 banco`. Poi apri il terminale a 115200 e scrivi un comando per riga. Ogni risposta comincia con `PROVA`. Il Wi-Fi non serve. L'elenco completo è in `firmware/README.md`, «Comandi del banco».

Carica il programma **prima** di montare: così la prova del blocco 1 dice già se la scheda sta bene.

## Montaggio

Regole per tutti i blocchi: togli la USB prima di toccare un filo. Metti prima i pezzi, poi i fili nell'ordine della tabella. Ricontrolla ogni foro prima di ridare corrente.

### Blocco 1: alimentazione

Pezzi: C1 e C2. Il lato con la striscia chiara, il meno, va sulla linea `G-`.

![Blocco 1](disegni/blocco-1.svg)

<!-- fili 1: scritti da genera.py -->

| N. | Da | A | Colore | Lunghezza | Rete |
|---|---|---|---|---|---|
| 1 | J2.39 | G+46 | rosso | 10 cm | 5V |
| 2 | J2.40 | G+48 | rosso | 10 cm | 5V |
| 3 | J2.37 | G-46 | nero | 10 cm | GND |
| 4 | J2.38 | G-48 | nero | 10 cm | GND |
| 5 | J2.33 | G-25 | nero | 10 cm | GND |
| 6 | J2.34 | G-27 | nero | 10 cm | GND |
| 7 | J2.35 | a38 | arancione | 10 cm | 3V3 |
| 8 | J2.36 | b38 | arancione | 10 cm | 3V3 |
| 9 | d38 | S+39 | arancione | 3,5 cm | 3V3 |
| 10 | S-24 | G-24 | nero | 5,5 cm | GND |
| 11 | S-46 | G-45 | nero | 5,5 cm | GND |

<!-- fine fili 1 -->

**Prova, senza corrente.** Con il tester in ohm, tra `G+` e `G-`, tra `S+` e `S-`, tra `S+` e `G+`: il valore può salire piano, ma non deve restare vicino a zero.

**Prova, con la USB.**

| Fai | Deve uscire | Se non torna |
|---|---|---|
| Misura tra `G+` e `G-` | 4,75–5,25 V | Zero: fili 1–4 o alimentatore. Sotto 4,7: cavo USB scadente |
| Misura tra `S+` e `S-`, a **tutte e due le estremità** | 3,2–3,4 V | Zero da un lato solo: linea interrotta a metà, fai il ponte |
| Scrivi `scheda` | `PROVA scheda: … esp32s31, flash 16 MB, PSRAM 16 MB, modelli si` | Nessuna risposta: usa la presa «UART» e controlla la velocità 115200. `modelli no`: ricarica il programma |

Se qualcosa scalda o i 5 V crollano, stacca subito: c'è un corto.

### Blocco 2: un microfono

Pezzi: cavetto M1 e R1 (47 Ω).

![Blocco 2](disegni/blocco-2.svg)

<!-- fili 2: scritti da genera.py -->

| N. | Da | A | Colore | Lunghezza | Rete |
|---|---|---|---|---|---|
| 12 | J2.13 | f23 | blu | 10 cm | CLK_ESP |
| 13 | S+17 | j17 | arancione | 1,5 cm | 3V3 |
| 14 | S-18 | j18 | nero | 2 cm | GND |
| 15 | J2.18 | i20 | viola | 10 cm | MIC_A |

<!-- fine fili 2 -->

| Fai | Deve uscire | Se non torna |
|---|---|---|
| `livelli 10` in silenzio, poi parlando a mezzo metro | M1 sale di almeno 15 dB quando parli | Sempre fermo: fili 12–15, poi le saldature sulla striscia |

Guarda solo M1. **M2 può copiare M1 ed è normale:** dividono lo stesso filo e M2 ancora non c'è. M3 e M4 restano fermi.

Valori indicativi, calcolati dalla scheda tecnica e senza guadagno del programma: circa −90 dBFS in una stanza silenziosa, −70 parlando. Conta la differenza, non il numero.

### Blocco 3: quattro microfoni

Pezzi: cavetti M2, M3 e M4. Monta le strisce sulla dima dell'ultima pagina.

![Blocco 3](disegni/blocco-3.svg)

<!-- fili 3: scritti da genera.py -->

| N. | Da | A | Colore | Lunghezza | Rete |
|---|---|---|---|---|---|
| 16 | S+12 | j12 | arancione | 1,5 cm | 3V3 |
| 17 | S-13 | j13 | nero | 2 cm | GND |
| 18 | S+7 | j7 | arancione | 1,5 cm | 3V3 |
| 19 | S-9 | j8 | nero | 2 cm | GND |
| 20 | S+3 | j2 | arancione | 1,5 cm | 3V3 |
| 21 | S-4 | j3 | nero | 2 cm | GND |
| 22 | g19 | g14 | blu | 2 cm | CLK_MIC |
| 23 | h14 | h9 | blu | 2 cm | CLK_MIC |
| 24 | g9 | g4 | blu | 2 cm | CLK_MIC |
| 25 | h20 | h15 | viola | 2 cm | MIC_A |
| 26 | h10 | h5 | grigio | 2 cm | MIC_B |
| 27 | J2.20 | i10 | grigio | 10 cm | MIC_B |

<!-- fine fili 3 -->

| Fai | Deve uscire | Se non torna |
|---|---|---|
| `livelli 10`, parlando da un metro sopra il centro | quattro valori vicini, entro circa 3 dB | Uno fermo: suoi fili 1–4. Uno più basso: nastro rimasto sul foro |
| Gratta piano il cartoncino accanto a un foro, uno alla volta | sale di più il microfono giusto | Ne salgono due uguali della stessa coppia: `S` saldato uguale su tutti e due |
| `muto si`, poi `muto no` | `PROVA muto: muto`, poi `PROVA muto: accesi` | `staccati`: nessun microfono dà segnale, guarda i fili 12, 15 e 27. `muto non confermato`: riavvia e riprova |

Coppie: M1 con M2, M3 con M4. Se manca tutta una coppia guarda il suo filo dati: 15 per la prima, 27 per la seconda.

### Blocco 4: un amplificatore

Pezzi: U2 con la cassa sinistra, R2 (47 Ω).

![Blocco 4](disegni/blocco-4.svg)

<!-- fili 4: scritti da genera.py -->

| N. | Da | A | Colore | Lunghezza | Rete |
|---|---|---|---|---|---|
| 28 | J2.14 | a45 | verde | 10 cm | BCLK_ESP |
| 29 | J2.16 | a48 | giallo | 10 cm | WS |
| 30 | J2.22 | a50 | marrone | 10 cm | AMP_DIN |
| 31 | G+49 | a51 | rosso | 2 cm | 5V |
| 32 | G+51 | a52 | rosso | 1,5 cm | 5V |
| 33 | G-53 | a53 | nero | 2 cm | GND |
| 34 | G+54 | a54 | rosso | 1,5 cm | 5V |

<!-- fine fili 4 -->

Prima del suono misura il piedino `SD` di U2: circa 5 V.

| Fai | Deve uscire | Se non torna |
|---|---|---|
| `tono sinistra` | nota pulita per 3 secondi | Nessun suono: fili 28–30, poi `SD`. Gracchia: massa della CoreBoard o filo 28 |
| `tono destra` | silenzio | Suona lo stesso: `SD` di U2 non è a 5 V |
| `livelli 10` mentre suona | i microfoni salgono e poi tornano come prima | Restano alti: disturbo, vedi «Limiti veri» |

### Blocco 5: tutto

Pezzi: U3 con la cassa destra, R7 (300 kΩ), tasto, luce, R6 (330 Ω), D1. La riga bianca di D1 va in `a40`.

![Blocco 5](disegni/blocco-5.svg)

<!-- fili 5: scritti da genera.py -->

| N. | Da | A | Colore | Lunghezza | Rete |
|---|---|---|---|---|---|
| 35 | d48 | d56 | giallo | 3 cm | WS |
| 36 | c49 | c57 | verde | 3 cm | BCLK |
| 37 | b50 | b58 | marrone | 3 cm | AMP_DIN |
| 38 | G+59 | a59 | rosso | 1,5 cm | 5V |
| 39 | G-61 | a61 | nero | 2 cm | GND |
| 40 | G+61 | a62 | rosso | 1,5 cm | 5V |
| 41 | S+61 | e63 | arancione | 3,5 cm | 3V3 |
| 42 | J2.10 | a34 | bianco | 10 cm | TASTO |
| 43 | S-36 | j36 | nero | 2 cm | GND |
| 44 | J2.12 | a43 | giallo | 10 cm | LUCE_ESP |
| 45 | G-41 | a41 | nero | 2 cm | GND |

<!-- fine fili 5 -->

Prima del suono misura `SD` di U3: **tra 0,95 e 1,25 V**. Se è fuori, controlla R7 e il filo 41.

| Fai | Deve uscire | Se non torna |
|---|---|---|
| `tono destra`, poi `tono entrambe` | solo la destra, poi tutte e due | Destra muta: fili 35–40. Suona a sinistra: `SD` di U3 |
| `luce rosso`, `luce verde`, `luce blu` | quel colore per 5 secondi | Spenta: D1 al contrario, o `DIN` e `5V` scambiati |
| `pulsante`, poi premi due volte | `premuto` e `rilasciato`, alla fine `2 pressioni` | Sempre premuto o mai: i fili 42 e 43 devono toccare due angoli opposti del tasto |
| `eco` | per ogni microfono un ritardo di pochi ms, simile per tutti, e un'attenuazione | `M3 non sentito` e `(incompleta)` in fondo: guarda quel microfono; se sono tutti, le casse |

Se tutto torna, carica il programma vero con `./alto carica s31` e fai l'abbinamento in Home Assistant. Poi prova il muto: tieni il tasto finché la luce diventa rossa, dopo 3 secondi, e **lascialo subito**. La parola di attivazione non risponde più. Rifallo per tornare ad ascoltare. È un comando del programma, non uno stacco elettrico.

**Attenzione:** oltre i 6 secondi la luce lampeggia rosso. **A 10 secondi cancella tutte le impostazioni.**

## Limiti veri

- **Clock dei microfoni.** Va a 3 MHz. Infineon ha provato fili fino a 15 cm; qui, tra cavetto, breadboard e striscia, si arriva a circa 30 per M4. **Può non reggere.** Segni: scrosci, valori che saltano, un microfono che va e viene. Rimedi, in ordine: fili dei microfoni più corti, filo `C` attorcigliato con `G`, poi il comando `clock ridotto` (2 MHz invece di 3). Risponde `PROVA clock: ridotto` e resta salvato; `clock normale` torna indietro. Il cambio ferma la musica e può spostare un poco i livelli: rifai `livelli 10` e confronta di nuovo i quattro microfoni.
- **Massa.** I sei fili neri verso J2 e i due tra sopra e sotto servono tutti. Con uno solo le casse disturbano i microfoni.
- **Volume.** Resta sotto la metà. Un contatto da breadboard regge circa 1 A e un falso contatto fa abbassare i 5 V fino a riavviare la scheda.
- **Fili lunghi vicino all'antenna.** Tieni libera la parte sinistra della CoreBoard.
- **Suono.** Le casse nude quasi non hanno bassi. Mettile ciascuna in un barattolo chiuso da circa 0,14 litri (come le camere della scatola), sigillato con nastro.
- **Eco.** Dice se la catena funziona, non quanto sarà buona: nella scatola vera cambiano schede, plastica, distanze e tenuta. La prova va rifatta lì.
- **Non decide l'acquisto delle casse:** qualità e volume finali si giudicano solo nella scatola.

## Dopo il prototipo

Se microfoni, eco e Bluetooth reggono, si ordinano le [schede SMD](../../pcb/README.md).

Se vuoi un banco di prova che non si stacca c'è la [millefori](../README.md), facoltativa: tagli i piedini maschi dai cavetti e saldi gli stessi fili,
con gli stessi numeri (J1–J4 microfoni, J6 comandi).

## File

- `h-buddy-breadboard.pdf`: questo documento, da stampare **al 100%**.
- `disegni/`: il disegno completo, i cinque blocchi e la dima.
- `genera.py`: controlla i collegamenti, poi rifà disegni, tabella e PDF.

![Dima](disegni/dima-microfoni.svg)
