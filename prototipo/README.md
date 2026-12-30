# H-Buddy: il prototipo da banco

H-Buddy è l'altoparlante di casa. Questa è la sua **versione di prova da tavolo, senza scatola**: la scheda ESP32-S31-Function-CoreBoard-1, quattro microfoni
già saldati su strisciolina e due casse, su [breadboard](breadboard/README.md) o, se vuoi, su una millefori.

**A che cosa serve:** provare **quattro microfoni, la cancellazione dell'eco e il Bluetooth** prima di ordinare le [due schede SMD](../pcb/README.md).
Solo quelle vanno nella [scatola](../scatola/progetto.md).

Stato al 30/12/2026: **progetto, niente è stato montato o provato.** Perché questa scheda: [decisione-s31.md](../documenti/decisione-s31.md).

**Comincia dalla [breadboard](breadboard/README.md):** cinque blocchi, una prova dopo ognuno.

![Schema](schema.svg)

## Che cosa comprare

Prezzi con IVA letti il 29 e 30/12/2026 sulle pagine collegate. Il prototipo costa **circa 175 € di pezzi**, più 24–27 € di spedizioni.

**Kamami** (Polonia, spedisce in Italia; 1 € = 4,43 zł)

| Pezzo | Quanti | Totale |
|---|---|---|
| [ESP32-S31-Function-CoreBoard-1](https://kamami.pl/en/esp32/1210213-espressif-esp32-s31-function-coreboard-1-plytka-rozwojowa-esp32-s31-z-ethernet-1gbs-wifi-6-i-usb-c.html) | 1 | 29,31 € |
| [Spedizione](https://kamami.pl/en/content/6-delivery-and-payment) | | circa 8,25 € |

**Farnell**

| Pezzo | Quanti | Totale |
|---|---|---|
| [Kit KIT_IM72D128V01_FLEX](https://ie.farnell.com/infineon/kitim72d128v01flextobo1/evaluation-kit-mems-microphone/dp/3973644): 5 microfoni già saldati su strisciolina, 4 più uno di scorta | 1 | 74,73 € |

Prezzo della pagina irlandese (61,25 € più IVA), 4 pezzi disponibili. Il sito italiano non si lasciava leggere: controlla lì prezzo e se vende ai privati.
In alternativa [DigiKey](https://www.digikey.com/en/products/detail/infineon-technologies/KITIM72D128V01FLEXTOBO1/16343836), 80,25 $, 35 pezzi.

**Otronic** (Paesi Bassi)

| Pezzo | Quanti | Totale |
|---|---|---|
| [Amplificatore MAX98357A](https://www.otronic.it/it/dac-i2s-con-amplificatore-da-3w-max98357a) | 2 | 10,70 € |
| [Connettore maschio 40 poli](https://www.otronic.it/it/header-maschio-a-40-pin-2-54mm-nero): per amplificatori, fili dei microfoni e millefori | 2 | 1,30 € |
| [Coppia di cavetti JST-PH a 4 fili](https://www.otronic.it/it/set-di-connettori-pigtail-micro-jst-ph-4-pin-maschio-femmina), per microfoni e comandi | 5 | 6,75 € |
| [Luce WS2812B su basetta tonda](https://www.otronic.it/it/led-con-chip-ws2812b-su-mini-pcb) | 1 | 0,85 € |
| [Tasto 12 × 12 bianco](https://www.otronic.it/it/pulsante-momentaneo-impulso-12x12x7-bianco) | 1 | 0,75 € |
| [Condensatori 470 µF 16 V](https://www.otronic.it/it/10x-condensatore-470uf-16v-elettrolitico-elco-nero), ne servono 2 | 10 | 2,99 € |
| [Assortimento resistenze](https://www.otronic.it/it/set-di-600-resistori-30-tipi-1-4-watt-1): 47 Ω, 330 Ω, 300 kΩ | 1 | 3,49 € |
| [Diodi 1N4007](https://www.otronic.it/it/10x-diodo-1n4007-1000v-1a), ne serve 1 | 10 | 1,99 € |
| [Cavo rosso-nero, 1 m](https://www.otronic.it/it/cavo-a-2-conduttori-22awg-o1-3mm-rosso-nero-1-metro), per le casse (torna il 12/01) | 1 | 0,95 € |
| [Alimentatore USB-C 5 V 3 A](https://www.otronic.it/it/adattatore-di-alimentazione-5v-3a-con-connessione-usb-c-15w) (torna il 12/01) | 1 | 7,49 € |
| **Totale**, più spedizione tra 6,95 e 10,65 € | | **37,26 €** |

**SoundImports:** 2 [casse Dayton Audio DMA45-8](https://www.soundimports.eu/en/dayton-audio-dma45-8.html), 29,30 €, più 8,45 € di spedizione.

**Ponticelli per la breadboard:** circa 4,60 €, da Otronic e Robotstore: vedi [l'elenco](breadboard/README.md).

**Fuori dal conto, da avere:** filo AWG30, saldatore, tester e una breadboard da 830 punti. Va bene anche un altro caricatore USB-C da 5 V 3 A.

**Solo se monti anche la millefori**, 3,70 € in più:

| Pezzo | Quanti | Totale |
|---|---|---|
| [Cavo piatto 2×20 femmina-femmina, 15 cm](https://kamami.pl/en/raspberry-pi-prototyping/565625-ribbon-cable-with-female-idc-2-54mm-40-wire-connectors-5906623473465.html) | 1 | 1,20 € |
| [Millefori 6 × 8 cm](https://www.otronic.it/it/piastra-sperimentale-per-prototipazione-6x8cm-verde) | 1 | 1,60 € |
| [Millefori 3 × 7 cm](https://www.otronic.it/it/scheda-sperimentale-per-prototipazione-3x7cm-verde), mezza per i comandi; salta se te ne avanza una | 1 | 0,90 € |

**Nella versione finale** si riusano solo le casse e l'alimentatore. Le schede SMD hanno i loro microfoni e amplificatori.

**Se un pezzo manca**

| Pezzo | Alternativa |
|---|---|
| CoreBoard | [Mouser](https://lv.mouser.com/en/ProductDetail/Espressif/ESP32-S31-Function-Coreboard-1?qs=bDnubaabCY98bT%252BEdlsY2g%3D%3D), 17,52 € più IVA, oggi zero pezzi |
| Microfoni | Kit gemello KIT_IM73D122V01_FLEX: stessa forma, stessi fili, un po' meglio. Oggi è a zero da [DigiKey](https://www.digikey.com/en/products/detail/infineon-technologies/KITIM73D122V01FLEXTOBO1/16999573). Se lo trovi, va detto al programma |
| Amplificatore | [Adafruit 3006](https://www.adafruit.com/product/3006), stessa forma |

I quattro microfoni devono essere dello stesso tipo.

## Perché questi pezzi

**Microfoni.** Espressif chiede [almeno 62 dB di rapporto segnale/rumore e differenze entro 1 dB](https://docs.espressif.com/projects/esp-sr/en/latest/audio_front_end/Espressif_Microphone_Design_Guidelines.html).

| Modello | Stato | Rumore | Perché sì o no |
|---|---|---|---|
| **[Infineon IM72D128V01](https://www.infineon.com/part/IM72D128)** | attivo e consigliato | 72 dB, ±1 dB | **scelto per il prototipo:** 3,3 V, 4 fili, già saldato, comprabile oggi |
| [Infineon IM73D122V01](https://www.infineon.com/part/IM73D122) | attivo e consigliato | 73 dB, ±1 dB | **scelto per la scheda SMD;** qui no, perché il kit non si trova |
| [TDK T5848](https://invensense.tdk.com/products/digital/t5848), T5838 | in produzione | 68 dB, ±1 dB | solo 1,8 V: servirebbero altri componenti |
| Infineon IM69D130 | attivo | 69 dB | solo a coppie su una scheda grande |
| [Knowles SPK0641](https://soldered.com/products/mems-microphone-spk0641ht4h-breakout), 6,95 € | | circa 64 dB | economico, ma sotto i 65 richiesti |
| TDK ICS-43434 | fuori produzione | 65 dB | escluso |

Limite onesto: il convertitore dell'ESP32-S31 lavora a 16 bit e questo microfono ha un segnale basso. In pratica, in banda voce, restano circa 66 dB (calcolo).

**Due clock dalla stessa sorgente.** Un filo di clock va ai quattro microfoni, un altro alle casse. L'ESP32-S31 [converte da solo il segnale dei microfoni](https://docs.espressif.com/projects/esp-idf/en/stable/esp32s31/api-reference/peripherals/i2s.html),
due per ogni filo di dati. I quattro restano allineati e il programma sa sempre che cosa sta suonando mentre ascolta.

**Casse e musica: i limiti veri.** Le casse reggono 10 W e qui ne ricevono 0,8 ciascuna.

- **Bassi:** sotto circa 200 Hz calano in fretta: è il limite di una cassa da 45 mm. Nessun alimentatore lo cambia.
- **Volume:** circa 76 dB per cassa a 1 metro. Bene per ascoltare in cucina, non per una festa.
- **Per averne un po' di più** si taglia il filo di `GAIN` dei due amplificatori: circa 3 dB in più, ma ai massimi il suono distorce e l'eco si
  cancella peggio. Prima prova così com'è.
- **Per i bassi veri** c'è l'uscita Bluetooth verso una cassa grande.
- **Stereo:** con le casse vicine l'effetto si sente poco.

## Alimentazione

**Verdetto:** va bene anche a volume pieno, con un alimentatore da 5 V 3 A.

- Sullo [schema ufficiale](https://dl.espressif.com/schematics/esp32-s31-function-coreboard-1-schematics.pdf) i 5 V passano da un solo componente, l'LM66200, che regge [2,5 A e perde circa 0,03 V](https://www.ti.com/lit/ds/symlink/lm66200.pdf).
  Poi vanno ai piedini 39 e 40 di J2.
- Le due USB-C hanno le resistenze giuste: funziona anche un cavo da USB-C a USB-C.
- Si usa la presa **«USB-UART»**: alimenta e programma. L'altra non serve.

| Parte | Picco sui 5 V |
|---|---|
| Due amplificatori, tono continuo al massimo | 0,37 A |
| ESP32-S31 in trasmissione | 0,28 A (calcolo da [375 mA a 3,3 V](https://documentation.espressif.com/esp32-s31-wroom-3_datasheet_en.pdf)) |
| Luce, rete cablata, microfoni | 0,2 A (stima) |
| **Totale** | **circa 0,85 A**, su 2,5 disponibili |

Non attaccare niente alla presa USB-A: può assorbire altri 0,5 A.

## Piedini

Numero = piedino di J2 sulla CoreBoard e di H1 sulla millefori: sono uguali.

| GPIO | J2 | Rete | Va a |
|---|---|---|---|
| 47 | 13 | CLK_ESP | R1, poi clock dei quattro microfoni |
| 48 | 14 | BCLK_ESP | R2, poi clock degli amplificatori |
| 46 | 16 | WS | canale degli amplificatori |
| 44 | 18 | MIC_A | dati dei microfoni M1 e M2 |
| 42 | 20 | MIC_B | dati dei microfoni M3 e M4 |
| 38 | 22 | AMP_DIN | DIN dei due amplificatori |
| 3 | 10 | TASTO | tasto verso massa |
| 1 | 12 | LUCE_ESP | R6, poi luce |
| – | 39, 40 | 5V | amplificatori, C1, C2, D1 |
| – | 35, 36 | 3V3 | microfoni, R7 |
| – | 33, 34, 37, 38 | GND | massa |

Tutti lavorano a 3,3 V e nessuno decide l'avvio: quelli delicati sono [36, 37, 60 e 61](https://documentation.espressif.com/esp32-s31_datasheet_en.pdf). GPIO45 resta libero. Il codec e l'amplificatore della CoreBoard usano altri piedini e non si toccano.

Reti che non toccano la scheda: **CLK_MIC** (R1, i quattro microfoni), **BCLK** (R2, amplificatori), **SD_DX** (R7, SD di U3), **LUCE** (R6, J6.3), **5V_LUCE** (D1, J6.4).

## Fili di microfoni, comandi e casse

| Gruppo | 1 | 2 | 3 | 4 |
|---|---|---|---|---|
| J1, J2, J3, J4: microfoni M1, M2, M3, M4 | V (3,3 V) | G (massa) | C (clock) | D (dati) |
| J6: tasto e luce | tasto | massa | dati luce | 5 V luce |

J5 non esiste più: era dell'interruttore. Gli altri numeri sono rimasti gli stessi, anche per le resistenze.

I fili hanno un connettore volante a metà. Segui il numero, non il colore.

- **Dove stanno i microfoni** (da chi ascolta): M1 a sinistra, M2 a destra, M3 davanti, M4 dietro. Il foro del suono è a 35 mm dal centro.
- **Canale:** sulla strisciolina unisci `S` a `G` per M1 e M3, `S` a `V` per M2 e M4. Due uguali sullo stesso filo si disturbano.
- **Saldare le strisce:** i fili vanno sulle piazzole con le lettere, come [prevede Infineon](https://community.infineon.com/t5/Knowledge-Base-Articles/FAQs-XENSIV-MEMS-microphone-flex-kit/ta-p/1035567). Punta fine, foro del suono coperto con nastro di carta.
- **Lunghezza:** non più di 15 cm tra basetta e microfono, connettore compreso. È la misura provata da Infineon.
- **Casse:** la sinistra di chi ascolta va a U2, la destra a U3. Nessuno dei due fili va a massa.

**Come si spengono i microfoni.** Tieni premuto il tasto finché la luce diventa rossa, dopo 3 secondi, e lascialo entro 6. Se lampeggia rosso lascia subito: **a 10 secondi cancella tutte le impostazioni.** Si può fare anche dalla pagina web e da Home Assistant, e resta così dopo un riavvio.
Il programma ferma il clock dei microfoni e scarta l'audio. **È un comando del programma, non uno stacco elettrico.** Per la certezza si stacca il cavo di alimentazione.

## Millefori (facoltativa)

Gli stessi collegamenti saldati su una basetta, per un banco di prova che non si stacca. **Non ha una scatola.** Non serve per le prove: basta la breadboard.

![Millefori](millefori.svg)

I fili sul retro sono isolati: **si saldano ai capi e nelle giunte segnate** (pallini pieni), sei delle quali in fori liberi: `G17`, `H16`, `J13`, `K11`, `V01`, `Y13`.
Dove due fili si scavalcano, in 23 punti, non si saldano e non si toccano.

1. Salda resistenze e D1, coricati. La riga bianca di D1 va in `D09`.
2. Salda gli amplificatori **senza morsetto**, con i sette piedini verso H1. I fili delle casse si saldano nei fori `+` e `−`.
3. Salda le due file da 20 piedini di H1, punte lunghe in su. Innesta il cavo piatto solo per tenerle allineate, poi sfilalo.
4. Salda C1 e C2 e coricali come nel disegno. Il segno `−` va in `AA08` e in `L18`.
5. Salda i cavetti J1–J4 e J6 dal lato componenti e fermali con una goccia di colla a caldo.
6. **Per ultimi i fili sul retro:** prima 5V e GND con filo grosso, poi gli altri.
7. Con il tester controlla che `5V`, `3V3` e `GND` non siano in corto tra loro.
8. Metti il cavo piatto: **il filo rosso va sul piedino 1 da tutte e due le parti.** Girato al contrario manda i 5 V in corto. Prima di dare corrente verifica che il
   piedino 1 di J2 suoni con `D02` e il 40 con `W03`.
9. Dai corrente. Sul piedino `SD` misura circa 5 V su U2 e **tra 0,95 e 1,25 V su U3**. Se è fuori, fermati: il canale destro non è scelto bene.
10. Collega microfoni, comandi e casse. Prova a volume basso.

## Che cosa resta incerto

- La scheda tecnica dell'ESP32-S31 è ancora provvisoria.
- La lettura di quattro microfoni insieme alle casse è permessa dalla documentazione ma **non è stata provata**. È la prima cosa da verificare.
- Quattro microfoni costano molto calcolo. Se l'ESP32 non ce la fa con Wi-Fi e musica, il programma può usarne tre o due: si perde soprattutto quando parlano in più persone.

## File

- `genera.py` ricrea `schema.svg`, `millefori.svg` e `componenti.json` (usa `pezzi_comuni.json`); si ferma se una rete è incompleta o due fili si sovrappongono.
- [breadboard/](breadboard/README.md): il circuito completo su breadboard, con prove passo per passo e PDF da stampare.
- Programma: [firmware/README.md](../firmware/README.md). Collegamento all'assistente: [protocollo.md](../documenti/protocollo.md) e [software.md](../documenti/software.md).
