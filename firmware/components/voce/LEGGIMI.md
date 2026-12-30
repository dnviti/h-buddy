# Componente «voce»

Microfoni, parola di attivazione, dialogo, voce della risposta e musica. Contratto con gli altri moduli: `documenti/protocollo.md` e `comune.h`.

I file `src/esp_*` toccano la scheda; tutti gli altri sono codice puro e si provano su PC in `../../test_voce`.

| Parte | File |
|---|---|
| Stati del dialogo, tempi massimi | `dialogo` |
| Parola di attivazione, una ricerca per ogni voce separata | `caratteristiche`, `parola`, `parole` |
| Voce, suoni, musica, abbassamento, limite | `riproduttore`, `suoni`, `musica`, `miscelatore`, `ricampiona`, `serbatoio` |
| Riferimento dell'eco, conto dei blocchi, tempo reale, misura dal banco | `allineatore`, `conta_blocchi`, `tempo_reale`, `prova_eco` |
| Ingresso audio | `ingresso.h`: `esp_ingresso_afe` (S31) o `esp_ingresso_semplice` + `catena`, `ritardo` (HW-394) |

## Le due schede

| | ESP32-S31 | HW-394, banco di prova |
|---|---|---|
| Microfoni | quattro PDM a 3,072 MHz, convertiti dal chip in PCM a 16 bit e 48 kHz; clock dallo stesso APLL delle casse | due I2S a 16 kHz |
| Eco | tolta da ESP-SR, con riferimento preso dopo miscelatore, volume e abbassamento | non tolta |
| Interrompere a voce | sì, dicendo la parola di attivazione | no, solo con il tasto |
| Memoria | modello e risposta separati | lo stesso blocco da 40 kB, a turno |
| Casse | la stessa cosa a sinistra e a destra: così un solo riferimento descrive tutta l'eco | stereo |

La musica che va a una cassa Bluetooth resta stereo, ma la sua eco **non** si toglie: il ritardo è lungo e variabile.

## Microfoni ed elaborazione (S31)

`audio.microfoni_usati`: 4 (predefinito), 3 senza quello dietro, 2 con sinistra e davanti. `audio.elaborazione`: automatica = voci separate (MIMO).
Cambiarli non riavvia la scheda: si riapre solo l'ascolto, mai durante una conversazione.

Conti sui dati pubblicati da Espressif per l'S31 a 320 MHz. **Sono i loro numeri, non misure nostre.** Il core audio porta anche casse e filtri, stimati al 5%.

| Microfoni | Modo | Core audio | Altro core | Giudizio |
|---|---|---|---|---|
| **4** | **voci separate (MIMO)** | 72 + 5 = **77%** | **42%** | predefinito: restano 23% e 58% per il resto |
| 4 | voce lontana (AECNET1) | 95 + 5 = **100%** | 7% | non sta nel tempo reale |
| 3 | voci separate | 45 + 5 = 50% | 34% | prima riserva |
| 3 | voce lontana | 68 + 5 = 73% | 7% | se con la musica forte resta troppa eco |
| 2 | voci separate | 26 + 5 = 31% | 26% | ultima riserva |

- Sull'altro core girano anche Wi-Fi, TLS, Bluetooth e la parola di attivazione sulle quattro voci (6,7 milioni di moltiplicazioni al secondo). Quel 42% comprende
  WakeNet, che qui è spento: il valore vero dovrebbe essere più basso.
- MIMO vince anche come qualità: nelle prove Espressif con rumore rosa sbaglia il 9% delle parole, AECNET1 il 54% (4 microfoni, chip P4).
- Il suo punto debole: toglie l'eco solo in modo lineare. Con le casse forti potrebbe non bastare: è la prima cosa da misurare.

**Tempo reale.** Ogni 5 secondi si guardano lavoro dei due core, blocchi persi, buchi nelle casse e coda del front-end. `tempo_reale` diventa 1 oltre l'85%,
2 se si perde audio per due volte di fila; la pagina lo mostra e il registro dice i numeri. La scheda avvisa, non cambia da sola.

**Clock dei microfoni.** `audio.clock_microfoni_ridotto` lo porta da 3,072 a 2,048 MHz: ultimo rimedio se con i fili lunghi della breadboard i valori saltano.
Il chip dà allora 16 kHz invece di 48. Al cambio l'audio si riavvia e la musica si ferma. Il livello può cambiare un poco: va confrontato.

**Sensibilità.** `geometria::MICROFONO_DBFS` in `scheda.h`: -36 per l'IM72D128, -26 per l'IM73D122. La differenza si recupera nella conversione a 16 bit.

## Una conferma non nasce da ciò che suona la scheda

Vale come conferma solo la risposta a una domanda, in un giro con origine «seguito». Prima di aprirlo la risposta è finita, la musica va **a zero** (non solo bassa),
passano 300 ms, o 900 se la musica esce dal Bluetooth, e l'audio parte da lì. Interrompere con la parola di attivazione apre un giro nuovo, che non conferma nulla.
Resta il caso di una persona o di una TV nella stanza che dice proprio «sì, confermo» in quei secondi.

## Muto

`voce_muto(attivo)` vale da subito in ogni stato: chiude un ascolto in corso, ma non la risposta né la musica. Il clock dei microfoni si ferma e il suo piedino resta
basso, l'elaborazione si chiude e le memorie della voce si azzerano. `ConfigVoce.muto` vale all'avvio: da muti il clock non parte mai. Cambiare il muto suona sempre,
con due suoni diversi. Per riascoltare serve circa un secondo (stima). È un comando del programma, **non uno stacco elettrico**: l'alimentazione dei microfoni resta.

Sull'S31 i fili dei dati non hanno resistenze esterne: la resistenza interna verso massa si accende prima di `app_main` e resta anche da muti e ad audio chiuso.
Lo controlla `test_voce/audio_s31.cpp`, che fa girare il vero `esp_audio_pdm.cpp` su una scheda finta. Durante il reset e il caricamento del firmware i piedini sono liberi.

I microfoni si riaccendono mentre le casse suonano: partono all'inizio di un blocco delle casse e ne prendono il numero, così il riferimento dell'eco resta giusto.
I primi 100 ms si scartano. I blocchi si contano con l'orologio, perché durante le scritture in flash gli avvisi del controllore si perdono.

## Tasto

`voce_tasto(a_distanza)` chiede alla macchina a stati e ne riporta l'esito vero. Tasto fisico, pagina, Home Assistant e MQTT seguono la stessa strada. Un ascolto avviato
a distanza suona sempre, anche con i suoni spenti o il volume a zero.

## Scelte fatte con le misure (simulazioni su PC)

| Scelta | Numeri |
|---|---|
| Riduzione del rumore nella catena semplice: **scartata** | la parola scatta 47 volte su 126 con, 50 senza |
| Somma allineata dei due microfoni: tenuta, ma aiuta poco | 50 su 126, contro 45 con un microfono e 49 con la media semplice |
| Direzione con correlazione sugli attacchi, non GCC-PHAT | in stanza con eco 23° di errore contro 30°, e costa molto meno; con la soglia finale 19° |
| Eco da togliere per forza | senza, con la musica forte quanto la voce la parola non scatta mai (0 su 9; in silenzio 7 su 9, con un microfono solo) |

## Parola di attivazione: microWakeWord o WakeNet

| | microWakeWord (scelta) | WakeNet, dentro ESP-SR |
|---|---|---|
| Parole pronte | Okay Nabu, Hey Jarvis, Hey Mycroft, Alexa e altre | Alexa, Jarvis, Mycroft, Computer, Sophia, Hi ESP e molte cinesi |
| Italiano | «Okay Nabu» addestrato anche su voci italiane | nessuna parola italiana fra quelle incluse |
| Parola propria | si addestra da sé, con strumenti aperti | la addestra Espressif, su richiesta |
| Licenza | Apache 2.0, qualunque chip | solo prodotti Espressif |
| Grandezza | 52–81 kB | 0,3 MB (WakeNet9), 0,8–1,6 MB (WakeNet10) |

Il confronto è su carta: sullo stesso audio non si è potuto fare, perché WakeNet gira solo sui chip Espressif.

## Prove

- Dal banco: `voce_prova_suono("tono_sinistra" | "tono_destra" | "tono_entrambe")`, 1 kHz per 3 s; `voce_prova_eco()`, solo S31, dà ritardo e attenuazione dell'eco in ogni microfono.
- Allineamento dell'eco sull'S31: con `CONFIG_VOCE_PROVA` e la musica accesa il registro scrive ogni 5 s «eco: ritardo N campioni».
- Su PC: `cd ../../test_voce && ./prepara.sh && make prova`.
- Sulla HW-394 senza microfoni: `test_voce/scheda/prepara_scheda.sh`.
- MIMO contro FAR_FIELD sull'S31, senza microfoni: firmware con `CONFIG_VOCE_PROVA`, poi `test_voce/confronta_afe.py <cartella> <indirizzo>`.

## Mai provato su una scheda S31

- Lettura PDM, ESP-SR, uso di processore e memoria.
- **Ordine dei microfoni nei dati:** documentato per l'ESP32-S3, non per l'S31. Si controlla battendo piano su un microfono alla volta e guardando i livelli nella pagina.
  Se è scambiato si corregge `kPosto` in `esp_audio_pdm.cpp`; finché non è giusto, direzione e separazione delle voci sono sbagliate.
- **Scarto fra i due controllori I2S:** da misurare con `eco` prima e dopo un muto con la musica accesa; deve restare quasi uguale e mai negativo.
- **Muto:** clock fermo sul piedino 47, da vedere con un oscilloscopio o dai livelli a -90 dB.
